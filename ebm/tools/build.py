"""Build an EBM board (A or B) from spec/EBM_<X>_design.json.

Usage: python3 tools/build.py A out/EBM_A/EBM_A.kicad_pcb

Board: 70 x 100 mm portrait, origin (100, 100) on the KiCad sheet.
  top    : Raspberry Pi Zero 2 W (65 x 30) on J2, low-voltage parts under it
  middle : isolation strip (keep-out) + milled slots under PS1 and T1
  bottom : 220 V section (right column) + HLK-20M05 (left column)
"""
import json
import math
import os
import sys

import pcbnew

BOARD = sys.argv[1]
OUT = sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
KLIB = "/usr/share/kicad/footprints"
OX, OY, W, H = 100.0, 100.0, 70.0, 100.0
mm = pcbnew.FromMM

design = json.load(open(os.path.join(ROOT, "spec", f"EBM_{BOARD}_design.json")))
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
b = pcbnew.NewBoard(OUT)  # creates the .kicad_pro so net classes are saved

# ---------------------------------------------------------------- footprints
FP_FIX = {
    # KiCad 10 library names / substitutions (reported in README_build.md)
    "TerminalBlock:TerminalBlock_bornier-2_P5.08mm":
        "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
    "Capacitor_THT:C_Rect_L13.0mm_W8.0mm_P10.00mm_FKS3_FKP3":
        "Capacitor_THT:C_Rect_L13.0mm_W8.0mm_P10.00mm_FKS3_FKP3_MKS4",
    # Pi socket: the Pi Zero header points down into J2, so the hole pattern seen from the top
    # must match the Pi's own pinout. KiCad's PinSocket footprint is the mirror image of that,
    # which would swap 3V3/5V rows. The PinHeader pattern has the correct numbering.
    "Connector_PinSocket_2.54mm:PinSocket_2x20_P2.54mm_Vertical":
        "Connector_PinHeader_2.54mm:PinHeader_2x20_P2.54mm_Vertical",
}


def load_fp(fpid):
    fpid = FP_FIX.get(fpid, fpid)
    lib, name = fpid.split(":")
    path = os.path.join(ROOT, "EBM.pretty") if lib == "EBM" else os.path.join(KLIB, lib + ".pretty")
    f = pcbnew.FootprintLoad(path, name)
    if f is None:
        raise SystemExit(f"footprint not found: {fpid}")
    return f


nets = {}


def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(b, name)
        b.Add(n)
        nets[name] = n
    return nets[name]


# Single-sided only: with one copper layer, L and N must not cross in the 220 V part.
# J1: N on the left screw, L on the right (silkscreen says which); L1: the two identical windings of
# the common-mode choke swap roles (N on 1-2, L on 3-4), same in/out direction, so same function.
NET_SWAP_1L = {
    "J1": {"1": "AC_N", "2": "AC_L"},
    "L1": {"1": "AC_N", "2": "N_HLK", "3": "L_F", "4": "L_HLK"},
}
ONE = os.environ.get("LAYERS") == "1"

fp = {}
for p in design["parts"]:
    f = load_fp(p["footprint"])
    f.SetReference(p["ref"])
    f.SetValue(p["value"])
    for k, v in (("MPN", p.get("mpn", "")), ("Devicemart", p.get("devicemart", ""))):
        if v:
            fld = pcbnew.PCB_FIELD(f, pcbnew.FIELD_T_USER, k) if hasattr(pcbnew, "FIELD_T_USER") else None
            if fld is not None:
                fld.SetText(v)
                fld.SetVisible(False)
                f.Add(fld)
    if p.get("dnp"):
        f.SetDNP(True)
    pinmap = {str(k): v for k, v in p["pins"].items()}
    if ONE and p["ref"] in NET_SWAP_1L:
        pinmap.update(NET_SWAP_1L[p["ref"]])
    for pad in f.Pads():
        v = pinmap.get(pad.GetNumber())
        name = v.get("net") if isinstance(v, dict) else v
        if name:
            pad.SetNet(net(name))
    b.Add(f)
    fp[p["ref"]] = f


