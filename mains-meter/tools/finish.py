"""Add ground pours (LV: GND on both layers, HV: AC_N on bottom) and fill all zones."""
import sys
import pcbnew

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
OX, OY, W, H = 100.0, 100.0, 65.0, 56.5
mm = pcbnew.FromMM


def pour(net, layer, x0, y0, x1, y1, name):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(b.FindNet(net))
    z.SetZoneName(name)
    z.SetLocalClearance(mm(0.3))
    z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    o = z.Outline()
    o.NewOutline()
    for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
        o.Append(mm(OX + x), mm(OY + y))
    b.Add(z)


pour("GND", pcbnew.F_Cu, 0, 0, W, 23.6, "GND_TOP")
pour("GND", pcbnew.B_Cu, 0, 0, W, 23.6, "GND_BOT")
# neutral / HGND reference pour on the bottom under the AMC3330 high side
pour("AC_N", pcbnew.B_Cu, 18.0, 30.4, 40.0, 40.0, "HGND_BOT")
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(path, b)
print("zones filled")
