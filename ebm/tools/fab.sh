#!/bin/bash
# Fabrication outputs for one routed EBM board: Gerbers + drill (zip), pick-and-place, BOM, renders.
# Usage: bash tools/fab.sh A|B
set -e
cd "$(dirname "$0")/.."
X=${1:?board A or B}
B=out/EBM_$X/EBM_$X.kicad_pcb
F=fab/EBM_$X
rm -rf "$F" && mkdir -p "$F/gerber" img
kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts \
  --subtract-soldermask -o "$F/gerber/" "$B" >/dev/null
kicad-cli pcb export drill --format excellon --excellon-separate-th --generate-map --map-format gerberx2 \
  -o "$F/gerber/" "$B" >/dev/null
kicad-cli pcb export pos --format csv --units mm --side both --exclude-dnp -o "$F/EBM_${X}-pos.csv" "$B" >/dev/null
(cd "$F/gerber" && zip -q "../EBM_${X}-gerber.zip" ./*)
python3 - "$X" "$F/EBM_${X}-bom.csv" <<'EOF'
import csv, json, sys
X, out = sys.argv[1], sys.argv[2]
d = json.load(open(f"spec/EBM_{X}_design.json"))
rows = {}
for p in d["parts"]:
    key = (p["value"], p["footprint"], p.get("mpn", ""), p.get("devicemart", ""), bool(p.get("dnp")))
    rows.setdefault(key, []).append(p["ref"])
with open(out, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["Refs", "Qty", "Value", "Footprint", "MPN", "Devicemart", "DNP"])
    for (v, fp, mpn, dm, dnp), refs in sorted(rows.items(), key=lambda kv: kv[1][0]):
        w.writerow([" ".join(refs), len(refs), v, fp, mpn, dm, "DNP" if dnp else ""])
print("BOM rows:", len(rows))
EOF
kicad-cli pcb render --side top --quality basic --width 1400 --height 2000 -o "img/EBM_${X}_3d_top.png" "$B" >/dev/null 2>&1
kicad-cli pcb render --side bottom --quality basic --width 1400 --height 2000 -o "img/EBM_${X}_3d_bottom.png" "$B" >/dev/null 2>&1
ls "$F" "$F/gerber"
