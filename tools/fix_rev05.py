#!/usr/bin/env python3
"""Rev 0.5 board edit, in place on the hand-routed board (KiCad Python):
 - R13 47R -> 1.0k, moved OFF the island to the bottom side next to R8 (+15V via on the C5 trace, VIN via-in-pad
   with a short top trace to C13 pin 1).  The island +15V and VIN traces that met at the old R13 pads are rejoined.
 - C14 100n 0805 -> 4.7u 1206 (HTR_IN/HTR_GND bypass, datasheet >= 1 uF), VIN trace on the island rerouted
   below it along the island edge.
 - C4 100n -> 2.2u (same 0805 footprint).
Usage: KiCad python3 tools/fix_rev05.py 3456-ADR1001.kicad_pcb"""
import sys
import pcbnew

P = sys.argv[1]
b = pcbnew.LoadBoard(P)
mm = pcbnew.ToMM
V = pcbnew.VECTOR2I_MM
MM = pcbnew.FromMM
SYS = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints'
W = MM(0.3)


def near(q, x, y, tol=0.01):
    return abs(mm(q.x) - x) < tol and abs(mm(q.y) - y) < tol


TRACKS = list(b.GetTracks())   # snapshot: after b.Remove() pcbnew iteration returns SwigPyObject


def find_seg(net, layer, a, c):
    for t in TRACKS:
        if t.GetClass() == 'PCB_VIA' or t.GetNetname() != net or t.GetLayer() != layer:
            continue
        if (near(t.GetStart(), *a) and near(t.GetEnd(), *c)) or (near(t.GetStart(), *c) and near(t.GetEnd(), *a)):
            return t
    raise SystemExit(f'segment not found {net} {a} {c}')


def seg(net, layer, a, c):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(W); t.SetLayer(layer); t.SetNet(b.FindNet(net))
    b.Add(t)


def via(net, x, y):
    ref = next(t for t in TRACKS if t.GetClass() == 'PCB_VIA')
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(ref.GetWidth(pcbnew.F_Cu)); v.SetDrill(ref.GetDrill())
    v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(b.FindNet(net))
    b.Add(v)


F, B = pcbnew.F_Cu, pcbnew.B_Cu

# ---- island: +15V and VIN used to pass through the R13 pads
gone = [find_seg('+15V', F, a, c) for a, c in (((118.14, 103.2525), (118.5975, 103.71)),
                                                  ((118.5975, 103.71), (117.669, 104.6385)),
                                                  ((117.669, 104.6385), (117.6615, 104.6385)))]
gone += [find_seg('/VIN', F, a, c) for a, c in (((116.31, 107.82), (117.51, 106.6225)),
                                                 ((117.51, 106.6225), (120.4225, 103.71)))]
for t in gone:
    b.Remove(t)
seg('+15V', F, (117.6615, 104.6385), (118.14, 104.16))
seg('+15V', F, (118.14, 104.16), (118.14, 103.2525))
for a, c in (((116.31, 107.82), (116.31, 107.1)), ((116.31, 107.1), (119.0, 107.1)),
             ((119.0, 107.1), (120.4225, 105.6775)), ((120.4225, 105.6775), (120.4225, 103.71))):
    seg('/VIN', F, a, c)

# ---- C14: 0805 -> 1206
old = b.FindFootprintByReference('C14')
fp = pcbnew.FootprintLoad(SYS + '/Capacitor_SMD.pretty', 'C_1206_3216Metric')
fp.SetFPIDAsString('Capacitor_SMD:C_1206_3216Metric')
fp.SetReference('C14'); fp.SetValue('4.7u'); fp.SetPath(old.GetPath())
for f in old.GetFields():
    if not f.IsMandatory() and not fp.HasField(f.GetName()):
        fp.SetField(f.GetName(), f.GetText())
fp.Reference().SetTextSize(V(0.8, 0.8)); fp.Reference().SetTextThickness(MM(0.12))
fp.Reference().SetVisible(old.Reference().IsVisible()); fp.Value().SetVisible(False)
b.Remove(old)
b.Add(fp)
fp.SetPosition(V(116.25, 105.2)); fp.SetOrientationDegrees(180)
for p in fp.Pads():
    p.SetNet(b.FindNet('+15V' if p.GetNumber() == '1' else '-15V'))

# ---- C4 value
b.FindFootprintByReference('C4').SetValue('2.2u')

# ---- R13: 1.0k, bottom side, vertical, VIN pad (2) up
r13 = b.FindFootprintByReference('R13')
r13.SetValue('1.0k')
if not r13.IsFlipped():
    r13.Flip(r13.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
r13.SetPosition(V(118.5, 112.55))
for ang in (90, 270):
    r13.SetOrientationDegrees(ang)
    p2 = next(p for p in r13.Pads() if p.GetNumber() == '2')
    if mm(p2.GetPosition().y) < 112.55:
        break
r13.Reference().SetVisible(True)
pads = {p.GetNumber(): (round(mm(p.GetPosition().x), 4), round(mm(p.GetPosition().y), 4)) for p in r13.Pads()}
print('R13 pads', pads)
x2, y2 = pads['2']
x1, y1 = pads['1']
via('/VIN', x2, y2)                                   # via in R13 pad 2
seg('/VIN', F, (x2, y2), (x2 - 1.3, y2 + 1.3))        # to C13 pin 1
via('+15V', 117.85, 114.4)                            # on the top +15V trace C5 -> bridge
seg('+15V', B, (117.85, 114.4), (118.5, 113.75))      # into R13 pad 1
pcbnew.SaveBoard(P, b)
print('saved', P)
