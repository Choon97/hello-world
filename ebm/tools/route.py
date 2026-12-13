"""Autoroute with Freerouting: export Specctra DSN -> freerouting (headless) -> import SES.

Usage: python3 tools/route.py <board.kicad_pcb> <freerouting.jar>
"""
import os
import re
import subprocess
import sys
import pcbnew

path, jar = sys.argv[1], sys.argv[2]
base = os.path.splitext(path)[0]
b = pcbnew.LoadBoard(path)
assert pcbnew.ExportSpecctraDSN(b, base + ".dsn"), "DSN export failed"

# Single-sided (LAYERS=1): through-hole pads exist only on B.Cu for the router, so a top-side route
# must start and end on a via (= jumper hole). The top side is also blocked in the 220 V part and over
# part bodies (rule areas from build.py). Freerouting 2.1 ignores cost settings (an autoroute_settings
# scope in the DSN breaks it), so the number of jumpers is limited by these blockages only.


def sexp_end(s, i):
    """Index just past the balanced s-expression starting at s[i] == '('."""
    depth = 0
    while True:
        c = s[i]
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1


def bottom_only_padstacks(text):
    out, pos = [], 0
    while True:
        i = text.find("(padstack ", pos)
        if i < 0:
            out.append(text[pos:])
            return "".join(out)
        j = sexp_end(text, i)
        block = text[i:j]
        name = block.split(None, 2)[1].strip('"')
        shapes, k = [], 0
        while (k := block.find("(shape", k)) >= 0:
            e = sexp_end(block, k)
            layer = block[k:e].split("(", 2)[2].split()[1]   # (shape (circle F.Cu 1700))
            shapes.append((k, e, layer))
            k = e
        layers = {s[2] for s in shapes}
        if not name.startswith("Via") and {"F.Cu", "B.Cu"} <= layers:
            for k, e, layer in reversed(shapes):     # SMD padstacks (one layer) stay as they are:
                if layer == "F.Cu":                  # bottom parts are front images placed on the back
                    block = block[:k] + block[e:]
        out.append(text[pos:i] + block)
        pos = j


def drop_nets(text, names):
    """Leave nets out of the router's job (single-sided: GND is connected by the copper pour)."""
    for n in names:
        i = text.find(f"(net {n}\n")
        if i >= 0:
            text = text[:i] + text[sexp_end(text, i):]
    return text


def drop_pins(text, pins):
    """Take single pins out of the router's job; tools/autojump.py joins them with a wire jumper."""
    if not pins:
        return text
    return re.sub(r"\(pins ([^)]*)\)",
                  lambda m: "(pins " + " ".join(t for t in m.group(1).split() if t not in pins) + ")", text)


# Single-sided B: J3 pin 1 (+5V, next to J5's TXD/RXD) can only be reached across the UART lines. Left to
# the router it walls J5's TXD pin in; as a jumper it is one short wire beside the header.
JUMPER_PINS = {"EBM_B_1L": ["J3-1"]}

if os.environ.get("LAYERS") == "1":
    dsn = open(base + ".dsn").read()
    dsn = drop_nets(bottom_only_padstacks(dsn), os.environ.get("POUR_NETS", "GND").split(","))
    dsn = drop_pins(dsn, JUMPER_PINS.get(os.path.basename(base), []))
    open(base + ".dsn", "w").write(dsn)
if os.environ.get("REUSE_SES") and os.path.exists(base + ".ses"):
    print("re-using", base + ".ses")
else:
  subprocess.run(
      ["java", "-jar", jar, "-de", base + ".dsn", "-do", base + ".ses",
       "-mp", "40", "--gui.enabled=false"],
      check=True, timeout=int(os.environ.get("ROUTE_TIMEOUT", "900")),
  )
b = pcbnew.LoadBoard(path)
assert pcbnew.ImportSpecctraSES(b, base + ".ses"), "SES import failed"
pcbnew.SaveBoard(path, b)
print("routed:", len(b.GetTracks()), "track segments/vias")
