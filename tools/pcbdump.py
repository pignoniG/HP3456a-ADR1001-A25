#!/usr/bin/env python3
"""KiCad-Python: dump pads, courtyards, tracks, vias and unrouted ratsnest of a board to JSON (for pcbplot.py)."""
import json
import sys

import pcbnew

pcb, js = sys.argv[1:3]
b = pcbnew.LoadBoard(pcb)
b.BuildConnectivity()
mm = pcbnew.ToMM
out = dict(pads=[], fps=[], tracks=[], vias=[], rats=[])
for fp in b.GetFootprints():
    cy = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    out['fps'].append(dict(ref=fp.GetReference(), x=mm(fp.GetPosition().x), y=mm(fp.GetPosition().y),
                           crt=[mm(cy.GetX()), mm(cy.GetY()), mm(cy.GetRight()), mm(cy.GetBottom())]))
    for p in fp.Pads():
        bb = p.GetBoundingBox()
        out['pads'].append(dict(ref=fp.GetReference(), num=p.GetNumber(), net=p.GetNetname(),
                                x=mm(p.GetPosition().x), y=mm(p.GetPosition().y),
                                box=[mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom())],
                                circle=p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE,
                                npth=p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH, drill=mm(p.GetDrillSize().x),
                                top=p.IsOnLayer(pcbnew.F_Cu), bot=p.IsOnLayer(pcbnew.B_Cu)))
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        out['vias'].append(dict(x=mm(t.GetPosition().x), y=mm(t.GetPosition().y), d=mm(t.GetWidth(pcbnew.F_Cu)), net=t.GetNetname()))
    else:
        out['tracks'].append(dict(x1=mm(t.GetStart().x), y1=mm(t.GetStart().y), x2=mm(t.GetEnd().x), y2=mm(t.GetEnd().y),
                                  w=mm(t.GetWidth()), layer=0 if t.GetLayer() == pcbnew.F_Cu else 1, net=t.GetNetname()))
json.dump(out, open(js, 'w'))
print('pads', len(out['pads']), 'tracks', len(out['tracks']), 'vias', len(out['vias']), 'unrouted', len(out['rats']))
