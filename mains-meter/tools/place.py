"""Place parts, draw board outline/isolation features, set net classes.

Usage: python3 tools/place.py layout/mains_meter/mains_meter.kicad_pcb
Coordinates are in mm relative to the board's top-left corner (HAT 65 x 56.5 mm).
Top of board = Pi GPIO header (low voltage). Bottom = 220 VAC section.
"""
import sys
import pcbnew

PATH = sys.argv[1]
b = pcbnew.LoadBoard(PATH)
OX, OY = 100.0, 100.0  # board origin on the KiCad sheet
W, H = 65.0, 56.5
mm = pcbnew.FromMM


def P(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


fp = {f.GetReference(): f for f in b.GetFootprints()}


def place(ref, x, y, rot=0, bottom=False):
    f = fp[ref]
    if bottom and not f.IsFlipped():
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(rot)
    f.SetPosition(P(x, y))


def pad_xy(ref, num):
    p = [p for p in fp[ref].Pads() if p.GetNumber() == num][0].GetPosition()
    return pcbnew.ToMM(p.x) - OX, pcbnew.ToMM(p.y) - OY


# --------------------------------------------------------------------------
# Raspberry Pi 2x20 socket on the BOTTOM side, pin 1 at (8.37, 4.77) per HAT spec
# (header centred between the mounting holes, odd pins on the inner row)
# --------------------------------------------------------------------------
for rot in (0, 90, 180, 270):
    place("J2", 0, 0, rot, bottom=True)
    x1, y1 = pad_xy("J2", "1")
    x2, y2 = pad_xy("J2", "2")
    x3, y3 = pad_xy("J2", "3")
    if abs(y2 - (y1 - 2.54)) < 0.01 and abs(x3 - (x1 + 2.54)) < 0.01:
        break
else:
    raise SystemExit("could not orient J2")
f = fp["J2"]
f.SetPosition(P(8.37 - x1, 4.77 - y1))

# --------------------------------------------------------------------------
# AMC3330 straddles the isolation line at y = 27: pins 1-8 (HV) face down
# --------------------------------------------------------------------------
place("U1", 32.5, 27.0, 90)
assert pad_xy("U1", "1")[1] > 27 and pad_xy("U1", "9")[1] < 27

# ---- HV side (below y = 31) ------------------------------------------------
# AMC3330 high-side decoupling, right under pins 1-5
place("C3", 27.6, 34.6, 90)   # 1nF  DCDC_OUT
place("C4", 25.9, 34.6, 90)   # 100nF HLDO_IN
place("C2", 23.9, 34.6, 90)   # 1uF  DCDC_OUT
place("C6", 32.0, 34.6, 90)   # 1nF  HLDO_OUT
place("C5", 30.3, 34.6, 90)   # 100nF HLDO_OUT
# sense resistor + filter cap at INP/INN (pins 6, 7)
place("R5", 35.6, 35.2, 90)
place("C1", 37.8, 35.2, 90)
# divider chain runs right -> left so R4 ends next to R5
place("R4", 42.0, 40.5, 180)
place("R3", 48.0, 40.5, 180)
place("R2", 54.0, 40.5, 180)
place("R1", 58.5, 46.0, 90)
# mains entry: terminal block on bottom edge, fuse, MOV
place("J1", 14.0, 49.0, 0)
place("F1", 26.0, 49.5, 0)
place("RV1", 52.0, 51.5, 90)  # pin1 (L) low, pin2 (N) up and away from L

# ---- LV side (above y = 23) ------------------------------------------------
place("U2", 34.5, 12.2, 90)   # MCP3561R, CH0/CH1 face down toward the AMC
assert pad_xy("U2", "5")[1] > 13
# AMC output -> ADC RC filter
place("R7", 33.6, 19.4, 90)
place("R8", 35.6, 19.4, 90)
place("C10", 34.6, 17.4, 0)
place("C11", 31.8, 17.6, 90)
place("C12", 37.4, 17.6, 90)
# AMC low-side supply
place("C8", 30.0, 19.2, 90)   # 1nF  VDD
place("C9", 28.2, 19.2, 90)   # 1uF  VDD
place("C7", 26.2, 19.2, 90)   # 100nF LDO_OUT/DCDC_IN
place("R6", 24.2, 19.2, 90)   # DIAG pull-up
# ADC supplies / reference
place("C14", 29.6, 15.6, 0)   # 100nF AVDD
place("C13", 26.2, 15.6, 0)   # 10uF  AVDD
place("FB1", 22.6, 15.6, 0)
place("C17", 29.6, 13.8, 0)   # 100nF VREF
place("C16", 29.6, 10.0, 0)   # 100nF DVDD
place("C15", 26.2, 10.0, 0)   # 10uF  DVDD
place("R9", 39.6, 9.6, 0)     # IRQ pull-up
place("R10", 39.6, 11.2, 0)   # MCLK pull-down

# --------------------------------------------------------------------------
# Pre-routed, locked mains traces (L on top, N on bottom) so the autorouter
# cannot squeeze line and neutral together. Freerouting keeps locked tracks.
# --------------------------------------------------------------------------
def track(net, layer, pts, w=1.0):
    n = b.FindNet(net)
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(P(x1, y1))
        t.SetEnd(P(x2, y2))
        t.SetWidth(mm(w))
        t.SetLayer(layer)
        t.SetNet(n)
        t.SetLocked(True)
        b.Add(t)


def via(net, x, y):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(P(x, y))
    v.SetWidth(mm(1.0))
    v.SetDrill(mm(0.5))
    v.SetNet(b.FindNet(net))
    v.SetLocked(True)
    b.Add(v)


jl = pad_xy("J1", "2")   # L (next to the fuse)
jn = pad_xy("J1", "1")   # N
f1, f2 = pad_xy("F1", "1"), pad_xy("F1", "2")
rl, rn = pad_xy("RV1", "1"), pad_xy("RV1", "2")
r1 = pad_xy("R1", "1")
assert fp["J1"].Pads()[0].GetNetname() in ("AC_N", "AC_L_IN")
track("AC_L_IN", pcbnew.F_Cu, [jl, f1])
track("AC_L", pcbnew.F_Cu, [f2, (f2[0] + 2.0, rl[1]), rl, (56.0, rl[1]), (r1[0], r1[1] + 2.5), r1])
# neutral on the bottom layer, up into the HGND pour under the AMC3330
track("AC_N", pcbnew.B_Cu, [jn, (jn[0], 38.5), (20.0, 38.5)])
track("AC_N", pcbnew.B_Cu, [rn, (41.5, rn[1]), (39.0, rn[1] - 2.5), (39.0, 38.5)])

# --------------------------------------------------------------------------
# Board outline (rounded rectangle) + isolation slot under the AMC3330
# --------------------------------------------------------------------------
for d in list(b.GetDrawings()):
    if d.GetLayer() == pcbnew.Edge_Cuts:
        b.Remove(d)


def seg(x1, y1, x2, y2, layer=pcbnew.Edge_Cuts, w=0.1):
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(x1, y1))
    s.SetEnd(P(x2, y2))
    s.SetLayer(layer)
    s.SetWidth(mm(w))
    b.Add(s)