def P(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def place(ref, x, y, rot=0):
    if ref not in fp:
        return
    f = fp[ref]
    f.SetOrientationDegrees(rot)
    f.SetPosition(P(0, 0))
    # (x, y) is where pad 1 lands
    p1 = [p for p in f.Pads() if p.GetNumber() == "1"][0].GetPosition()
    f.SetPosition(pcbnew.VECTOR2I(mm(OX + x) - p1.x + mm(OX), mm(OY + y) - p1.y + mm(OY)))


def place_center(ref, x, y, rot=0):
    f = fp[ref]
    f.SetOrientationDegrees(rot)
    f.SetPosition(P(x, y))


def pad_xy(ref, num):
    p = [p for p in fp[ref].Pads() if p.GetNumber() == num][0].GetPosition()
    return pcbnew.ToMM(p.x) - OX, pcbnew.ToMM(p.y) - OY


# ---------------------------------------------------------------- Pi Zero 2 W
PI_X, PI_Y = 2.5, 6.2                       # Pi board top-left on our board (65 x 30)
J2_PIN1 = (PI_X + 8.37, PI_Y + 4.77)        # header centred between holes, pin 1 on inner row
for rot in (0, 90, 180, 270):
    place("J2", *J2_PIN1, rot)
    x1, y1 = pad_xy("J2", "1")
    x2, y2 = pad_xy("J2", "2")
    x3, y3 = pad_xy("J2", "3")
    if abs(y2 - (y1 - 2.54)) < 0.01 and abs(x2 - x1) < 0.01 and abs(x3 - (x1 + 2.54)) < 0.01:
        break
else:
    raise SystemExit("J2 orientation not found")

# ---------------------------------------------------------------- common placement
# Floor plan (y grows downwards):
#   0 .. 6.2   top band (outside the Pi): J5 (and J3/J4 on board B)
#   6.2 .. 36.2  Pi Zero 2 W; only parts <= 6 mm under it
#   36.2 .. 45   LV band: PS1 +Vo side, C1, F2, T1 secondary pins
#   45 .. 51.4   isolation strip (6.4 mm keep-out) + milled slots under PS1 and T1
#   51.4 .. 100  220 V section
place_center("PS1", 16.9, 64.4, 90)        # DC pins up (y 38.9), AC pins down (y 89.9)
assert pad_xy("PS1", "4")[1] < 45 and pad_xy("PS1", "1")[1] > 85, "PS1 orientation"
place("T1", 53.4, 53.0, 90)                # P pins y 53 (HV), S pins y 43 (LV)
assert pad_xy("T1", "3")[1] < 45 and pad_xy("T1", "2")[1] > 50, "T1 orientation"

# 2s2p divider, pin 1 at the bottom: N leg left of the 220 V area, L leg under T1's P2 pin
for ref, x, y in [("R1B", 35.6, 63.66), ("R1A", 35.6, 76.02), ("R1D", 40.0, 63.66), ("R1C", 40.0, 76.02),
                  ("R2B", 62.0, 68.16), ("R2A", 62.0, 80.52), ("R2D", 66.4, 68.16), ("R2C", 66.4, 80.52)]:
    place(ref, x, y, 90)
place("CX1", 54.7, 61.3, 180)              # L_F right, AC_N left
place("RV1", 53.0, 69.2, 180)              # L_F right, AC_N left
if ONE:
    place("F1", 58.34, 84.0, 180)          # AC_L (pin 1) right, straight above J1's L screw
else:
    place("F1", 53.26, 84.0, 0)             # AC_L -> L_F, next to J1
place("L1", 46.9, 96.3 if BOARD == "A" else 96.0, 180)  # B: 0.3 mm up for its autoroute               # inputs on the right, outputs on the left towards PS1
place("J1", 53.0, 94.5, 0)                 # wire entry from the bottom edge

# low-voltage power path: PS1 +Vo -> C2/C1 -> F2 -> D1 -> J2 5 V
place("C1", 36.75, 40.6, 0)
place("F2", 45.5, 38.4, 270)
place_center("C2", 30.2, 34.6, 180)
place("D1", 4.3, 15.4, 0)
place("J5", 9.5, 3.0, 90)

BOARD_PLACE = {}
if BOARD == "A":
    BOARD_PLACE = {
        # SPI series resistors next to J2 (Pi drives them), pin 1 = Pi side
        "R11": (1, 34.0, 14.2, 270), "R9": (1, 37.2, 14.2, 270), "R10": (1, 40.4, 14.2, 270),
        "R14": (1, 43.6, 14.2, 270),
        # ADC outputs: series resistors next to U3 (ADC drives them)
        "R12": (1, 58.0, 18.0, 180), "R13": (1, 58.0, 14.8, 180),
        "U3": (None, 50.5, 22.9, 0),
        "C7": (None, 56.8, 20.9, 0), "C6": (None, 56.8, 23.4, 0),
        "C20": (1, 55.55, 26.3, 0),
        "NT1": (None, 49.0, 26.3, 0),
        # ZMPT secondary: burden R3/R4 (BIAS on the left), R5/R6 towards C20
        "R3": (1, 46.9, 29.2, 180), "R4": (1, 46.9, 33.1, 180),
        "R5": (1, 49.2, 29.6, 0), "R6": (1, 49.2, 32.8, 0),
        "C21": (None, 31.9, 30.1, 90),
        "R7": (1, 19.5, 28.5, 0), "R8": (1, 29.66, 31.7, 180),
        "C5": (None, 25.0, 34.6, 0),
        # 3.3 V supply
        "R15": (1, 20.5, 15.4, 0), "C3": (None, 30.0, 20.5, 0),
        "U1": (1, 21.5, 20.5, 0), "C4": (None, 16.5, 20.5, 0),
        "R16": (1, 19.5, 25.0, 0),
    }
else:
    BOARD_PLACE = {
        "J3": (1, 21.5, 3.0, 90), "J4": (1, 58.0, 3.0, 90), "NT2": (None, 54.0, 3.0, 0),
        "C3": (None, 10.0, 20.5, 0),
        "R6": (1, 34.0, 14.2, 270), "R5": (1, 37.2, 14.2, 270), "R8": (1, 40.4, 14.2, 270),
        "R9": (1, 43.6, 14.2, 270), "R7": (1, 46.8, 14.2, 270),
        "R3": (1, 46.9, 29.2, 180), "R4": (1, 46.9, 33.1, 180),
    }
if BOARD == "A" and ONE:
    # Single-sided: U3 sits on the bottom, so its left column reads DIN, DOUT, DRDY (top down) and its
    # right column SCLK, CS. The SPI series resistors become bridges: R11/R12/R13 stand in Pi header
    # order with their Pi-side pad up, and the U3-side traces run between the other resistors' legs;
    # R9 (SCLK) and R10 (CS) lie above U3 and drop onto its right column.
    BOARD_PLACE.update({
        "R11": (1, 31.4, 14.4, 270),   # pin 1 SPI_MOSI up, pin 2 ADC_DIN down
        "R12": (1, 34.5, 24.56, 90),   # pin 1 ADC_DOUT down, pin 2 SPI_MISO up
        "R13": (1, 37.6, 24.56, 90),   # pin 1 ADC_DRDY down, pin 2 PI_GPIO25 up (under the 21/23 gap)
        "R10": (1, 42.0, 14.6, 0),     # SPI_CE0 left, ADC_CS right
        "R9": (1, 41.0, 17.8, 0),      # SPI_SCLK left, ADC_SCLK right, above U3 pin 1
        "R14": (1, 60.75, 14.6, 270),   # ADC_CS up, +3V3 down (right of C6/C7)
        "R15": (1, 17.4, 15.4, 0),     # moved left to make room for R11
        "R16": (1, 18.4, 25.0, 0),
        "C3": (None, 27.6, 19.6, 90),
    })
    place("D1", 4.3, 15.4, 270)        # stood up: +5V at the top, GND below
if BOARD == "B" and ONE:
    # Single-sided: R4 turned round so both ZMPT ends of the burden (R3.1, R4.2) sit on the right next to
    # T1/J4. Otherwise the ZMPT_S1 track from R4's left end to T1 fences the C1/C2 GND pads in.
    BOARD_PLACE["R4"] = (1, 34.2, 33.1, 0)
for ref, (mode, x, y, rot) in BOARD_PLACE.items():
    if mode == 1:
        place(ref, x, y, rot)
    else:
        place_center(ref, x, y, rot)

# Single-sided variant (LAYERS=1): copper on B.Cu only. SMD parts move to the bottom (copper) side;
# through-hole parts stay on top. Top-side routes left by the router become wire jumpers (tools/jumpers.py).
if ONE:
    for f in fp.values():
        if len(f.Pads()) and all(p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD for p in f.Pads()):
            f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)

