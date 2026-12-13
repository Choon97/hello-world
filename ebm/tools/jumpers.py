"""Single-sided boards: turn the router's top-side (F.Cu) routes into wire jumpers.

Each connected group of F.Cu segments with its vias becomes one jumper footprint (see jumperlib.py)
with a hole at every via and the wire path on the top silkscreen. All F.Cu tracks and all vias are
then removed: the board carries copper on B.Cu only.

Usage: python3 tools/jumpers.py board.kicad_pcb
"""
import os
import sys
from collections import defaultdict

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jumperlib import make_jumper  # noqa: E402

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
TOL = pcbnew.FromMM(0.01)

tracks = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]
top = [t for t in tracks if t.GetLayer() == pcbnew.F_Cu]
vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]

pts = []


def key(p):  # snap track ends onto vias / each other
    for i, q in enumerate(pts):
        if abs(p.x - q.x) <= TOL and abs(p.y - q.y) <= TOL:
            return i
    pts.append(pcbnew.VECTOR2I(p.x, p.y))
    return len(pts) - 1


via_at = {key(v.GetPosition()): v for v in vias}
adj = defaultdict(set)
for t in top:
    a, c = key(t.GetStart()), key(t.GetEnd())
    adj[a].add(c)
    adj[c].add(a)

seen, n = set(), 0
for start in list(adj):
    if start in seen:
        continue
    comp, stack = [], [start]
    seen.add(start)
    while stack:
        u = stack.pop()
        comp.append(u)
        for w in adj[u]:
            if w not in seen:
                seen.add(w)
                stack.append(w)
    holes = [u for u in comp if u in via_at]
    if len(holes) < 2:
        continue  # dangling top-side stub: nothing to join
    segs = {(min(u, w), max(u, w)) for u in comp for w in adj[u]}
    make_jumper(b, via_at[holes[0]].GetNet(), [pts[h] for h in holes], [(pts[u], pts[w]) for u, w in segs])
    n += 1

for t in top + vias:
    b.Delete(t)
pcbnew.SaveBoard(path, b)
print("jumpers:", n, "| removed", len(top), "top-side segments and", len(vias), "vias")
