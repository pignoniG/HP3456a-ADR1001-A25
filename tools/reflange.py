#!/usr/bin/env python3
"""KiCad Python: move the cover-flange reference rectangles to island.flange() and refill zones."""
import os, sys
import pcbnew
sys.path.insert(0, os.path.dirname(__file__))
import island
P = sys.argv[1]
b = pcbnew.LoadBoard(P)
fx0, fy0, fx1, fy1 = island.flange()
for d in b.GetDrawings():
    if d.GetLayer() in (pcbnew.Cmts_User, pcbnew.F_Fab) and d.GetClass() == 'PCB_SHAPE' and d.GetShape() == pcbnew.SHAPE_T_RECT:
        d.SetStart(pcbnew.VECTOR2I_MM(fx0, fy0)); d.SetEnd(pcbnew.VECTOR2I_MM(fx1, fy1)); print('flange rect moved')
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(P, b)
print('saved')
