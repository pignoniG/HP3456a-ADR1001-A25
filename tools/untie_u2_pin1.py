#!/usr/bin/env python3
"""One-shot (2026-12-10): take U2 pin 1 off the ZGND guard again (undoes that part of tools/add_tap_guard.py).
Pin 1 is NIC on the ADA4522-1, but SD (shutdown) on the ADA4523-1 and offset trim on OP07-type parts: tied to ZGND
it would shut an ADA4523 down or upset an OP07's offset.  Left free, every usual single op amp fits.
  python3 tools/untie_u2_pin1.py 3456-ADR1001.kicad_sch          (system python: schematic)
  KiCad-python3 tools/untie_u2_pin1.py 3456-ADR1001.kicad_pcb    (board: stub removed, pad 1 back to its own net)"""
import sys

fn = sys.argv[1]

if fn.endswith('.kicad_sch'):
    s = open(fn).read()

    def sub(old, new):
        global s
        assert s.count(old) == 1, ('not unique / not found', old[:90])
        s = s.replace(old, new)

    def drop(head):
        global s
        assert s.count(head) == 1, ('not unique / not found', head[:90])
        i = s.index(head)
        j = s.index('\n\t)\n', i) + 4
        s = s[:i] + s[j:]

    # embedded ADA4522-1 symbol: pin 1 back to the library's hidden no_connect pin
    sub('''(pin passive line
					(at 2.54 7.62 270)
					(length 6.35)
					(name "~"''', '''(pin no_connect line
					(at -2.54 2.54 270)
					(length 2.54)
					(hide yes)
					(name "NC"''')
    drop('\t(wire\n\t\t(pts\n\t\t\t(xy 279.4 157.48) (xy 284.48 157.48)')
    drop('\t(label "ZGND"\n\t\t(at 284.48 157.48 0)')
    sub('Guard: J2-2 (no pin on A20) and U2-1 (not internally connected) on ZGND, the TAP potential.',
        'Guard: J2-2 (no pin on A20) on ZGND, the TAP potential. U2-1 stays free (SD on ADA4523-1, trim on OP07 types).')
    open(fn, 'w').write(s)
    print('schematic: U2 pin 1 is a hidden NC pin again, its ZGND wire and label removed, note updated')

else:
    import pcbnew
    mm, V = pcbnew.ToMM, pcbnew.VECTOR2I_MM
    b = pcbnew.LoadBoard(fn)

    def near(p, xy, tol=0.002):
        return abs(mm(p.x) - xy[0]) < tol and abs(mm(p.y) - xy[1]) < tol

    stub = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == '/ZGND'
            and t.GetLayer() == pcbnew.F_Cu and near(t.GetStart(), (116.66, 121.945)) and near(t.GetEnd(), (118.211, 121.945))]
    assert len(stub) == 1, len(stub)
    b.Remove(stub[0])
    pad = [p for p in b.FindFootprintByReference('U2').Pads() if p.GetNumber() == '1'][0]
    name = 'unconnected-(U2-NC-Pad1)'
    net = b.FindNet(name)
    if net is None:
        net = pcbnew.NETINFO_ITEM(b, name)
        b.Add(net)
    pad.SetNet(net)
    pad.SetPinType('no_connect')
    pad.SetPinFunction('NC')
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(fn)
    print('board: stub to U2 pin 1 removed, pad 1 on', pad.GetNetname())
