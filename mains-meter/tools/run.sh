#!/bin/bash
# Regenerate layout from the .zen, place parts, autoroute with Freerouting, fill zones, DRC.
# Usage: FREEROUTING_JAR=/path/freerouting.jar bash tools/run.sh
set -e
cd "$(dirname "$0")/.."
B=layout/mains_meter/mains_meter.kicad_pcb
rm -rf layout
pcb layout mains_meter.zen
cp tools/mains_meter.kicad_dru layout/mains_meter/
python3 tools/place.py "$B"
if [ -n "$FREEROUTING_JAR" ]; then
  python3 tools/route.py "$B" "$FREEROUTING_JAR"
fi
python3 tools/finish.py "$B"
kicad-cli pcb drc --severity-error -o layout/drc.rpt "$B" || true