# ---------------------------------------------------------------- outline, slots, holes, keep-outs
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
seg(r, 0, W - r, 0); seg(W, r, W, H - r); seg(W - r, H, r, H); seg(0, H - r, 0, r)
arc(r, r, 0, r, 90); arc(W - r, r, W - r, 0, 90); arc(W - r, H - r, W, H - r, 90); arc(r, H - r, r, H, 90)


def slot(x0, x1, y, wdt=1.2):
    yy0, yy1 = y - wdt / 2, y + wdt / 2
    seg(x0, yy0, x1, yy0); seg(x1, yy0, x1, yy1); seg(x1, yy1, x0, yy1); seg(x0, yy1, x0, yy0)


STRIP = (45.0, 51.4)                       # isolation strip (>= 6.4 mm)
slot(4.0, 30.0, 48.2)                      # under HLK-20M05, between DC and AC pins
slot(51.5, 68.0, 48.0)                     # under ZMPT101B, between S and P pins


def rule_area(pts, name, tracks=True, vias=True, pour=True, layers=(pcbnew.F_Cu, pcbnew.B_Cu)):
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(tracks)
    z.SetDoNotAllowVias(vias)
    z.SetDoNotAllowZoneFills(pour)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET()
    for layer in layers:
        ls.AddLayer(layer)
    z.SetLayerSet(ls)
    z.SetZoneName(name)
    o = z.Outline()
    o.NewOutline()
    for x, y in pts:
        o.Append(mm(OX + x), mm(OY + y))
    b.Add(z)


