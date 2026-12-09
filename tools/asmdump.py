#!/usr/bin/env python3
"""KiCad Python: dump footprints (ref, value, side, pads, courtyard) and board edges for tools/assembly.py."""
import json, sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
out = dict(fps=[], edges=[])
for f in b.GetFootprints():
    bot = f.IsFlipped()
    c = f.GetCourtyard(pcbnew.B_CrtYd if bot else pcbnew.F_CrtYd).BBox()
    pads = []
    for p in f.Pads():
        bb = p.GetBoundingBox()
        pads.append(dict(num=p.GetNumber(), net=p.GetNetname(), circle=p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE,
                         th=p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH),
                         box=[mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom())]))
    out['fps'].append(dict(ref=f.GetReference(), value=f.GetValue(), fp=f.GetFPIDAsString().split(':')[-1], bot=bot,
                           x=mm(f.GetPosition().x), y=mm(f.GetPosition().y), rot=f.GetOrientationDegrees(),
                           crt=[mm(c.GetX()), mm(c.GetY()), mm(c.GetRight()), mm(c.GetBottom())], pads=pads,
                           dnp=f.IsDNP() if hasattr(f, 'IsDNP') else False))
for d in b.GetDrawings():
    if d.GetLayer() != pcbnew.Edge_Cuts:
        continue
    if d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
        out['edges'].append(['L', mm(d.GetStart().x), mm(d.GetStart().y), mm(d.GetEnd().x), mm(d.GetEnd().y)])
    elif d.GetShape() == pcbnew.SHAPE_T_ARC:
        m = d.GetArcMid()
        out['edges'].append(['A', mm(d.GetStart().x), mm(d.GetStart().y), mm(m.x), mm(m.y), mm(d.GetEnd().x), mm(d.GetEnd().y)])
    elif d.GetShape() == pcbnew.SHAPE_T_CIRCLE:
        out['edges'].append(['C', mm(d.GetCenter().x), mm(d.GetCenter().y), mm(d.GetRadius())])
json.dump(out, open(sys.argv[2], 'w'))
print(len(out['fps']), 'footprints', len(out['edges']), 'edges')
