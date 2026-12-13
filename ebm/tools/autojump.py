"""Single-sided boards: close the connections the router left open with wire jumpers.

For every low-voltage net whose copper (pads, tracks, pour islands) falls into more than one
connected group, a jumper joins the largest group to another one. Each jumper end is a hole either
on the group's own copper (on a track, inside its pour island) or at the end of a short straight
stub from one of its pads. Holes keep 0.25 mm from other nets' copper, never crowd another hole,
stay out of the NO_JUMPER_* rule areas (part bodies) and out of the 220 V part. Pours give way, so
they are not obstacles. The shortest valid jumper wins; zones are refilled after each one.

Usage: python3 tools/autojump.py board.kicad_pcb
"""
import math
import re
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jumperlib import DRILL, PAD_D, make_jumper  # noqa: E402

path = sys.argv[1]

# J2's jumper_pad_groups tell KiCad that the Pi joins its own header pins. For the 5 V and 3.3 V pins that
# is fine (they are the Pi's rails), but GND must hold together on this board by itself, not through the
# Pi's ground plane: drop the GND group (the one with Pi pin 6) while placing jumpers, restore it after.
GRP = re.compile(r'\(jumper_pad_groups(?:\s*\([^()]*\))*\s*\)')
text = open(path).read()
m = GRP.search(text)
full_groups = m.group(0) if m else None
work = path
if full_groups:
    kept = [g for g in re.findall(r'\((?:\s*"[^"]*")+\s*\)', full_groups) if '"6"' not in g]
    if kept:
        work = os.path.splitext(path)[0] + "_autojump.kicad_pcb"
        open(work, "w").write(text.replace(full_groups, "(jumper_pad_groups " + " ".join(kept) + ")", 1))
b = pcbnew.LoadBoard(work)
mm = pcbnew.FromMM
OX, OY, W = 100.0, 100.0, 70.0
LV_BOTTOM = 43.8          # holes stay above the isolation strip (45.0)
R = mm(PAD_D / 2)
HOLE_KEEP = mm(DRILL / 2 + 0.05)  # the drilled hole stays out of part courtyards (KiCad's pth_inside_courtyard)
CLR = mm(0.25)
STUB_W = mm(0.3)
MIN_LEN = mm(3.0)
HV = {"AC_L", "AC_N", "L_F", "L_HLK", "N_HLK", "RN_M1", "RN_M2", "RL_M1", "RL_M2", "ZMPT_P1", "ZMPT_P2"}


def refill():
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.BuildConnectivity()


class Obstacles:
    """B.Cu pads and tracks with bounding boxes, for quick clearance tests."""

    def __init__(self):
        self.items, self.holes = [], []
        for f in b.GetFootprints():
            for p in f.Pads():
                if p.GetDrillSize().x > 0:
                    rr = max(p.GetSize(pcbnew.B_Cu).x, p.GetSize(pcbnew.B_Cu).y, p.GetDrillSize().x) // 2
                    self.holes.append((p.GetPosition(), rr))
                if p.IsOnLayer(pcbnew.B_Cu):
                    self.add(p, p.GetEffectiveShape(pcbnew.B_Cu))
        for t in b.GetTracks():
            if t.GetClass() == "PCB_TRACK" and t.GetLayer() == pcbnew.B_Cu:
                self.add(t, t.GetEffectiveShape())

    def add(self, it, shape):
        bb = it.GetBoundingBox()
        self.items.append((it.GetNetCode(), bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom(), shape))

    def clear(self, shape, box, net):
        x0, y0, x1, y1 = box
        for n, a, c, d, e, s in self.items:
            if n == net or a > x1 + CLR or d < x0 - CLR or c > y1 + CLR or e < y0 - CLR:
                continue
            if s.Collide(shape, CLR):
                return False
        return True


def hole_ok(p, net, obs, keepouts):
    lx, ly = pcbnew.ToMM(p.x) - OX, pcbnew.ToMM(p.y) - OY
    if not (1.5 <= lx <= W - 1.5 and 1.5 <= ly <= LV_BOTTOM):
        return False
    if any(k.Collide(p, HOLE_KEEP) for k in keepouts):
        return False
    for q, rr in obs.holes:
        if abs(q.x - p.x) < mm(5) and abs(q.y - p.y) < mm(5) and math.dist((p.x, p.y), (q.x, q.y)) < R + rr + mm(0.3):
            return False
    return obs.clear(pcbnew.SHAPE_CIRCLE(p, R), (p.x - R, p.y - R, p.x + R, p.y + R), net)


def stub_ok(a, e, net, obs):
    seg = pcbnew.SHAPE_SEGMENT(a, e, STUB_W)
    box = (min(a.x, e.x) - STUB_W, min(a.y, e.y) - STUB_W, max(a.x, e.x) + STUB_W, max(a.y, e.y) + STUB_W)
    return obs.clear(seg, box, net)


