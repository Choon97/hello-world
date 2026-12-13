#!/bin/bash
# Build one EBM board end to end: board from design.json -> placement -> autoroute -> pours -> DRC.
# Usage: FREEROUTING_JAR=/path/freerouting.jar bash tools/run.sh A|B
#        LAYERS=1 ... builds the single-sided variant (EBM_A_1L / EBM_B_1L, B.Cu only + wire jumpers)
set -e
cd "$(dirname "$0")/.."
X=${1:?board A or B}
S=""; [ "$LAYERS" = 1 ] && S=_1L
N=EBM_$X$S
D=out/$N
B=$D/$N.kicad_pcb
rm -rf "$D"
mkdir -p "$D"
# REUSE_SES=1 re-imports the saved autoroute in routes/ instead of running Freerouting again
[ -n "$REUSE_SES" ] && cp "routes/$N.ses" "$D/"
python3 tools/make_footprints.py EBM.pretty
python3 tools/build.py "$X" "$B"
cp tools/ebm.kicad_dru "$D/$N.kicad_dru"
if [ -n "$FREEROUTING_JAR$REUSE_SES" ]; then
  python3 tools/route.py "$B" "$FREEROUTING_JAR"
  cp "$D/$N.ses" routes/
fi
[ -n "$S" ] && python3 tools/jumpers.py "$B"
python3 tools/finish.py "$X" "$B"
[ -n "$S" ] && python3 tools/autojump.py "$B"
[ -z "$S" ] && [ "$X" = A ] && python3 tools/fixups.py "$B"
kicad-cli pcb drc --severity-error -o "$D/drc.rpt" "$B" >/dev/null 2>&1 || true
grep -E '^\[' "$D/drc.rpt" | sed 's/:.*//' | sort | uniq -c || echo "DRC clean"
