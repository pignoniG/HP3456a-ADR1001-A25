#!/usr/bin/env python3
"""KiCad Python: replace the island slot Edge.Cuts (and the cover flange outline on Cmts.User/F.Fab) of the
existing, hand-routed board with the current tools/island.py geometry.  Nothing else is touched."""
import os, sys
import pcbnew
sys.path.insert(0, os.path.dirname(__file__))
import island
from gen_pcb import add_slot
P = sys.argv[1]
b = pcbnew.LoadBoard(P); mm = pcbnew.ToMM
ox0, oy0, ox1, oy1 = island.outer()
box = (ox0 - 1.0, oy0 - 1.0, ox1 + 1.0, oy1 + 1.0)
n = 0
for d in list(b.GetDrawings()):
    if d.GetLayer() != pcbnew.Edge_Cuts or d.GetClass() != 'PCB_SHAPE':
        continue
    bb = d.GetBoundingBox()
    x0, y0, x1, y1 = (mm(v) for v in (bb.GetX(), bb.GetY(), bb.GetRight(), bb.GetBottom()))
    if x0 >= box[0] and y0 >= box[1] and x1 <= box[2] and y1 <= box[3]:
        b.Remove(d); n += 1
print('removed', n, 'slot edges')
add_slot(b)
pcbnew.SaveBoard(P, b)
print('saved (flange rectangle on Cmts.User/F.Fab: run tools/reflange.py; zones: refill)')
