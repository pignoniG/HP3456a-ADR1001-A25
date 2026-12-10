#!/usr/bin/env python3
"""One-shot (2026-12-10): put U2 pin 1 outside the TAP guard, in a bare ZGND ring of its own.
After tools/untie_u2_pin1.py pin 1 floats.  On the ADA4522-1 it is NIC (harmless), but on an ADA4523-1 (SD) or an
OP07-type part (offset trim) it sits some volts from TAP: 0.67 mm from pin 2, 0.44 mm from the TAP branch to C10 and
0.9 mm from C10-2.
  - TAP branch to C10-2 moved off pin 1: it leaves the J2-1 diagonal at (113.78, 121.88), runs at 45 deg to
    (115.64, 120.02), then straight to C10-2 (replaces the old stub that doubled back along the diagonal).
  - Bare ZGND ring round pin 1: 0.2 mm track above it (y 121.1) and left of it (x 115.33); between pins 1 and 2 a
    0.15 mm copper line (y 122.58), like the 2/3 line (a 0.2 mm track would break the 0.25 mm netclass clearance).
    The guard vertical at x 118.2 closes the ring; its 11 um jog (left from the old pin 1 stub) is straightened.
  - The bare top clips U2's own pin-1 triangle, so a board-level silkscreen arrow left of the ring marks pin 1.
  KiCad-python3 tools/ring_u2_pin1.py 3456-ADR1001.kicad_pcb"""
import sys
import pcbnew

fn = sys.argv[1]
mm, V, F = pcbnew.ToMM, pcbnew.VECTOR2I_MM, pcbnew.F_Cu
b = pcbnew.LoadBoard(fn)
TR = list(b.GetTracks())               # look everything up first: after a b.Remove() the swig wrappers break in KiCad 9
DEAD = []


def near(p, xy, tol=0.002):
    return abs(mm(p.x) - xy[0]) < tol and abs(mm(p.y) - xy[1]) < tol


def find(net, a, c):
    r = [t for t in TR if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == net and t.GetLayer() == F
         and ((near(t.GetStart(), a) and near(t.GetEnd(), c)) or (near(t.GetStart(), c) and near(t.GetEnd(), a)))]
    assert len(r) == 1, (net, a, c, len(r))
    return r[0]


def drop(net, a, c):
    DEAD.append(find(net, a, c))          # removed at the end


def track(net, a, c, w, bare):
    t = pcbnew.PCB_TRACK(b)
    t.SetLayer(F)
    t.SetStart(V(*a))
    t.SetEnd(V(*c))
    t.SetWidth(pcbnew.FromMM(w))
    t.SetNet(b.FindNet(net))
    t.SetHasSolderMask(bare)          # True = opening in F.Mask over the copper (bare guard)
    b.Add(t)


def line(net, a, c, w, bare):
    s = pcbnew.PCB_SHAPE(b)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetLayer(F)
    s.SetStart(V(*a))
    s.SetEnd(V(*c))
    s.SetWidth(pcbnew.FromMM(w))
    s.SetNet(b.FindNet(net))
    s.SetHasSolderMask(bare)
    b.Add(s)


# TAP: new branch to C10-2
for a, c in (((115.115, 123.215), (114.200, 122.300)), ((114.200, 122.300), (116.480, 120.020)),
             ((116.480, 120.020), (117.240, 120.020))):
    drop('/TAP', a, c)
B = (113.78, 121.88)                  # on the J2-1 diagonal (x - y = -8.1)
d = find('/TAP', (110.993, 119.093), (115.115, 123.215))
if near(d.GetStart(), (110.993, 119.093)):
    d.SetEnd(V(*B))
else:
    d.SetStart(V(*B))
track('/TAP', B, (115.115, 123.215), 0.3, False)
track('/TAP', B, (115.64, 120.02), 0.3, False)
track('/TAP', (115.64, 120.02), (117.24, 120.02), 0.3, False)

# ZGND: straight vertical at x 118.2, split where the ring joins
for a, c in (((118.200, 119.262), (118.200, 121.934)), ((118.200, 121.934), (118.211, 121.945)),
             ((118.211, 121.945), (118.211, 123.422)), ((118.211, 123.422), (117.783, 123.850))):
    drop('/ZGND', a, c)
for a, c in (((118.2, 119.262), (118.2, 121.1)), ((118.2, 121.1), (118.2, 122.58)),
             ((118.2, 122.58), (118.2, 123.433)), ((118.2, 123.433), (117.783, 123.85))):
    track('/ZGND', a, c, 0.3, True)
# ring round pin 1
track('/ZGND', (118.2, 121.1), (115.33, 121.1), 0.2, True)
track('/ZGND', (115.33, 121.1), (115.33, 122.58), 0.2, True)
line('/ZGND', (115.33, 122.58), (118.2, 122.58), 0.15, True)

# pin-1 arrow on the silkscreen, left of the ring, pointing at pin 1
p = pcbnew.PCB_SHAPE(b)
p.SetShape(pcbnew.SHAPE_T_POLY)
p.SetLayer(pcbnew.F_SilkS)
p.SetPolyPoints([V(114.35, 121.70), V(114.35, 122.20), V(114.80, 121.95)])
p.SetFilled(True)
p.SetWidth(pcbnew.FromMM(0.1))
b.Add(p)

for t in DEAD:
    b.Remove(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(fn)
print('TAP branch moved off pin 1; bare ZGND ring round U2 pin 1; pin-1 arrow added')
