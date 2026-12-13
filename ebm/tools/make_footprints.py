"""Generate the EBM.pretty custom footprint library.

Sources (all dimensions in mm):
  ZMPT101B  - README_ClaudeCode.md section 6 (hole 1.1, P-S columns 10.0, rows 12.7, body 19.2 x 16.7)
  HLK-20M05 - Hi-Link 20W series datasheet, "11. Weight and Dimensions" (body 56 x 32 x 22.5,
              pins 51 apart lengthwise, AC pins 9 apart, output pins 27 apart, pin dia 1.0)
  CMC UU10.5- Coilmaster UU10.5LF datasheet (B = 10 pin pitch, A = 13 row pitch, E = 0.7 pin dia)
              windings: 1-2 (top row) and 3-4 (bottom row)
  PTC       - README section 6 (lead pitch 5.1, body ~7.4 x 3); RXEF250 lead dia 0.81
Pin dimension tolerance on the HLK module is +-8 % per its datasheet -> oversized holes; check the
real part against the printed 1:1 footprint before ordering boards.
"""
import os
import sys

OUT = sys.argv[1] if len(sys.argv) > 1 else "EBM.pretty"
os.makedirs(OUT, exist_ok=True)


def pad(num, x, y, drill, size, shape=None):
    shape = shape or ("rect" if num == "1" else "circle")
    return (f'  (pad "{num}" thru_hole {shape} (at {x:.3f} {y:.3f}) (size {size} {size}) '
            f'(drill {drill}) (layers "*.Cu" "*.Mask"))\n')


def rect(layer, x0, y0, x1, y1, w=0.12):
    return (f'  (fp_rect (start {x0:.3f} {y0:.3f}) (end {x1:.3f} {y1:.3f}) '
            f'(stroke (width {w}) (type solid)) (fill none) (layer "{layer}"))\n')


def text(kind, val, x, y, layer):
    return (f'  (fp_text {kind} "{val}" (at {x:.3f} {y:.3f}) (layer "{layer}") '
            f'(effects (font (size 1 1) (thickness 0.15))))\n')


def line(layer, x0, y0, x1, y1, w=0.12):
    return (f'  (fp_line (start {x0:.3f} {y0:.3f}) (end {x1:.3f} {y1:.3f}) '
            f'(stroke (width {w}) (type solid)) (layer "{layer}"))\n')


def footprint(name, descr, pads, body, extra=""):
    x0, y0, x1, y1 = body
    s = f'(footprint "{name}" (version 20240108) (generator "ebm_make_footprints")\n'
    s += '  (layer "F.Cu")\n'
    s += f'  (descr "{descr}")\n  (attr through_hole)\n'
    s += text("reference", "REF**", (x0 + x1) / 2, y0 - 1.5, "F.SilkS")
    s += text("value", name, (x0 + x1) / 2, y1 + 1.5, "F.Fab")
    s += rect("F.Fab", x0, y0, x1, y1, 0.1)
    s += rect("F.SilkS", x0 - 0.12, y0 - 0.12, x1 + 0.12, y1 + 0.12)
    s += rect("F.CrtYd", x0 - 0.5, y0 - 0.5, x1 + 0.5, y1 + 0.5, 0.05)
    s += extra + "".join(pads) + ")\n"
    with open(os.path.join(OUT, name + ".kicad_mod"), "w") as f:
        f.write(s)
    print("wrote", name)


# ZMPT101B: columns x=0 (primary) and x=10 (secondary); rows y=0 and 12.7
# pin1 P1* (0,0), pin2 P2 (0,12.7), pin3 S1* (10,12.7), pin4 S2 (10,0)
cx, cy = 5.0, 6.35
footprint(
    "ZMPT101B",
    "ZMPT101B current-type voltage transformer, P-S 10.0 mm, rows 12.7 mm, hole 1.1 mm",
    [pad("1", 0, 0, 1.1, 2.2), pad("2", 0, 12.7, 1.1, 2.2),
     pad("3", 10, 12.7, 1.1, 2.2), pad("4", 10, 0, 1.1, 2.2)],
    (cx - 16.7 / 2, cy - 19.2 / 2, cx + 16.7 / 2, cy + 19.2 / 2),
    extra=line("F.SilkS", cx, cy - 9.6, cx, cy + 9.6, 0.2) + text("user", "P | S", cx, cy, "F.SilkS"),
)

# HLK-20M05, origin at body centre, long side along X. AC on -X, outputs on +X.
footprint(
    "HLK-20M05",
    "Hi-Link HLK-20M05 AC-DC module 56x32x22.5 mm; pins 51 x 27 mm, AC pitch 9 mm; pin 1.0 mm",
    [pad("1", -25.5, -4.5, 1.5, 3.0), pad("2", -25.5, 4.5, 1.5, 3.0),
     pad("3", 25.5, -13.5, 1.5, 3.0), pad("4", 25.5, 13.5, 1.5, 3.0)],
    (-28, -16, 28, 16),
    extra=text("user", "AC", -22, 0, "F.SilkS") + text("user", "-Vo", 21.5, -13.5, "F.SilkS")
    + text("user", "+Vo", 21.5, 13.5, "F.SilkS"),
)

# Common-mode choke UU10.5: pins 1 (0,0) 2 (10,0) / 3 (0,13) 4 (10,13)
footprint(
    "CMC_UU10.5",
    "Common mode choke UU10.5 (Coilmaster UU10.5LF dims): pitch 10 mm, rows 13 mm, pin 0.7 mm",
    [pad("1", 0, 0, 1.0, 2.0), pad("2", 10, 0, 1.0, 2.0),
     pad("3", 0, 13, 1.0, 2.0), pad("4", 10, 13, 1.0, 2.0)],
    (-2.5, -2.0, 12.5, 15.0),
)

# PTC radial, lead pitch 5.1 mm
footprint(
    "PTC_Radial_P5.10mm",
    "Radial PTC resettable fuse, lead pitch 5.1 mm, body 7.4 x 3 mm (RXEF250)",
    [pad("1", 0, 0, 1.0, 1.8), pad("2", 5.1, 0, 1.0, 1.8)],
    (2.55 - 3.7, -1.5, 2.55 + 3.7, 1.5),
)
