#!/usr/bin/env python3
"""One-shot (2026-12-26): schematic changes of rev 0.6 (design review of 2026-12-26).
 - D3 8.2 V zener REFGND-ZGND: limits ZGND (and so -12Va on A20) when +15 V is late or missing.
 - R8 806 -> 909, R13 1.0k -> 1.1k (both also move away from the island bridge on the board).
 - R14 10R in the +15 V heater feed (net HTR_P: U1 pin 18, C5, C14): heater current without opening the cover.
 - Test pads TP1-TP5.  U2 and D2 values and the notes now name the fitted parts.  R4 (DNP) 63k -> 160k.
Usage: python3 tools/rev06_sch.py 3456-ADR1001.kicad_sch"""
import re
import sys
import uuid

fn = sys.argv[1]
s = open(fn).read()
LIB = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/'
assert '(rev "0.5")' in s, 'not a rev 0.5 schematic'


def U():
    return str(uuid.uuid4())


def sub(old, new, text=None):
    src = s if text is None else text
    assert src.count(old) == 1, ('not unique / not found', src.count(old), old[:80])
    return src.replace(old, new)


def block(ref):
    for m in re.finditer(r'\t\(symbol\n\t\t\(lib_id .*?\n\t\)\n', s, re.S):
        if '(property "Reference" "%s"' % ref in m.group(0):
            return m.group(0)
    raise SystemExit('no symbol ' + ref)


def props(ref, **kw):
    global s
    old = new = block(ref)
    for k, v in kw.items():
        new, n = re.subn(r'\(property "%s" "(?:[^"\\]|\\.)*"' % k, lambda m: '(property "%s" "%s"' % (k, v), new)
        assert n == 1, (ref, k)
    s = s.replace(old, new)


def move(b, dx, dy):
    return re.sub(r'\(at ([-\d.]+) ([-\d.]+)( [-\d.]+)?\)',
                  lambda m: '(at %g %g%s)' % (float(m[1]) + dx, float(m[2]) + dy, m[3] or ''), b)


def clone(ref, new, x, y, **kw):
    """Copy of symbol ref as new, with its origin at x, y."""
    b = block(ref)
    m = re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+)', b)
    b = move(b, x - float(m[1]), y - float(m[2]))
    b = b.replace('"%s"' % ref, '"%s"' % new)
    b = re.sub(r'\(uuid "[^"]*"\)', lambda m: '(uuid "%s")' % U(), b)
    for k, v in kw.items():
        if k == 'lib_id':
            b = re.sub(r'\(lib_id "[^"]*"\)', '(lib_id "%s")' % v, b)
        else:
            b, n = re.subn(r'\(property "%s" "(?:[^"\\]|\\.)*"' % k, lambda m: '(property "%s" "%s"' % (k, v), b)
            assert n == 1, (new, k)
    return b


def wire(x0, y0, x1, y1):
    return ('\t(wire\n\t\t(pts\n\t\t\t(xy %g %g) (xy %g %g)\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n'
            '\t\t)\n\t\t(uuid "%s")\n\t)\n' % (x0, y0, x1, y1, U()))


def label(name, x, y, a):
    just = 'right bottom' if a in (180, 270) else 'left bottom'
    return ('\t(label "%s"\n\t\t(at %g %g %d)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n'
            '\t\t\t(justify %s)\n\t\t)\n\t\t(uuid "%s")\n\t)\n' % (name, x, y, a, just, U()))


def junction(x, y):
    return '\t(junction\n\t\t(at %g %g)\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid "%s")\n\t)\n' % (x, y, U())


def text(t, x, y):
    return ('\t(text "%s"\n\t\t(exclude_from_sim no)\n\t\t(at %g %g 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n'
            '\t\t\t)\n\t\t\t(justify left top)\n\t\t)\n\t\t(uuid "%s")\n\t)\n' % (t, x, y, U()))


def libsym(lib, name):
    t = open(LIB + lib + '.kicad_sym').read()
    i = t.index('\t(symbol "%s"\n' % name)
    j = t.index('\n\t)\n', i) + 4
    b = t[i:j].replace('(symbol "%s"\n' % name, '(symbol "%s:%s"\n' % (lib, name), 1)
    return ''.join('\t' + ln + '\n' for ln in b.rstrip('\n').split('\n'))