# routing keep-out: 4 mm band inside the 6.4 mm strip (220 V pads may sit 2.5 mm below it);
# the full 6.4 mm HV/LV distance is enforced by the clearance rule in ebm.kicad_dru
rule_area([(0, STRIP[0]), (W, STRIP[0]), (W, STRIP[0] + 4.0), (0, STRIP[0] + 4.0)], "ISOLATION_STRIP")
# keep autorouted tracks off the board edge (Freerouting does not know the 0.5 mm edge clearance)
# 0.8 mm along the low-voltage part; 0.3 mm in the 220 V part, where the 2.5 mm HV clearance
# already keeps tracks away from the keep-out (a wider one would block the pads near the edge)
EK, EH, Y = 0.8, 0.3, STRIP[0]
for pts in ([(0, 0), (W, 0), (W, EK), (0, EK)], [(0, 0), (EK, 0), (EK, Y), (0, Y)], [(W - EK, 0), (W, 0), (W, Y), (W - EK, Y)],
            [(0, Y), (EH, Y), (EH, H), (0, H)], [(W - EH, Y), (W, Y), (W, H), (W - EH, H)], [(0, H - EH), (W, H - EH), (W, H), (0, H)]):
    rule_area(pts, "EDGE_KEEPOUT", pour=False)


def circle_pts(cx, cy, rr, n=24):
    return [(cx + rr * math.cos(2 * math.pi * i / n), cy + rr * math.sin(2 * math.pi * i / n)) for i in range(n)]


def hole(ref, x, y, name, keepout=None):
    h = pcbnew.FootprintLoad(os.path.join(KLIB, "MountingHole.pretty"), name)
    h.SetReference(ref)
    h.SetPosition(P(x, y))
    b.Add(h)
    if keepout:
        rule_area(circle_pts(x, y, keepout), ref + "_KEEPOUT")


for i, (x, y) in enumerate([(3.5, 3.5), (W - 3.5, 3.5), (3.5, H - 3.5), (W - 3.5, H - 3.5)], 1):
    hole(f"H{i}", x, y, "MountingHole_3.2mm_M3", keepout=3.25)
for i, (x, y) in enumerate([(PI_X + 3.5, PI_Y + 3.5), (PI_X + 61.5, PI_Y + 3.5),
                            (PI_X + 3.5, PI_Y + 26.5), (PI_X + 61.5, PI_Y + 26.5)], 5):
    hole(f"H{i}", x, y, "MountingHole_2.7mm_M2.5")

if ONE:
    # top side carries no copper: router may use it only for jumpers, never in the 220 V part,
    # and jumper holes/wires stay clear of part bodies (top courtyards) and bottom SMD parts
    rule_area([(0, STRIP[0]), (W, STRIP[0]), (W, H), (0, H)], "NO_JUMPER_HV", layers=(pcbnew.F_Cu,))
    for ref, f in fp.items():
        f.BuildCourtyardCaches()
        bottom = f.IsFlipped()
        bb = f.GetCourtyard(pcbnew.B_CrtYd if bottom else pcbnew.F_CrtYd).BBox()
        if bb.GetWidth() <= 0:
            continue
        x0, y0 = pcbnew.ToMM(bb.GetLeft()) - OX - 0.2, pcbnew.ToMM(bb.GetTop()) - OY - 0.2
        x1, y1 = pcbnew.ToMM(bb.GetRight()) - OX + 0.2, pcbnew.ToMM(bb.GetBottom()) - OY + 0.2
        if y0 >= STRIP[0]:
            continue
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        # no jumper hole under a part body (an insulated jumper wire may still pass under a part)
        rule_area(pts, "NO_JUMPER_HOLE_" + ref, tracks=False, pour=False,
                  layers=(pcbnew.B_Cu if bottom else pcbnew.F_Cu,))

