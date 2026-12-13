#!/bin/bash
# Build one EBM board end to end: board from design.json -> placement -> autoroute -> pours -> DRC.
# Usage: FREEROUTING_JAR=/path/freerouting.jar bash tools/run.sh A|B
set -e
cd "$(dirname "$0")/.."
X=${1:?board A or B}
D=out/EBM_$X
B=$D/EBM_$X.kicad_pcb
rm -rf "$D"
mkdir -p "$D"
# REUSE_SES=1 re-imports the saved autoroute in routes/ instead of running Freerouting again
[ -n "$REUSE_SES" ] && cp "routes/EBM_$X.ses" "$D/" 
python3 tools/make_footprints.py EBM.pretty
python3 tools/build.py "$X" "$B"
cp tools/ebm.kicad_dru "$D/EBM_$X.kicad_dru"
if [ -n "$FREEROUTING_JAR$REUSE_SES" ]; then
  python3 tools/route.py "$B" "$FREEROUTING_JAR"
  cp "$D/EBM_$X.ses" routes/
fi
python3 tools/finish.py "$X" "$B"
[ "$X" = A ] && python3 tools/fixups.py "$B"
kicad-cli pcb drc --severity-error -o "$D/drc.rpt" "$B" >/dev/null 2>&1 || true
grep -E '^\[' "$D/drc.rpt" | sed 's/:.*//' | sort | uniq -c || echo "DRC clean"