def testpoint(ref, value, x, y, spec):
    hide = '\n\t\t\t\t(hide yes)'

    def p(k, v, px, py, h=''):
        return ('\t\t(property "%s" "%s"\n\t\t\t(at %g %g 0)\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n'
                '\t\t\t\t)%s%s\n\t\t\t)\n\t\t)\n' % (k, v, px, py, h, '' if h else '\n\t\t\t\t(justify left)'))
    root = re.search(r'\(path "(/[0-9a-f-]+)"', s)[1]
    return ('\t(symbol\n\t\t(lib_id "Connector:TestPoint")\n\t\t(at %g %g 0)\n\t\t(unit 1)\n\t\t(exclude_from_sim no)\n'
            '\t\t(in_bom no)\n\t\t(on_board yes)\n\t\t(dnp no)\n\t\t(uuid "%s")\n' % (x, y, U())
            + p('Reference', ref, x + 1.78, y - 4.57) + p('Value', value, x + 1.78, y - 2.54)
            + p('Footprint', 'TestPoint:TestPoint_Pad_D1.5mm', x, y, hide) + p('Datasheet', '~', x, y, hide)
            + p('Description', 'test point', x, y, hide) + p('Spec', spec, x, y, hide)
            + '\t\t(pin "1"\n\t\t\t(uuid "%s")\n\t\t)\n\t\t(instances\n\t\t\t(project "3456-ADR1001"\n\t\t\t\t(path "%s"\n'
              '\t\t\t\t\t(reference "%s")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n' % (U(), root, ref))


# ---- library symbols
s = sub('\t\t(symbol "Device:R"\n', libsym('Connector', 'TestPoint') + libsym('Device', 'D_Zener') + '\t\t(symbol "Device:R"\n')

# ---- values
props('R8', Value='909', Spec='RPD, 0.25 W, 1%, bottom, lower board: ~8.8 mA = VIN current (~7 mA) + ~1-1.7 mA buffer sink + R5/R6. '
      'With R12 the REFGND pin current is close to zero, as on the original A25')
props('R13', Value='1.1k', Spec='VIN dropper, bottom, lower board, away from the island: VIN ~14.4 V above ZGND (>= 9 V needed, '
      '8-9 mA start-up peak). Thick film 1% 0805')
props('R4', Value='160k', Spec='TSET to REF_GND: about 160k = 80 C (estimate), 63k = 90 C (datasheet); DNP = 70 C')
props('R5', Spec='Ra, ratio pair with R6, foil/metal film <=2 ppm/K tracking; top end sensed at J3-3 (P25B-2), '
      'so the REFGND track drop is inside the buffer loop. C1 stays at BUF_F')
props('U2', Value='ADA4523-1', Datasheet='https://www.analog.com/media/en/technical-documentation/data-sheets/ada4523-1.pdf',
      Description='36 V low-noise zero-drift op amp (ADA4522-1 also fits). Pins 1 (SD) and 8 (SDCOM) open = on')
props('D2', Value='BAT54WS')

# ---- heater feed: +15V symbols at U1 pin 18, C5 and C14 become the local net HTR_P
new = ''
for ref, x, y in (('#PWR002', 167.64, 81.28), ('#PWR016', 40.64, 140.97), ('#PWR024', 91.44, 140.97)):
    b = block(ref)
    assert '(at %g %g 0)' % (x, y) in b, ref
    s = s.replace(b, '')
    new += label('HTR_P', x, y, 90)
new += clone('R12', 'R14', 127, 73.66, Value='10', Spec='Heater current sense, off the island: TP1-TP2 = 10 mV per mA. 1% 0805')
new += clone('#PWR001', '#PWR030', 127, 66.04) + wire(127, 66.04, 127, 68.58) + wire(127, 68.58, 127, 69.85) + wire(127, 68.58, 134.62, 68.58) + junction(127, 68.58)
new += testpoint('TP1', 'HTR+', 134.62, 68.58, '+15 V side of R14')
new += wire(127, 77.47, 127, 80.01) + wire(127, 80.01, 127, 83.82) + label('HTR_P', 127, 83.82, 270) + wire(127, 80.01, 134.62, 80.01)
new += wire(134.62, 80.01, 147.32, 80.01) + junction(127, 80.01) + junction(134.62, 80.01)
new += testpoint('TP2', 'HTR-', 134.62, 80.01, 'heater side of R14') + clone('#FLG01', '#FLG06', 147.32, 80.01)

