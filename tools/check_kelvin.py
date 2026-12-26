#!/usr/bin/env python3
"""Check the two same-net Kelvin connections that DRC cannot see (KiCad Python, read only):
 - REFGND: without the J3 pin 3 pads, R5 pad 1 must not reach U1 pin 12, C1, C2 or D3;
 - ZGND: without the common point (via, its stubs and teardrops) next to U1 pins 13-15, R10 (U2 sense, TP3) must not reach R8 or D3.
Usage: KiCad python3 tools/check_kelvin.py 3456-ADR1001.kicad_pcb   (exit code 1 = joined)"""
import sys
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
LAYERS = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
mm = pcbnew.ToMM


def groups(net, skip):
    items = []                                      # (name, {layer: polygon set})
    for p in b.GetPads():
        if p.GetNetname() == net:
            items.append((p.GetParentFootprint().GetReference() + '.' + p.GetNumber(), p))
    for t in b.GetTracks():
        if t.GetNetname() == net:
            q = t.GetPosition()
            at = [abs(mm(e.x) - 113.63) < 0.7 and abs(mm(e.y) - 98.53) < 0.7 for e in (t.GetStart(), t.GetEnd())]
            if net == '/ZGND' and all(at):        # the common point next to U1 pins 13-15: via and its stubs
                continue
            items.append(('%s(%.2f,%.2f)' % ('via' if t.GetClass() == 'PCB_VIA' else 'trk', mm(q.x), mm(q.y)), t))
    shapes = []
    for name, it in items:
        if skip(name):
            continue
        d = {}
        for ly in LAYERS:
            if it.IsOnLayer(ly):
                s = pcbnew.SHAPE_POLY_SET()
                it.TransformShapeToPolygon(s, ly, 0, pcbnew.FromMM(0.002), pcbnew.ERROR_INSIDE)
                d[ly] = s
        shapes.append((name, d))
    for z in b.Zones():
        if z.GetNetname() == net and not z.GetIsRuleArea():
            c = z.GetBoundingBox().GetCenter()
            if net == '/ZGND' and z.GetZoneName().startswith('$teardrop') and abs(mm(c.x) - 113.63) < 0.6 and abs(mm(c.y) - 98.53) < 0.6:
                continue                              # teardrops of the common via
            for ly in LAYERS:
                if z.IsOnLayer(ly):
                    f = z.GetFilledPolysList(ly)
                    for i in range(f.OutlineCount()):
                        shapes.append(('zone', {ly: pcbnew.SHAPE_POLY_SET(f.Outline(i))}))
    par = list(range(len(shapes)))

    def find(i):
        while par[i] != i:
            i = par[i]
        return i
    for i in range(len(shapes)):
        for j in range(i):
            if find(i) == find(j):
                continue
            for ly in shapes[i][1].keys() & shapes[j][1].keys():
                x = pcbnew.SHAPE_POLY_SET(shapes[i][1][ly])
                x.BooleanIntersection(shapes[j][1][ly])
                if x.Area() > 0:
                    par[find(i)] = find(j)
                    break
    out = {}
    for i, (name, _) in enumerate(shapes):
        out.setdefault(find(i), []).append(name)
    return list(out.values())


bad = False
for net, skip, sense, power in (('REFGND', lambda n: n == 'J3.3', 'R5.1', ('U1.12', 'C1.1', 'C2.1', 'D3.1')),
                                ('/ZGND', lambda n: False, 'R10.1', ('R8.1', 'D3.2'))):
    g = next(g for g in groups(net, skip) if sense in g)
    hit = [p for p in power if p in g]
    bad |= bool(hit)
    print(net, 'sense group:', ' '.join(sorted(set(n for n in g if not n.startswith('trk')))), '->', 'JOINED TO ' + ' '.join(hit) if hit else 'OK')
sys.exit(bad)
