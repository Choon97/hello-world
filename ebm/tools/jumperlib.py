"""Wire-jumper footprints for the single-sided EBM boards (shared by jumpers.py and autojump.py).

A jumper "W<n>" is a footprint with a 1.6 / 0.8 mm hole at every end, all pads numbered "1" with
duplicate pad numbers marked as joined (KiCad's jumper footprints), so DRC counts the insulated wire
on the top side as a connection. The wire path is drawn on the top silkscreen.
"""
import math

import pcbnew

mm = pcbnew.FromMM
PAD_D, DRILL = 1.6, 0.8


def next_ref(b):
    used = [int(f.GetReference()[1:]) for f in b.GetFootprints()
            if f.GetReference().startswith("W") and f.GetReference()[1:].isdigit()]
    return max(used, default=0) + 1


def make_jumper(b, net, holes, segments):
    """holes: [VECTOR2I], segments: [(VECTOR2I, VECTOR2I)] drawn on F.SilkS. Returns the footprint."""
    n = next_ref(b)
    f = pcbnew.FOOTPRINT(b)
    f.SetReference(f"W{n}")
    f.SetPosition(holes[0])
    length = 0.0
    for a, c in segments:
        s = pcbnew.PCB_SHAPE(f, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(a)
        s.SetEnd(c)
        s.SetLayer(pcbnew.F_SilkS)
        s.SetWidth(mm(0.3))
        f.Add(s)
        length += math.dist((a.x, a.y), (c.x, c.y))
    for h in holes:
        p = pcbnew.PAD(f)
        p.SetNumber("1")
        p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetLayerSet(pcbnew.PAD.PTHMask())
        p.SetShape(pcbnew.PADSTACK.ALL_LAYERS, pcbnew.PAD_SHAPE_CIRCLE)
        p.SetSize(pcbnew.PADSTACK.ALL_LAYERS, pcbnew.VECTOR2I(mm(PAD_D), mm(PAD_D)))
        p.SetDrillSize(pcbnew.VECTOR2I(mm(DRILL), mm(DRILL)))
        p.SetPosition(h)
        p.SetNet(net)
        f.Add(p)
    f.SetDuplicatePadNumbersAreJumpers(True)
    f.SetValue(f"Jumper {pcbnew.ToMM(int(length)):.1f}mm")
    ref = f.Reference()
    ref.SetLayer(pcbnew.F_SilkS)
    ref.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
    ref.SetTextThickness(mm(0.12))
    a, c = segments[0] if segments else (holes[0], holes[0])
    ref.SetPosition(pcbnew.VECTOR2I((a.x + c.x) // 2, (a.y + c.y) // 2 - mm(1.0)))
    f.Value().SetVisible(False)
    f.Value().SetLayer(pcbnew.F_Fab)
    b.Add(f)
    print(f"W{n}: {net.GetNetname()} holes={len(holes)} length={pcbnew.ToMM(int(length)):.1f} mm")
    return f
