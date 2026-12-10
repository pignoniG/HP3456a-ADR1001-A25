#!/usr/bin/env python3
"""One-shot (2026-12-10), on the user's hand-routed TAP guard (ZGND, F.Cu):
 - DRC fix: the 0.2 mm copper line (gr_line, ZGND) between U2 pins 2 and 3 was 0.225/0.245 mm from the pads; it is
   now 0.15 mm wide and centred between them at y 123.85 (0.26 mm each side);
 - U2 pin 1 (NIC, ZGND) joined to the guard vertical at x 118.211 with a short stub (the vertical is split there);
 - bottom copy: on B.Cu the TAP copper is only J2-1 (entry and tail, through hole), so the ring is copied around J2
   only. The top ring's left part is copied as it is; its right side closes at x 110.0 instead of following the top
   diagonal, which would cross the REFGND B.Cu trace from J3-3 (and under U2 the bottom holds C11/C12, no TAP).
   The bottom ring is tied to ZGND through J2-2's two through-hole pads;
 - solder mask opened on the guard tracks, top and bottom, except where a track passes within 0.3 mm of a pad of
   another net (between C10's pads, at the U2 pin 2/3 gap), where bare copper could catch a solder bridge under the
   part. The B.Cu ZGND sense trace stays covered.
Usage: KiCad python3 tools/guard_bottom_mask.py 3456-ADR1001.kicad_pcb"""
import sys

import pcbnew

mm, V, IU = pcbnew.ToMM, pcbnew.VECTOR2I_MM, pcbnew.FromMM
fn = sys.argv[1]
b = pcbnew.LoadBoard(fn)
ZGND = b.FindNet('/ZGND')
F, B = pcbnew.F_Cu, pcbnew.B_Cu
W = IU(0.3)
KEEP_MASK = 0.3          # mm: keep the mask on guard tracks closer than this to another net's pad


def near(p, xy, tol=0.002):
    return abs(mm(p.x) - xy[0]) < tol and abs(mm(p.y) - xy[1]) < tol


def seg(a, c, layer=F):
    hit = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == '/ZGND' and t.GetLayer() == layer
           and ((near(t.GetStart(), a) and near(t.GetEnd(), c)) or (near(t.GetStart(), c) and near(t.GetEnd(), a)))]
    assert len(hit) == 1, (a, c, len(hit))
    return hit[0]


def add(a, c, layer):
    t = pcbnew.PCB_TRACK(b)
    t.SetLayer(layer); t.SetWidth(W); t.SetNet(ZGND)
    t.SetStart(V(*a)); t.SetEnd(V(*c))
    b.Add(t)
    return t


# 1. the copper line between U2 pins 2 and 3: centred, 0.15 mm
g = [d for d in b.GetDrawings() if d.GetLayer() == F and d.GetClass() == 'PCB_SHAPE' and d.GetNetname() == '/ZGND'
     and abs(mm(d.GetStart().y) - 123.86) < 0.02 and abs(mm(d.GetEnd().y) - 123.86) < 0.02]
assert len(g) == 1, len(g)
g[0].SetStart(V(mm(g[0].GetStart().x), 123.85)); g[0].SetEnd(V(mm(g[0].GetEnd().x), 123.85))
g[0].SetWidth(IU(0.15))

# 2. U2 pin 1 joined to the guard vertical at x 118.211 (split there)
XV, YP1 = 118.211, 121.945
v = seg((XV, 119.251), (XV, 123.422))
v.SetStart(V(XV, 119.251)); v.SetEnd(V(XV, YP1))
add((XV, YP1), (XV, 123.422), F)
add((116.66, YP1), (XV, YP1), F)

# 3. bottom ring around J2-1 (J2-2 entry 108.34/113.24 and tail 104.53/113.24 carry it to ZGND)
ring = [((108.34, 113.24), (104.53, 113.24)), ((104.53, 113.24), (103.00, 113.24)), ((103.00, 113.24), (102.37, 113.87)),
        ((102.37, 113.87), (102.37, 116.61)), ((102.37, 116.61), (103.66, 117.90)), ((103.66, 117.90), (110.00, 117.90)),
        ((110.00, 117.90), (110.00, 114.79)), ((110.00, 114.79), (108.45, 113.24)), ((108.45, 113.24), (108.34, 113.24))]
for a, c in ring:
    add(a, c, B)

# 4. open the mask on the guard tracks: ZGND off the island (y > 108), not the B.Cu sense trace (x > 113),
#    and not where a track comes within KEEP_MASK of another net's pad on its layer
pads = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() != '/ZGND']
opened, kept = 0, []
for t in b.GetTracks():
    if t.GetClass() != 'PCB_TRACK' or t.GetNetname() != '/ZGND':
        continue
    if max(mm(t.GetStart().y), mm(t.GetEnd().y)) <= 108:
        continue
    lay = t.GetLayer()
    if lay == B and min(mm(t.GetStart().x), mm(t.GetEnd().x)) > 113:
        continue
    ts = t.GetEffectiveShape(lay)
    close = [p for p in pads if p.IsOnLayer(lay) and ts.Collide(p.GetEffectiveShape(lay), IU(KEEP_MASK))]
    if close:
        kept.append((b.GetLayerName(lay), (round(mm(t.GetStart().x), 2), round(mm(t.GetStart().y), 2)),
                     (round(mm(t.GetEnd().x), 2), round(mm(t.GetEnd().y), 2)),
                     sorted({'%s-%s' % (p.GetParentFootprint().GetReference(), p.GetNumber()) for p in close})))
        continue
    t.SetHasSolderMask(True)
    opened += 1

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(fn)
print('guard: pin 2/3 line 0.15 mm centred, U2-1 stub, %d bottom tracks, mask opened on %d tracks' % (len(ring), opened))
for k in kept:
    print('  mask kept on', *k)
