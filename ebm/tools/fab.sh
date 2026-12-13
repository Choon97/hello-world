#!/bin/bash
# Fabrication outputs for one routed EBM board: Gerbers + drill (zip), pick-and-place, BOM, renders.
# Usage: bash tools/fab.sh A|B          (2-layer)
#        LAYERS=1 bash tools/fab.sh A|B (single-sided EBM_X_1L: bottom copper only, jumpers in the BOM)
set -e
cd "$(dirname "$0")/.."
X=${1:?board A or B}
S=""; [ "$LAYERS" = 1 ] && S=_1L
N=EBM_$X$S
B=out/$N/$N.kicad_pcb
F=fab/$N
rm -rf "$F" && mkdir -p "$F/gerber" img
if [ -n "$S" ]; then
  # single-sided: copper + solder mask on the bottom only; parts named on the top silkscreen;
  # bottom silkscreen/paste for the SMD parts that sit on the copper side
  L=B.Cu,B.Mask,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts
else
  L=F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts
fi
kicad-cli pcb export gerbers --layers "$L" --subtract-soldermask -o "$F/gerber/" "$B" >/dev/null
# the job file describes a 2-layer stack-up (KiCad's minimum); leave it out of the single-sided set
[ -n "$S" ] && rm -f "$F/gerber/"*.gbrjob
kicad-cli pcb export drill --format excellon --excellon-separate-th --generate-map --map-format gerberx2 \
  -o "$F/gerber/" "$B" >/dev/null
kicad-cli pcb export pos --format csv --units mm --side both --exclude-dnp -o "$F/${N}-pos.csv" "$B" >/dev/null
(cd "$F/gerber" && zip -q "../${N}-gerber.zip" ./*)
python3 - "$X" "$F/${N}-bom.csv" "$B" <<'EOF'
import csv, json, sys
import pcbnew
X, out, board = sys.argv[1], sys.argv[2], sys.argv[3]
d = json.load(open(f"spec/EBM_{X}_design.json"))
rows = {}
for p in d["parts"]:
    key = (p["value"], p["footprint"], p.get("mpn", ""), p.get("devicemart", ""), bool(p.get("dnp")))
    rows.setdefault(key, []).append(p["ref"])
# wire jumpers of the single-sided variant (W1..Wn)
for f in pcbnew.LoadBoard(board).GetFootprints():
    if f.GetReference().startswith("W") and f.GetValue().startswith("Jumper"):
        key = (f.GetValue() + " (insulated wire, AWG24)", "jumper holes 0.8 mm", "", "", False)
        rows.setdefault(key, []).append(f.GetReference())
with open(out, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["Refs", "Qty", "Value", "Footprint", "MPN", "Devicemart", "DNP"])
    for (v, fp, mpn, dm, dnp), refs in sorted(rows.items(), key=lambda kv: kv[1][0]):
        w.writerow([" ".join(refs), len(refs), v, fp, mpn, dm, "DNP" if dnp else ""])
print("BOM rows:", len(rows))
EOF
kicad-cli pcb render --side top --quality basic --width 1400 --height 2000 -o "img/${N}_3d_top.png" "$B" >/dev/null 2>&1
kicad-cli pcb render --side bottom --quality basic --width 1400 --height 2000 -o "img/${N}_3d_bottom.png" "$B" >/dev/null 2>&1
ls "$F" "$F/gerber"
