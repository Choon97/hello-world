"""Independent check of copper distances (same layer): 220 V nets vs everything else, and L vs N.

Usage: python3 tools/hvcheck.py board.kicad_pcb
"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
HV = {"AC_L", "AC_N", "L_F", "L_HLK", "N_HLK", "RN_M1", "RN_M2", "RL_M1", "RL_M2", "ZMPT_P1", "ZMPT_P2"}
L_SIDE = {"AC_L", "L_F", "L_HLK", "RL_M1", "RL_M2", "ZMPT_P2"}
items = list(b.Tracks()) + [p for f in b.GetFootprints() for p in f.Pads()] + [z for z in b.Zones() if not z.GetIsRuleArea()]


def shapes(it):
    return [(ly, it.GetEffectiveShape(ly)) for ly in (pcbnew.F_Cu, pcbnew.B_Cu) if it.IsOnLayer(ly)]


def dist(a, c, limit=10.0):
    best = None
    for la, sa in shapes(a):
        for lc, sc in shapes(c):
            if la != lc or not sa.Collide(sc, pcbnew.FromMM(limit)):
                continue
            lo, hi = 0.0, limit
            for _ in range(20):
                mid = (lo + hi) / 2
                lo, hi = (lo, mid) if sa.Collide(sc, pcbnew.FromMM(mid)) else (mid, hi)
            best = hi if best is None else min(best, hi)
    return best


def j1(x):
    return isinstance(x, pcbnew.PAD) and x.GetParentFootprint().GetReference() == "J1"


def worst(group_a, group_b, skip=lambda a, c: False):
    w = (99.0, None)
    for a in group_a:
        for c in group_b:
            if skip(a, c):
                continue
            d = dist(a, c)
            if d is not None and d < w[0]:
                w = (d, (a.GetNetname(), c.GetNetname()))
    return w


hv = [i for i in items if i.GetNetname() in HV]
lv = [i for i in items if i.GetNetname() and i.GetNetname() not in HV]
d, n = worst(hv, lv)
print("min 220V-LV copper distance: %.2f mm %s" % (d, n))
d, n = worst([i for i in hv if i.GetNetname() in L_SIDE], [i for i in hv if i.GetNetname() not in L_SIDE],
             skip=lambda a, c: j1(a) and j1(c))
print("min L-N copper distance (J1's own pins excluded): %.2f mm %s" % (d, n))
