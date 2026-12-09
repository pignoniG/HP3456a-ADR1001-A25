"""KiCad Python: dump courtyards (and THT pin tails, which stick out of the bottom) to JSON for tools/cover_clash.py.
usage: crtdump.py board.kicad_pcb out.json"""
import json
import sys

import pcbnew

mm = pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1])
out = []
for f in b.GetFootprints():
    ref = f.GetReference()
    if ref in ('COV1', 'H3', 'H4'):              # the cover itself and its own screw holes
        continue
    side = 'B' if f.IsFlipped() else 'F'
    crt = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd)
    for i in range(crt.OutlineCount()):
        o = crt.Outline(i)
        out.append([ref, side, [[mm(o.CPoint(k).x), mm(o.CPoint(k).y)] for k in range(o.PointCount())]])
    if not crt.OutlineCount():
        bb = f.GetBoundingBox(False)
        out.append([ref, side, [[mm(bb.GetLeft()), mm(bb.GetTop())], [mm(bb.GetRight()), mm(bb.GetTop())],
                                [mm(bb.GetRight()), mm(bb.GetBottom())], [mm(bb.GetLeft()), mm(bb.GetBottom())]]])
    for p in f.Pads():
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and side == 'F' and not ref.startswith('H'):
            out.append([f'{ref}.{p.GetNumber()}', 'B', [[mm(p.GetPosition().x), mm(p.GetPosition().y)]]])
json.dump(out, open(sys.argv[2], 'w'))
print(len(out), 'shapes ->', sys.argv[2])