# ---- D3
d3 = clone('D2', 'D3', 297.18, 121.92, lib_id='Device:D_Zener', Value='BZX384-B8V2', Footprint='Diode_SMD:D_SOD-323',
             Description='Zener diode', Spec='8.2 V 2% clamp: |ZGND| <= ~8.3 V (-12Va ~-14.5 V) if +15 V is late or missing; '
             'off in normal use (7.04 V max). Off the island')
for k, dy in (('Reference', -1.27), ('Value', 1.27)):          # both texts to the left of the diode
    d3, n = re.subn(r'(\(property "%s" "[^"]*"\n\t\t\t)\(at [^)]*\)' % k, r'\g<1>(at 281.94 %g 90)' % (121.92 + dy), d3)
    assert n == 1
new += d3
i = s.index('(xy 254 106.68) (xy 307.34 106.68)')           # split the REFGND wire at the new junction
s = s[:i] + '(xy 254 106.68) (xy 297.18 106.68)' + s[i + len('(xy 254 106.68) (xy 307.34 106.68)'):]
new += wire(297.18, 106.68, 307.34, 106.68)
new += wire(297.18, 106.68, 297.18, 118.11) + junction(297.18, 106.68)
new += wire(297.18, 125.73, 297.18, 130.81) + label('ZGND', 297.18, 130.81, 270)

# ---- test pads
for ref, val, x, net, spec in (('TP3', 'ZGND', 205.74, 'ZGND', 'from the U2 sense track, no R8 current'),
                               ('TP5', 'U2 OUT', 236.22, 'Q501B', 'drive to Q501 (R11 side)')):
    new += testpoint(ref, val, x, 187.96, spec) + wire(x, 187.96, x, 190.5) + label(net, x, 190.5, 270)
new += testpoint('TP4', 'REFGND', 220.98, 187.96, 'reference ground plane') + wire(220.98, 187.96, 220.98, 190.5)
new += clone('#PWR005', '#PWR031', 220.98, 190.5)
new += text('Test pads\\n(no TAP pad on purpose: 25 k node, use the J2-1 tail)', 200.66, 175.26)
new += text('Heater current = V(TP1-TP2) / 10 ohm\\n(both at +15 V)', 104.14, 90.17)

# ---- notes, title block
s = sub('R8 pulls U1 ground', 'R8 (909) pulls U1 ground')
s = sub('while it SINKS current (keep sink 1..8 mA)', 'while it SINKS ~1-1.7 mA (range -0.2 to 3 mA, limit +-8 mA)')
s = sub('VIN = +15 V via R13 1.0k (off the island), C4 2.2u to ZGND + C13 10u to REFGND: ~15 V above ZGND (U1 ~124 mW); heater '
        '+15/-15 V.  D2 clamps ZGND <= REFGND + 0.3 V.',
        'VIN = +15 V via R13 1.1k (off the island), C4 2.2u to ZGND + C13 10u to REFGND: ~14.4 V above ZGND (U1 ~110 mW); heater '
        '+15 (via R14)/-15 V.\\nD2 clamps ZGND <= REFGND + 0.3 V; D3 clamps ZGND >= REFGND - 8.3 V.')
s = sub('Kelvin at U1: R5 top at BUF_F pad, R6 bottom', 'Kelvin: R5 top on its own track to J3-3, C1/C2 at BUF_F, R6 bottom')
i = s.index('LTspice (ADI models, rev 0.3)')
j = s.index('"', i)
s = s[:i] + ('LTspice: see sim/README.txt.  C10 39p, R11 0R (no RC after U2). R10 1k: chopper input-current noise.\\n'
             'Bench check before fitting: power up in every supply order and with +15 V missing, watch ZGND.') + s[j:]
s = sub('(rev "0.5")', '(rev "0.6")')
s = re.sub(r'\(date "2026-12-07"\)', '(date "2026-12-26")', s)
s = sub('Generated by tools/gen_sch.py")', 'Generated by tools/gen_sch.py, then edited")')
s = sub('\t(sheet_instances\n', new + '\t(sheet_instances\n')
open(fn, 'w').write(s)
print('rev 0.6 schematic written')
