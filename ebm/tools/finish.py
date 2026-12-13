"""Ground pours for the EBM boards, then fill all zones.

LV area (above the isolation strip): GND on both layers.
Board A: AGND island under the analog front end (higher priority), joined to GND only by NT1.
No copper pour in the 220 V area.

Usage: python3 tools/finish.py <A|B> board.kicad_pcb
"""
import os
import sys

import pcbnew

BOARD, path = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(path)
OX, OY, W = 100.0, 100.0, 70.0
STRIP_TOP = 45.0
mm = pcbnew.FromMM


def pour(net, layer, pts, name, prio=0):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(b.FindNet(net))
    z.SetZoneName(name)
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(0.3))
    z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetThermalReliefGap(mm(0.4))
    z.SetThermalReliefSpokeWidth(mm(0.5))
    o = z.Outline()
    o.NewOutline()
    for x, y in pts:
        o.Append(mm(OX + x), mm(OY + y))
    b.Add(z)


ONE = os.environ.get("LAYERS") == "1"   # single-sided: copper on B.Cu only
lv = [(0, 0), (W, 0), (W, STRIP_TOP), (0, STRIP_TOP)]
AGND_LAYER = pcbnew.B_Cu if ONE else pcbnew.F_Cu
for layer, tag in ((pcbnew.B_Cu, "BOT"),) if ONE else ((pcbnew.F_Cu, "TOP"), (pcbnew.B_Cu, "BOT")):
    pour("GND", layer, lv, "GND_" + tag)
    if BOARD == "A" and layer == AGND_LAYER:  # AGND island (2-layer: on top, bottom stays GND under it)
        agnd = [(17.5, 26.7), (47.6, 26.7), (47.6, 25.9), (50.8, 25.9), (50.8, 26.7), (60.9, 26.7), (60.9, 36.1), (33.0, 36.1), (33.0, 33.35), (17.5, 33.35)]
        pour("AGND", layer, agnd, "AGND_" + tag, prio=1)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("zones filled")
