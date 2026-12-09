#!/usr/bin/env python3
"""Iteration 3: C14 (HTR_IN-HTR_GND bypass) on the island at U1 pins 16/18; R8 moved off the island to the
bottom side below the bridge, fed from the star via by its own B.Cu trace (planes stay tied at one point)."""
import sys
import pcbnew
P = sys.argv[1]
b = pcbnew.LoadBoard(P); mm = pcbnew.ToMM; V = pcbnew.VECTOR2I_MM; MM = pcbnew.FromMM
SYS = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints'
fp = pcbnew.FootprintLoad(SYS + '/Capacitor_SMD.pretty', 'C_0805_2012Metric')
fp.SetReference('C14'); fp.SetValue('100n'); fp.SetFPIDAsString('Capacitor_SMD:C_0805_2012Metric')
fp.SetPath(pcbnew.KIID_PATH('/ce50a738-3ddc-54b4-bc39-72ea668c3d16'))
b.Add(fp); fp.SetPosition(V(115.70, 105.20)); fp.SetOrientationDegrees(180)
fp.Reference().SetTextSize(V(0.8, 0.8)); fp.Reference().SetTextThickness(MM(0.12)); fp.Reference().SetVisible(False)
fp.Value().SetVisible(False)
for p in fp.Pads():
    p.SetNet(b.FindNet('+15V' if p.GetNumber() == '1' else '-15V'))
r8 = b.FindFootprintByReference('R8')
r8.SetPosition(V(116.20, 113.50))
if not r8.IsFlipped():
    r8.Flip(r8.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
r8.SetOrientationDegrees(270)
def near(q, x, y): return abs(mm(q.x) - x) < 0.02 and abs(mm(q.y) - y) < 0.02
def seg_is(t, a, c): return (near(t.GetStart(), *a) and near(t.GetEnd(), *c)) or (near(t.GetStart(), *c) and near(t.GetEnd(), *a))
OLD = [((111.83, 105.82), (111.83, 99.92)), ((111.83, 99.92), (113.22, 98.53)), ((113.22, 98.53), (113.63, 98.53))]
n = 0
for t in list(b.GetTracks()):
    if t.GetClass() != 'PCB_VIA' and t.GetNetname() == '/ZGND' and t.GetLayer() == pcbnew.F_Cu and any(seg_is(t, a, c) for a, c in OLD):
        b.Remove(t); n += 1
print('removed old R8 ZGND tracks', n)
pcbnew.SaveBoard(P, b)
b = pcbnew.LoadBoard(P)
for p in b.FindFootprintByReference('R8').Pads():
    print('R8 pad', p.GetNumber(), p.GetNetname(), round(mm(p.GetPosition().x), 3), round(mm(p.GetPosition().y), 3))
