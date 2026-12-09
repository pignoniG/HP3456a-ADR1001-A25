#!/usr/bin/env python3
"""Iteration 1 on the hand-routed board (KiCad Python): R10 ZGND sense from the star on B.Cu,
island-plane islands removed, dangling -18V stub removed.  Edits only the listed items."""
import sys
import pcbnew
P = sys.argv[1]
b = pcbnew.LoadBoard(P); mm = pcbnew.ToMM
def near(a, x, y, tol=0.02): return abs(mm(a.x) - x) < tol and abs(mm(a.y) - y) < tol
def seg_is(t, x1, y1, x2, y2):
    return (near(t.GetStart(), x1, y1) and near(t.GetEnd(), x2, y2)) or (near(t.GetStart(), x2, y2) and near(t.GetEnd(), x1, y1))
DEL = [('/ZGND', pcbnew.F_Cu, (111.83, 105.82, 112.63, 105.82)), ('/ZGND', pcbnew.F_Cu, (112.63, 105.82, 114.12, 107.31)),
       ('/ZGND', pcbnew.F_Cu, (114.12, 107.31, 114.12, 111.16)), ('/ZGND', pcbnew.F_Cu, (114.12, 111.16, 113.97, 111.31)),
       ('-18V', pcbnew.B_Cu, None)]
gone = 0
for t in list(b.GetTracks()):
    if t.GetClass() == 'PCB_VIA':
        continue
    for net, L, s in DEL:
        if t.GetNetname() == net and t.GetLayer() == L:
            if s and seg_is(t, *s) or (s is None and mm(t.GetLength()) < 0.25 and (near(t.GetStart(), 126.05, 126.72, 0.3) or near(t.GetEnd(), 126.05, 126.72, 0.3))):
                b.Remove(t); gone += 1
print('removed', gone)
z = b.FindNet('/ZGND')
for pts in [[(113.63, 98.53), (113.90, 98.80), (113.90, 111.24), (113.97, 111.31)]]:
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I_MM(*a)); t.SetEnd(pcbnew.VECTOR2I_MM(*c))
        t.SetWidth(pcbnew.FromMM(0.3)); t.SetLayer(pcbnew.B_Cu); t.SetNet(z); b.Add(t)
b.BuildConnectivity()
pcbnew.SaveBoard(P, b)
b = pcbnew.LoadBoard(P)
for zn in b.Zones():
    if zn.GetNetname() == '/ZGND':
        zn.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(P, b)
print('saved')
