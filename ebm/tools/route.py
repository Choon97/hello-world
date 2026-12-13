"""Autoroute with Freerouting: export Specctra DSN -> freerouting (headless) -> import SES.

Usage: python3 tools/route.py <board.kicad_pcb> <freerouting.jar>
"""
import os
import subprocess
import sys
import pcbnew

path, jar = sys.argv[1], sys.argv[2]
base = os.path.splitext(path)[0]
b = pcbnew.LoadBoard(path)
assert pcbnew.ExportSpecctraDSN(b, base + ".dsn"), "DSN export failed"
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
