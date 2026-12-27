#!/usr/bin/env python3
"""One-shot (2026-12-27): schematic changes of rev 0.7.
 - U3 78L05 (TO-92) with C15, C16 feeds VIN through R13 (1.1k -> 47): VIN ~11.6 V above ZGND, less heat in U1 and more
   start-up current. D4 keeps the U3 output from going below ground when -15 V comes first.
Usage: python3 tools/rev07_sch.py 3456-ADR1001.kicad_sch"""
import re
import sys
import uuid

fn = sys.argv[1]
s = open(fn).read()
LIB = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/'
assert '(rev "0.6")' in s, 'not a rev 0.6 schematic'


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


def regsym():
    """L78L05_TO92 with the graphics of its parent, as one symbol."""
    t = open(LIB + 'Regulator_Linear.kicad_sym').read()

    def get(n):
        i = t.index('\t(symbol "%s"\n' % n)
        return t[i:t.index('\n\t)\n', i) + 4]
    ch, par = get('L78L05_TO92'), get('MC78L05_TO92')
    if '(extends' in par:
        par = get(re.search(r'\(extends "([^"]+)"', par)[1])
    pname = re.search(r'\(symbol "([^"]+)"', par)[1]
    for k in ('Reference', 'Value', 'Footprint', 'Datasheet', 'Description'):
        v = re.search(r'\(property "%s" ("(?:[^"\\]|\\.)*")' % k, ch)[1]
        par = re.sub(r'(\(property "%s" )"(?:[^"\\]|\\.)*"' % k, lambda m: m[1] + v, par)
    par = par.replace('(symbol "%s"\n' % pname, '(symbol "Regulator_Linear:L78L05_TO92"\n', 1)
    par = par.replace('"%s_' % pname, '"L78L05_TO92_')
    return ''.join('\t' + ln + '\n' for ln in par.rstrip('\n').split('\n'))


s = sub('\t\t(symbol "power:+15V"\n', regsym() + '\t\t(symbol "power:+15V"\n')

# ---- R13 now sits between the regulator and VIN
b = block('#PWR001')
assert '(at 162.56 73.66 0)' in b
s = s.replace(b, '')
new = label('V5', 162.56, 73.66, 90)
props('R13', Value='47', Spec='Between U3 (5 V) and VIN: keeps U3 off the 12 uF of ceramics. Low on purpose: it must pass the 8-9 mA '
      'start-up peak of U1. ~47 mV per mA of U1 supply current. 1% 0805')

props('C13', Spec='VIN bulk behind R13 47 ohm (~0.5 ms), 4.7 V across it, returned to REFGND (not ZGND) so its charging current bypasses the U1 ground')
props('C4', Spec='VIN local bypass to REF_GND at U1 pin 19 (datasheet: >=1 uF): X7R 50 V 0805, ~11.6 V across it')
props('R8', Spec='RPD, 0.25 W, 1%, bottom, lower board: ~8.8 mA = U1 supply (~6.8 mA) + R5/R6 (0.33 mA) + buffer sink (~1.7 mA, at least '
      '0.5 mA at -14.25 V). Below about -13.8 V it can no longer hold ZGND. Also passes the U1 start-up peak: 806 if it stalls')
# ---- U3 with its capacitors
X, Y = 68.58, 109.22
u3 = clone('R12', 'U3', X, Y, lib_id='Regulator_Linear:L78L05_TO92', Value='L78L05', Footprint='Package_TO_SOT_THT:TO-92_Inline_Wide',
           Datasheet='https://www.st.com/resource/en/datasheet/l78l.pdf', Description='5 V 100 mA regulator, TO-92: 1 = OUT, 2 = GND, 3 = IN',
           Spec='VIN pre-regulator, ~130 mW, lower end of the board, body in free air. Ground to PGND, never REFGND')
u3 = u3.replace('\t\t(pin "2"\n', '\t\t(pin "3"\n\t\t\t(uuid "%s")\n\t\t)\n\t\t(pin "2"\n' % U())
for k, dy in (('Reference', -5.08), ('Value', -7.62)):
    u3, n = re.subn(r'(\(property "%s" "[^"]*"\n\t\t\t)\(at [^)]*\)' % k, lambda m: m[1] + '(at %g %g 0)' % (X - 5.08, Y + dy), u3)
    assert n == 1
new += u3
new += clone('C5', 'C15', X - 17.78, Y + 3.81, Value='1u', Spec='U3 input, at the pins. X7R 50 V 1206')
new += clone('C4', 'C16', X + 17.78, Y + 3.81, Value='100n', Spec='U3 output, at the pins. X7R 50 V')
new += clone('#PWR030', '#PWR032', X - 17.78, Y - 5.08)
new += wire(X - 17.78, Y - 5.08, X - 17.78, Y) + junction(X - 17.78, Y) + wire(X - 17.78, Y, X - 7.62, Y)
new += wire(X + 7.62, Y, X + 17.78, Y) + junction(X + 17.78, Y) + wire(X + 17.78, Y, X + 27.94, Y) + junction(X + 27.94, Y) + wire(X + 27.94, Y, X + 33.02, Y) + label('V5', X + 33.02, Y, 0)
for x in (X - 17.78, X + 17.78):
    new += wire(x, Y + 7.62, x, Y + 10.16)
new += wire(X, Y + 7.62, X, Y + 10.16) + wire(X - 17.78, Y + 10.16, X, Y + 10.16) + wire(X, Y + 10.16, X + 17.78, Y + 10.16)
new += junction(X, Y + 10.16) + wire(X, Y + 10.16, X, Y + 12.7) + clone('#PWR014', '#PWR033', X, Y + 12.7)
new += text('VIN SUPPLY (5 V)', X + 5.08, Y - 7.62)
# ---- D4: U3 output clamp
d4 = clone('D2', 'D4', X + 27.94, Y + 3.81, Footprint='Diode_SMD:D_SOD-323_HandSoldering', Spec='Keeps the U3 output above -0.3 V when -15 V is up and +15 V is not')
for k, dx in (('Reference', 3.81), ('Value', 3.81)):
    d4, n = re.subn(r'(\(property "%s" "[^"]*"\n\t\t\t)\(at [^)]*\)' % k, lambda m: m[1] + '(at %g %g 90)' % (X + 27.94 + dx + 1.27, Y + (2.54 if k == 'Reference' else 5.08)), d4)
    assert n == 1
new += d4 + wire(X + 27.94, Y + 7.62, X + 27.94, Y + 10.16) + wire(X + 17.78, Y + 10.16, X + 27.94, Y + 10.16) + junction(X + 17.78, Y + 10.16)
s = sub('VIN = +15 V via R13 1.1k (off the island), C4 2.2u to ZGND + C13 10u to REFGND: ~14.4 V above ZGND (U1 ~110 mW)',
        'VIN = 5 V from U3 (78L05) via R13 47, C4 2.2u to ZGND + C13 10u to REFGND: ~11.6 V above ZGND (U1 ~92 mW)')
s = sub('(range -0.2 to 3 mA, limit +-8 mA)', '(0.5 to 3 mA over tolerances; it must never reach 0)')
s = sub('(rev "0.6")', '(rev "0.7")')
s = sub('(date "2026-12-26")', '(date "2026-12-27")')
s = sub('\t(sheet_instances\n', new + '\t(sheet_instances\n')
open(fn, 'w').write(s)
print('rev 0.7 schematic written')
