#!/usr/bin/env python3
"""One-shot (2026-12-10): square up the hand-narrowed board outline.
The user moved the side edges in (x 100.0 -> 101.0 and 139.24 -> 138.26); the dragged lines ended 10-20 um out of square
and the bottom-right arc started 10 um from the right edge.  This snaps them: left edge x 101.0, right edge x 138.26,
top edge y 84.0, bottom edge y 143.42, R1.5 corner arcs centred on the corners.  Nothing else on Edge.Cuts is touched.
  KiCad-python3 tools/square_outline.py 3456-ADR1001.kicad_pcb"""
import math
import sys
import pcbnew

fn = sys.argv[1]
mm, V = pcbnew.ToMM, pcbnew.VECTOR2I_MM
b = pcbnew.LoadBoard(fn)
E = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]


def near(p, xy, tol=0.03):
    return abs(mm(p.x) - xy[0]) < tol and abs(mm(p.y) - xy[1]) < tol


def find(kind, a, c):
    r = [d for d in E if d.GetShapeStr() == kind and near(d.GetStart(), a) and near(d.GetEnd(), c)]
    assert len(r) == 1, (kind, a, c, len(r))
    return r[0]


def arc_mid(c, start, end):
    a0 = math.atan2(start[1] - c[1], start[0] - c[0])
    a1 = math.atan2(end[1] - c[1], end[0] - c[0])
    d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi     # the 90 deg way round
    r = math.dist(c, start)
    return c[0] + r * math.cos(a0 + d / 2), c[1] + r * math.sin(a0 + d / 2)


LINES = [  # (found start, found end) -> (new start, new end)
    (((101.02, 141.92), (101.001, 85.491)), ((101.0, 141.92), (101.0, 85.5))),
    (((102.501, 83.991), (127.8, 84.0)), ((102.5, 84.0), (127.8, 84.0))),
    (((138.26, 101.5), (138.25, 141.92)), ((138.26, 101.5), (138.26, 141.92))),
    (((136.74, 143.42), (102.52, 143.42)), ((136.76, 143.42), (102.5, 143.42))),
]
ARCS = [   # (found start, found end) -> (new start, new end, centre)
    (((101.001, 85.491), (102.501, 83.991)), ((101.0, 85.5), (102.5, 84.0), (102.5, 85.5))),
    (((102.52, 143.42), (101.02, 141.92)), ((102.5, 143.42), (101.0, 141.92), (102.5, 141.92))),
    (((138.24, 141.92), (136.74, 143.42)), ((138.26, 141.92), (136.76, 143.42), (136.76, 141.92))),
    (((136.76, 100.0), (138.26, 101.5)), ((136.76, 100.0), (138.26, 101.5), (136.76, 101.5))),
]
todo = [(find('Line', *f), n) for f, n in LINES] + [(find('Arc', *f), n) for f, n in ARCS]
for d, n in todo:
    if d.GetShapeStr() == 'Line':
        d.SetStart(V(*n[0]))
        d.SetEnd(V(*n[1]))
    else:
        s, e, c = n
        d.SetArcGeometry(V(*s), V(*arc_mid(c, s, e)), V(*e))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(fn)
print('outline squared: %d lines, %d arcs' % (len(LINES), len(ARCS)))