# ---------------------------------------------------------------- silkscreen
def silk_rect(x0, y0, x1, y1, layer=pcbnew.F_SilkS):
    for a, c in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
        seg(*a, *c, layer=layer, w=0.25)


def silk_text(txt, x, y, size=1.5, layer=pcbnew.F_SilkS):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(txt)
    t.SetPosition(P(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(size * 0.15))
    b.Add(t)


seg(0.8, STRIP[1] + 0.4, W - 0.8, STRIP[1] + 0.4, layer=pcbnew.F_SilkS, w=0.3)
silk_text("DANGER 220V AC", 21.0, 95.6, 1.6)
silk_text("HV", 51.0, 75.0, 2.5)
silk_text(f"EBM-{BOARD}" + ("-1L" if ONE else ""), 9.0, 98.2, 1.4)
if ONE:  # J1 screws: which wire goes where
    jn, jl = pad_xy("J1", "1"), pad_xy("J1", "2")
    silk_text("N", jn[0], jn[1] - 3.6, 1.5)
    silk_text("L", jl[0], jl[1] - 3.6, 1.5)
silk_rect(PI_X, PI_Y, PI_X + 65, PI_Y + 30, layer=pcbnew.F_Fab)
silk_text("Pi Zero 2 W", PI_X + 32.5, PI_Y + 33.0, 1.0, layer=pcbnew.F_Fab)

# ---------------------------------------------------------------- net classes
ds = b.GetDesignSettings()
ns = ds.m_NetSettings


def nc(name, width, clr, via_d=0.8, via_drill=0.4):
    c = pcbnew.NETCLASS(name)
    c.SetTrackWidth(mm(width))
    c.SetClearance(mm(clr))
    c.SetViaDiameter(mm(via_d))
    c.SetViaDrill(mm(via_drill))
    ns.SetNetclass(name, c)


HV_PWR = ["AC_L", "AC_N", "L_F", "L_HLK", "N_HLK"]
HV_SIG = ["RN_M1", "RN_M2", "RL_M1", "RL_M2", "ZMPT_P1", "ZMPT_P2"]
JV = (1.6, 0.8)  # single-sided: every "via" is a jumper-wire hole
nc("HV_PWR", 1.0, 2.5, 1.6, 0.8)
nc("HV_SIG", 0.5, 2.5, *(JV if ONE else (1.2, 0.6)))
nc("PWR", 1.0 if ONE else 1.5, 0.2, *(JV if ONE else (1.0, 0.5)))  # 1.0 mm: > 2 A on 1 oz
nc("P3V3", 0.4, 0.2, *(JV if ONE else (0.8, 0.4)))  # 0.4 mm still fits between 2.54 mm header pads
ns.ClearNetclassPatternAssignments()
for n in HV_PWR:
    ns.SetNetclassPatternAssignment(n, "HV_PWR")
for n in HV_SIG:
    ns.SetNetclassPatternAssignment(n, "HV_SIG")
for n in ["+5V_RAW", "+5V", "GND"]:
    ns.SetNetclassPatternAssignment(n, "PWR")
for n in ["+3V3", "+3V3A", "+5V_LDO", "+3V3_PI"]:
    ns.SetNetclassPatternAssignment(n, "P3V3")
d = ns.GetDefaultNetclass()
d.SetTrackWidth(mm(0.25))
d.SetClearance(mm(0.2))
d.SetViaDiameter(mm(JV[0] if ONE else 0.6))
d.SetViaDrill(mm(JV[1] if ONE else 0.3))
ns.RecomputeEffectiveNetclasses()
b.SynchronizeNetsAndNetClasses(True)

os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
pcbnew.SaveBoard(OUT, b)

if ONE:
    # The Pi joins its own GND pins, its two 5 V pins and its two 3V3 pins. Tell KiCad (footprint
    # jumper pad groups) so that one connection per group is enough on the single copper layer.
    by_net = {}
    for pad in fp["J2"].Pads():
        if pad.GetNetname():
            by_net.setdefault(pad.GetNetname(), []).append(pad.GetNumber())
    grp = " ".join("(" + " ".join(f'"{n}"' for n in sorted(v, key=int)) + ")" for v in by_net.values() if len(v) > 1)
    txt = open(OUT).read()
    i = txt.rfind("(footprint ", 0, txt.index('(property "Reference" "J2"'))
    key = "(duplicate_pad_numbers_are_jumpers no)"
    j = txt.index(key, i)
    txt = txt[:j] + key + f"\n\t\t(jumper_pad_groups {grp})" + txt[j + len(key):]
    open(OUT, "w").write(txt)
    print("J2 pins joined on the Pi:", grp)
print("saved", OUT, len(fp), "parts")
