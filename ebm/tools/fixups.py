"""Close the few connections the autorouter left open (board A), then re-fill zones.

Usage: python3 tools/fixups.py board.kicad_pcb
Each fix is a short straight/L track between two named pads; it is skipped if the pads are
already connected, so the script is safe to re-run after a new autoroute.
"""
import sys

import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
O = 100.0
mm = pcbnew.FromMM


FP = {f.GetReference(): f for f in b.GetFootprints()}


def pad(ref, num):
    return [p for p in FP[ref].Pads() if p.GetNumber() == num][0]


def track(pts, net, width, layer=pcbnew.F_Cu):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(mm(O + x1), mm(O + y1)))
        t.SetEnd(pcbnew.VECTOR2I(mm(O + x2), mm(O + y2)))
        t.SetWidth(mm(width))
        t.SetLayer(layer)
        t.SetNet(b.FindNet(net))
        b.Add(t)


def xy(p):
    return pcbnew.ToMM(p.GetPosition().x) - O, pcbnew.ToMM(p.GetPosition().y) - O


# The autorouter ran an AGND track from NT1 across the GND exit of NT1; the AGND pour joins
# those AGND items anyway, so drop that track (only when it is there).
def seg_is(t, a, c, tol=0.02):
    s_ = (pcbnew.ToMM(t.GetStart().x) - O, pcbnew.ToMM(t.GetStart().y) - O)
    e_ = (pcbnew.ToMM(t.GetEnd().x) - O, pcbnew.ToMM(t.GetEnd().y) - O)
    near = lambda p, q: abs(p[0] - q[0]) < tol and abs(p[1] - q[1]) < tol
    return (near(s_, a) and near(e_, c)) or (near(s_, c) and near(e_, a))


for t in list(b.Tracks()):
    if t.GetNetname() == "AGND" and (seg_is(t, (48.725, 25.713), (50.45, 25.713)) or seg_is(t, (50.45, 25.713), (58.687, 33.95))):
        b.Delete(t)
        print("removed AGND detour track")

b.BuildConnectivity()
conn = b.GetConnectivity()


def connected(a, c):
    return any(item.m_Uuid == c.m_Uuid for item in conn.GetConnectedItems(a))


FIXES = [
    # (pad A, pad B, net, width, waypoints between)
    # DVDD: out between pins 12/14 and C6, up into C7 pad 1
    (("U3", "13"), ("C7", "1"), "+3V3", 0.2, lambda a, c: [(54.45, a[1]), (54.45, 21.5), (55.0, 21.5)]),
    (("PS1", "4"), ("C1", "1"), "+5V_RAW", 1.5, lambda a, c: []),
    (("NT1", "2"), ("U3", "4"), "GND", 0.25, lambda a, c: [(a[0], c[1])]),
]
for (ra, na), (rc, nc_), net, w, via in FIXES:
    pa, pc = pad(ra, na), pad(rc, nc_)
    if connected(pa, pc):
        print("already connected:", ra, rc)
        continue
    a, c = xy(pa), xy(pc)
    track([a] + via(a, c) + [c], net, w)
    print("added", net, ra, "->", rc)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
