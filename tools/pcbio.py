#!/usr/bin/env python3
"""KiCad-Python helper for route.py.
  pcbio.py export <pcb> <json>   pads, board box  -> json (removes nothing)
  pcbio.py apply  <pcb> <json>   replace all tracks/vias with the ones in json
"""
import json
import sys

import pcbnew

mode, pcb, js = sys.argv[1:4]
board = pcbnew.LoadBoard(pcb)
mm = pcbnew.ToMM
if mode == 'export':
    bb = board.GetBoardEdgesBoundingBox()
    pads = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            p = pad.GetPosition()
            b = pad.GetBoundingBox()
            pads.append(dict(
                ref=fp.GetReference(), num=pad.GetNumber(), net=pad.GetNetname(),
                x=mm(p.x), y=mm(p.y), npth=pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH,
                drill=mm(pad.GetDrillSize().x),
                top=pad.IsOnLayer(pcbnew.F_Cu), bot=pad.IsOnLayer(pcbnew.B_Cu),
                circle=pad.GetShape() == pcbnew.PAD_SHAPE_CIRCLE, size=mm(pad.GetSize().x),
                box=[mm(b.GetX()), mm(b.GetY()), mm(b.GetRight()), mm(b.GetBottom())]))
    json.dump(dict(box=[mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetWidth()), mm(bb.GetHeight())], pads=pads),
              open(js, 'w'))
else:
    d = json.load(open(js))
    for t in list(board.GetTracks()):
        board.Remove(t)
    for t in d['tracks']:
        tr = pcbnew.PCB_TRACK(board)
        tr.SetStart(pcbnew.VECTOR2I_MM(t['x1'], t['y1'])); tr.SetEnd(pcbnew.VECTOR2I_MM(t['x2'], t['y2']))
        tr.SetWidth(pcbnew.FromMM(t['w'])); tr.SetLayer(pcbnew.F_Cu if t['layer'] == 0 else pcbnew.B_Cu)
        tr.SetNet(board.FindNet(t['net']))
        board.Add(tr)
    for v in d['vias']:
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(pcbnew.VECTOR2I_MM(v['x'], v['y']))
        via.SetWidth(pcbnew.FromMM(v['d'])); via.SetDrill(pcbnew.FromMM(v['drill']))
        via.SetNet(board.FindNet(v['net']))
        board.Add(via)
    board.BuildConnectivity()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(pcb, board)
    print('applied', len(d['tracks']), 'tracks', len(d['vias']), 'vias')