def groups(net, obs):
    conn = b.GetConnectivity()
    items = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode() == net and p.IsOnLayer(pcbnew.B_Cu)]
    items += [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetCode() == net]
    key = lambda it: it.m_Uuid.AsString()  # SWIG makes a new wrapper per call: compare by UUID
    left = {key(i): i for i in items}
    out = []
    while left:
        seed = next(iter(left.values()))
        g = {key(seed): seed}
        for it in conn.GetConnectedItems(seed):
            if it.GetNetCode() == net and it.GetClass() in ("PAD", "PCB_TRACK"):
                g[key(it)] = it
        for k in list(g):
            left.pop(k, None)
        out.append(list(g.values()))
    return out


def candidates(group, net, obs, keepouts):
    """[(hole, stub_start or None)] on the group's own copper."""
    out = []
    for it in group:
        if it.GetClass() == "PCB_TRACK":
            a, c = it.GetStart(), it.GetEnd()
            n = max(1, int(math.dist((a.x, a.y), (c.x, c.y)) / mm(0.25)))
            for k in range(n + 1):
                p = pcbnew.VECTOR2I(a.x + (c.x - a.x) * k // n, a.y + (c.y - a.y) * k // n)
                if hole_ok(p, net, obs, keepouts):
                    out.append((p, None))
        else:  # pad: hole at the end of a short stub
            a = it.GetPosition()
            for k in range(48):
                ang = 2 * math.pi * k / 48
                for ln in [1.8 + 0.3 * i for i in range(35)]:  # 1.8 .. 12 mm
                    e = pcbnew.VECTOR2I(a.x + int(mm(ln) * math.cos(ang)), a.y + int(mm(ln) * math.sin(ang)))
                    if hole_ok(e, net, obs, keepouts) and stub_ok(a, e, net, obs):
                        out.append((e, a))
                        break
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetCode() != net or not z.IsOnLayer(pcbnew.B_Cu):
            continue
        fill = z.GetFilledPolysList(pcbnew.B_Cu)
        for i in range(fill.OutlineCount()):
            if not any(it.GetClass() == "PAD" and fill.Contains(it.GetPosition(), i) for it in group):
                continue
            bb = fill.Outline(i).BBox()
            step = mm(0.25) if fill.Outline(i).Area() < mm(1) * mm(1) * 200 else mm(0.5)  # small islands: finer
            for x in range(bb.GetLeft(), bb.GetRight(), step):
                for y in range(bb.GetTop(), bb.GetBottom(), step):
                    p = pcbnew.VECTOR2I(x, y)
                    # the hole's centre on the island is enough: after the refill the pour reaches its pad
                    if fill.Contains(p, i) and hole_ok(p, net, obs, keepouts):
                        out.append((p, None))
    return out


def add_stub(net, a, e):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(a)
    t.SetEnd(e)
    t.SetWidth(STUB_W)
    t.SetLayer(pcbnew.B_Cu)
    t.SetNet(net)
    b.Add(t)


def main():
    refill()
    keepouts = [z.Outline() for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
    added, failed = 0, set()
    while True:
        obs = Obstacles()
        todo = None
        for ni in b.GetNetsByNetcode().values():
            if ni.GetNetCode() <= 0 or ni.GetNetname() in HV or ni.GetNetname() in failed:
                continue
            gs = groups(ni.GetNetCode(), obs)
            if ni.GetNetname() == "GND":  # copper round a lone Pi GND pin needs nothing: the Pi grounds it
                gs = [g for g in gs if any(it.GetClass() == "PAD" and it.GetParentFootprint().GetReference() != "J2"
                                           for it in g)]
            if len(gs) > 1:
                todo = (ni, sorted(gs, key=len, reverse=True))
                break
        if todo is None:
            break
        ni, gs = todo
        net = ni.GetNetCode()
        best = None
        # join any two groups (not only to the largest): the shortest valid wire wins
        cands = [candidates(g, net, obs, keepouts) for g in gs]
        for i in range(len(gs)):
            for j in range(i + 1, len(gs)):
                for q, qs in cands[j]:
                    for p, ps in cands[i]:
                        d = math.dist((p.x, p.y), (q.x, q.y))
                        if d >= MIN_LEN and (best is None or d < best[0]):
                            best = (d, p, ps, q, qs)
        if best is None:
            print("no jumper place for", ni.GetNetname(), "| groups:", len(gs), "| candidates per group:",
                  [len(c) for c in cands])
            failed.add(ni.GetNetname())
            continue
        _, p, ps, q, qs = best
        for s, e in ((ps, p), (qs, q)):
            if s is not None:
                add_stub(ni, s, e)
        make_jumper(b, ni, [p, q], [(p, q)])
        added += 1
        refill()
    pcbnew.SaveBoard(work, b)
    if work != path:  # put J2's full pin groups back
        out = open(work).read()
        open(path, "w").write(GRP.sub(lambda _: full_groups, out, count=1))
        for ext in (".kicad_pcb", ".kicad_prl", ".kicad_pro"):
            p = os.path.splitext(work)[0] + ext
            if os.path.exists(p):
                os.remove(p)
    print("auto jumpers:", added, "| nets left open:", sorted(failed) or "none")


main()
