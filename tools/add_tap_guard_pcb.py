#!/usr/bin/env python3
"""One-shot (2026-12-10), board part of tools/add_tap_guard.py: put J2 pin 2 (entry and tail pads) and U2 pin 1 on
/ZGND, as "Update PCB from Schematic" would.  No copper is added: the guard ring is routed by hand.
Usage: KiCad python3 tools/add_tap_guard_pcb.py 3456-ADR1001.kicad_pcb"""
import sys

import pcbnew

fn = sys.argv[1]
b = pcbnew.LoadBoard(fn)
net = b.FindNet('/ZGND')
assert net is not None
for ref, num in (('J2', '2'), ('U2', '1')):
    pads = [p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() == num]
    assert pads, (ref, num)
    for p in pads:
        old = p.GetNetname()
        p.SetNet(net)
        p.SetPinType('passive')
        if ref == 'U2':
            p.SetPinFunction('')
        print(ref, num, '(%.2f, %.2f)' % (pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)), old, '->', p.GetNetname())
b.BuildConnectivity()
b.Save(fn)
