#!/bin/sh
# regenerate dump + review plot:  tools/look.sh out.png [x0 y0 x1 y1]
D=$(cd "$(dirname "$0")/.." && pwd)
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
OUT=$1; shift
$KPY "$D/tools/pcbdump.py" "$D/3456-ADR1001.kicad_pcb" /tmp/pcbdump_$$.json 2>&1 | grep -v assert
python3 "$D/tools/pcbplot.py" /tmp/pcbdump_$$.json "$OUT" "$@"
rm -f /tmp/pcbdump_$$.json
