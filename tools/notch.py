#!/usr/bin/env python3
"""KiCad Python: mill away the empty top-right corner (outside the original A25 outline, right of the cover).
Replaces the top edge, the top-right arc and the right edge of the board outline."""
import sys
import pcbnew
P = sys.argv[1]; mode = sys.argv[2]
b = pcbnew.LoadBoard(P); mm = pcbnew.ToMM; V = pcbnew.VECTOR2I_MM; MM = pcbnew.FromMM
NX, Y_ORIG, R, XR, YT = 129.3, 100.0, 1.5, 139.24, 84.0
if mode == 'remove':
    n = 0
    for d in list(b.GetDrawings()):
        if d.GetLayer() != pcbnew.Edge_Cuts:
            continue
        bb = d.GetBoundingBox(); x0, y0, x1, y1 = (mm(v) for v in (bb.GetX(), bb.GetY(), bb.GetRight(), bb.GetBottom()))
        top = y1 < YT + 0.2 and x0 > 101.0                # top edge
        arc = x0 > 137.5 and y1 < 86.0                     # top-right corner arc
        right = x0 > XR - 0.2 and y0 < 86.0                # right edge
        if top or arc or right:
            b.Remove(d); n += 1
    print('removed', n)
else:
    def seg(a, c):
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(*a)); s.SetEnd(V(*c))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); b.Add(s)
    def arc(a, m, c):
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_ARC); s.SetArcGeometry(V(*a), V(*m), V(*c))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); b.Add(s)
    k = 0.29289321881 * R     # R (1 - 1/sqrt2)
    seg((101.5, YT), (NX - R, YT))
    arc((NX - R, YT), (NX - k, YT + k), (NX, YT + R))
    seg((NX, YT + R), (NX, Y_ORIG - R))
    arc((NX, Y_ORIG - R), (NX + k, Y_ORIG - k), (NX + R, Y_ORIG))       # inside corner (mill radius)
    seg((NX + R, Y_ORIG), (XR - R, Y_ORIG))
    arc((XR - R, Y_ORIG), (XR - k, Y_ORIG + k), (XR, Y_ORIG + R))
    seg((XR, Y_ORIG + R), (XR, 141.92))
    print('added notch outline')
pcbnew.SaveBoard(P, b)
