#!/bin/bash
# Build one EBM board end to end: board from design.json -> placement -> autoroute -> pours -> DRC.
# Usage: FREEROUTING_JAR=/path/freerouting.jar bash tools/run.sh A|B
set -e
cd "$(dirname "$0")/.."
X=${1:?board A or B}
D=out/EBM_$X
B=$D/EBM_$X.kicad_pcb
rm -rf "$D"
python3 tools/make_footprints.py EBM.pretty
python3 tools/build.py "$X" "$B"
cp tools/ebm.kicad_dru "$D/EBM_$X.kicad_dru"
if [ -n "$FREEROUTING_JAR" ]; then
  python3 tools/route.py "$B" "$FREEROUTING_JAR"
fi
python3 tools/finish.py "$X" "$B"
kicad-cli pcb drc --severity-error -o "$D/drc.rpt" "$B" >/dev/null 2>&1 || true
grep -E '^\[' "$D/drc.rpt" | sed 's/:.*//' | sort | uniq -c || echo "DRC clean"
