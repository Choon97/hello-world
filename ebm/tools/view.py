"""Quick placement preview: courtyards, pads (red = 220 V nets), refs, keep-outs.

Usage: python3 tools/view.py board.kicad_pcb out.png
"""
import sys

import pcbnew
from PIL import Image, ImageDraw

S = 10  # px per mm
OX, OY, W, H = 100.0, 100.0, 70.0, 100.0
HV = {"AC_L", "AC_N", "L_F", "L_HLK", "N_HLK", "RN_M1", "RN_M2", "RL_M1", "RL_M2", "ZMPT_P1", "ZMPT_P2"}

b = pcbnew.LoadBoard(sys.argv[1])
img = Image.new("RGB", (int(W * S) + 40, int(H * S) + 40), "white")
d = ImageDraw.Draw(img)


def xy(x, y):
    return (20 + (pcbnew.ToMM(x) - OX) * S, 20 + (pcbnew.ToMM(y) - OY) * S)


for z in b.Zones():
    if z.GetIsRuleArea():
        bb = z.GetBoundingBox()
        d.rectangle([xy(bb.GetLeft(), bb.GetTop()), xy(bb.GetRight(), bb.GetBottom())], fill=(255, 235, 200))
for s in b.GetDrawings():
    if s.GetLayer() == pcbnew.Edge_Cuts:
        d.line([xy(s.GetStart().x, s.GetStart().y), xy(s.GetEnd().x, s.GetEnd().y)], fill="black", width=2)
for t in b.Tracks():
    col = (200, 0, 0) if t.GetLayer() == pcbnew.F_Cu else (0, 0, 200)
    w = max(1, int(pcbnew.ToMM(t.GetWidth()) * S))
    d.line([xy(t.GetStart().x, t.GetStart().y), xy(t.GetEnd().x, t.GetEnd().y)], fill=col, width=w)
for f in b.GetFootprints():
    cy = f.GetCourtyard(pcbnew.F_CrtYd)
    bb = cy.BBox() if cy.OutlineCount() else f.GetBoundingBox(False)
    d.rectangle([xy(bb.GetLeft(), bb.GetTop()), xy(bb.GetRight(), bb.GetBottom())], outline=(120, 120, 120))
    for p in f.Pads():
        pb = p.GetBoundingBox()
        col = (230, 40, 40) if p.GetNetname() in HV else (40, 140, 40)
        if not p.GetNetname():
            col = (160, 160, 160)
        d.rectangle([xy(pb.GetLeft(), pb.GetTop()), xy(pb.GetRight(), pb.GetBottom())], fill=col)
    c = bb.GetCenter()
    d.text(xy(c.x, c.y), f.GetReference(), fill="black", anchor="mm")
for i in range(0, int(W) + 1, 10):
    d.text((20 + i * S, 8), str(i), fill="blue", anchor="mm")
for i in range(0, int(H) + 1, 10):
    d.text((8, 20 + i * S), str(i), fill="blue", anchor="mm")
img.save(sys.argv[2])
