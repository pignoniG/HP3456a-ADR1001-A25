#!/usr/bin/env python3
"""One-shot (2026-12-10): move J2/J3 and the M3 eyelets to the positions measured on a scan of an original A25.

The scan (bottom side, with a ruler, fitted on the nine connector entry holes, J1 kept fixed) gives:
 - the P24-P25 entry rows 22.34 mm apart, not 0.9 in (22.86): J2 and J3 move +0.52 mm in X
   (entry holes X 107.82 -> 108.34, tails 104.01 -> 104.53);
 - the M3 eyelets at H1 (132.32, 104.30) and H2 (106.76, 137.50).
Only the footprints move: tracks, zones and the board outline are not touched (the user re-routes J2/J3 by hand).
Usage: KiCad python3 tools/move_conn_scan.py 3456-ADR1001.kicad_pcb"""
import sys

import pcbnew

DX = 0.52
HOLES = {'H1': (132.32, 104.30), 'H2': (106.76, 137.50)}

mm, V = pcbnew.ToMM, pcbnew.VECTOR2I_MM
fn = sys.argv[1]
b = pcbnew.LoadBoard(fn)
for ref in ('J2', 'J3'):
    f = b.FindFootprintByReference(ref)
    assert abs(mm(f.GetPosition().x) - 104.01) < 0.002, (ref, 'already moved?')
    f.Move(V(DX, 0))
for ref, xy in HOLES.items():
    b.FindFootprintByReference(ref).SetPosition(V(*xy))
b.Save(fn)
for ref in ('J1', 'J2', 'J3', 'H1', 'H2'):
    f = b.FindFootprintByReference(ref)
    print(ref, '(%.3f, %.3f)' % (mm(f.GetPosition().x), mm(f.GetPosition().y)),
          'entry X %.3f' % max(mm(p.GetPosition().x) for p in f.Pads()) if ref[0] == 'J' else '')
