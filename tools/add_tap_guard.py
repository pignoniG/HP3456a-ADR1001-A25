#!/usr/bin/env python3
"""One-shot (2026-12-10): ZGND guard for the TAP node (P25A-1 -> U2 -IN, ~25 kOhm from the A20 fine-line divider:
0.1 ppm of -12Va = 27 pA of leakage).  ZGND is the TAP potential when the loop is locked, so a guard at ZGND carries
no current from the TAP.  Schematic part (system python):
 - J2 pin 2 (P25A-2, no pin on A20): no-connect flag -> short wire + ZGND label;
 - U2 pin 1 (ADA4522 NIC): in the embedded ADA4522-1 symbol, pin 1 goes from a hidden no_connect pin inside the body
   to a visible passive pin on top of the body (x +2.54, right of V+), wired to a ZGND label;
 - notes next to P25A and under the error amplifier.
The board pads get their nets from tools/add_tap_guard_pcb.py (KiCad python).
Usage: python3 tools/add_tap_guard.py 3456-ADR1001.kicad_sch"""
import sys
import uuid

fn = sys.argv[1]
s = open(fn).read()


def U():
    return str(uuid.uuid4())


def sub(old, new):
    global s
    assert s.count(old) == 1, ('not unique / not found', old[:80])
    s = s.replace(old, new)


def wire(x0, y0, x1, y1):
    return ('\t(wire\n\t\t(pts\n\t\t\t(xy %g %g) (xy %g %g)\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n'
            '\t\t)\n\t\t(uuid "%s")\n\t)\n' % (x0, y0, x1, y1, U()))


def label(name, x, y, a):
    just = 'right bottom' if a == 180 else 'left bottom'
    return ('\t(label "%s"\n\t\t(at %g %g %d)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n'
            '\t\t\t(justify %s)\n\t\t)\n\t\t(uuid "%s")\n\t)\n' % (name, x, y, a, just, U()))


def text(t, x, y):
    return ('\t(text "%s"\n\t\t(exclude_from_sim no)\n\t\t(at %g %g 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n'
            '\t\t\t)\n\t\t\t(justify left top)\n\t\t)\n\t\t(uuid "%s")\n\t)\n' % (t, x, y, U()))


# 1. embedded ADA4522-1 symbol: pin 1 visible, passive, on top of the body (the triangle top edge is at y 1.27 for x 2.54)
sub('''(pin no_connect line
					(at -2.54 2.54 270)
					(length 2.54)
					(hide yes)
					(name "NC"''', '''(pin passive line
					(at 2.54 7.62 270)
					(length 6.35)
					(name "~"''')

# 2. J2 pin 2 (317.5, 198.12): drop the no-connect flag
i = s.index('\t(no_connect\n\t\t(at 317.5 198.12)')
j = s.index('\n\t)\n', i) + 4
s = s[:i] + s[j:]

# 3. new wires, labels and notes (U2 at 276.86, 165.1 -> pin 1 end at 279.4, 157.48)
new = (wire(279.4, 157.48, 284.48, 157.48) + label('ZGND', 284.48, 157.48, 0) +
       wire(317.5, 198.12, 312.42, 198.12) + label('ZGND', 312.42, 198.12, 180) +
       text('TAP sees ~25 k (A20 fine-line divider): 0.1 ppm of -12Va = 27 pA of leakage.\\n'
            'Guard: J2-2 (no pin on A20) and U2-1 (not internally connected) on ZGND, the TAP potential.\\n'
            'Board: ZGND ring from R10 pin 1, solder mask open, around J2-1, the TAP trace, U2-2 and C10.',
            248.92, 205.74))
sub('\t(text "P25A-1: fine-line tap on A20"', new + '\t(text "P25A-1: fine-line tap on A20\\nP25A-2: no pin on A20, ZGND guard"')
open(fn, 'w').write(s)
print('schematic: U2-1 and J2-2 on ZGND, notes added')