def arc(cx, cy, sx, sy, deg):
    a = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_ARC)
    a.SetCenter(P(cx, cy))
    a.SetStart(P(sx, sy))
    a.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(deg, pcbnew.DEGREES_T), True)
    a.SetLayer(pcbnew.Edge_Cuts)
    a.SetWidth(mm(0.1))
    b.Add(a)


r = 3.0
seg(r, 0, W - r, 0)
seg(W, r, W, H - r)
seg(W - r, H, r, H)
seg(0, H - r, 0, r)
arc(r, r, 0, r, 90)
arc(W - r, r, W - r, 0, 90)
arc(W - r, H - r, W, H - r, 90)
arc(r, H - r, r, H, 90)

# 1 mm routed slot under the AMC3330 body (raises creepage across the barrier)
sx0, sx1, sy0, sy1 = 28.5, 36.5, 26.5, 27.5
seg(sx0, sy0, sx1, sy0)
seg(sx1, sy0, sx1, sy1)
seg(sx1, sy1, sx0, sy1)
seg(sx0, sy1, sx0, sy0)

# isolation keep-out strip across the whole board (no copper, tracks or vias)
def keepout(x0, y0, x1, y1, name):
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET()
    ls.AddLayer(pcbnew.F_Cu)
    ls.AddLayer(pcbnew.B_Cu)
    z.SetLayerSet(ls)
    z.SetZoneName(name)
    o = z.Outline()
    o.NewOutline()
    for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
        o.Append(mm(OX + x), mm(OY + y))
    b.Add(z)


keepout(0, 23.6, W, 30.4, "ISOLATION_BARRIER")

# mounting holes (M2.5, NPTH) at the HAT positions
lib = "/usr/share/kicad/footprints/MountingHole.pretty"
for i, (x, y) in enumerate([(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)], 1):
    ref = f"H{i}"
    if ref in fp:
        b.Remove(fp[ref])
    h = pcbnew.FootprintLoad(lib, "MountingHole_2.7mm_M2.5")
    h.SetReference(ref)
    h.SetPosition(P(x, y))
    b.Add(h)

# --------------------------------------------------------------------------
# Net classes: mains nets 1.8 mm (~85 V between divider steps); L-N 2.5 mm
# (IPC-2221 B2, 301-500 V) is enforced by mains_meter.kicad_dru
# --------------------------------------------------------------------------
ds = b.GetDesignSettings()
ns = ds.m_NetSettings
hv = pcbnew.NETCLASS("HV")
hv.SetClearance(mm(1.8))
hv.SetTrackWidth(mm(0.5))
hv.SetViaDiameter(mm(1.0))
hv.SetViaDrill(mm(0.5))
ns.SetNetclass("HV", hv)
pw = pcbnew.NETCLASS("PWR")
pw.SetClearance(mm(0.2))
pw.SetTrackWidth(mm(0.4))
pw.SetViaDiameter(mm(0.6))
pw.SetViaDrill(mm(0.3))
ns.SetNetclass("PWR", pw)
ns.ClearNetclassPatternAssignments()
for n in ["AC_L_IN", "AC_L", "DIV_1", "DIV_2", "DIV_3"]:
    ns.SetNetclassPatternAssignment(n, "HV")
for n in ["GND", "+3V3", "+5V", "AVDD", "AC_N", "LS_LDO_OUT", "HS_DCDC_OUT", "HS_LDO_OUT"]:
    ns.SetNetclassPatternAssignment(n, "PWR")
d = ns.GetDefaultNetclass()
d.SetClearance(mm(0.2))
d.SetTrackWidth(mm(0.25))
d.SetViaDiameter(mm(0.6))
d.SetViaDrill(mm(0.3))
ns.RecomputeEffectiveNetclasses()
b.SynchronizeNetsAndNetClasses(True)

pcbnew.SaveBoard(PATH, b)
print("placed", len(fp), "footprints")
