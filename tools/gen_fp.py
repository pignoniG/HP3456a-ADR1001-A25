#!/usr/bin/env python3
"""Project footprints: Molex KK 254 PCB receptacles (22-17-2022/3032/2052) used BOTTOM ENTRY, and ADR1001 LCC-20.

KK receptacle geometry follows the SamacSys 22-17-2052 footprint: solder tails (plated, 1.07 mm drill) on the
pin row, and 1.78 mm entry holes 3.81 mm away through which the A20 header pins come up from the bottom into
the receptacle mounted on the top layer. SamacSys leaves the entry holes non-plated; here they are plated and carry
the same pin number as the tail, so a wire can also be soldered at the front, as on the HP A25.
The 3.81 mm offset matches the EleDes 3458A A9 board (same 22-17-2052, built and fitted in a 3458A):
https://github.com/EleDes/3458A_A9_REF_PCB_KICAD
"""
import os
import shutil
import uuid

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(PROJ, '3456-ADR1001.pretty')
M3D = os.path.join(PROJ, '3dmodels')
DL = os.path.expanduser('~/Downloads')   # vendor downloads (SamacSys); the STEP files are not in the repository
STEPS = {
    '22-17-2022': f'{DL}/22-17-2022/3D/22-17-2022.stp',
    '22-17-3032': f'{DL}/22-17-3032/3D/22-17-3032.stp',
    '22-17-2052': f'{DL}/LIB_22-17-2052/22-17-2052/3D/22-17-2052.stp',
    'ADR1001AEZ': f'{DL}/ADR1001AEZ/3D/ADR1001AEZ.stp',
}
ENTRY_OFFSET = 3.81   # entry hole row relative to tail row (SamacSys, EleDes 3458A A9 board)


def U():
    return str(uuid.uuid4())


def line(x1, y1, x2, y2, layer, w):
    return (f'\t(fp_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width {w}) (type solid)) (layer "{layer}") (uuid "{U()}"))')


def rect(x1, y1, x2, y2, layer, w):
    return '\n'.join([line(x1, y1, x2, y1, layer, w), line(x2, y1, x2, y2, layer, w),
                      line(x2, y2, x1, y2, layer, w), line(x1, y2, x1, y1, layer, w)])


def kk(pn, n):
    p = 2.54
    xe = -(n - 1) * p
    out = [f'(footprint "Molex_KK254_{pn}_1x{n:02d}_BottomEntry"',
           '\t(version 20241229) (generator "gen_fp") (generator_version "9.0")', '\t(layer "F.Cu")',
           f'\t(descr "Molex KK 254 PCB receptacle {pn}, {n} circuits, mounted on top, mating pins enter from the '
           f'bottom through the plated entry holes (same pin number as the tail, so a wire or trace can also '
           f'be connected at the front, as on the HP A25) (row y=-{ENTRY_OFFSET}). Geometry after SamacSys 22-17-2052.")',
           '\t(tags "Molex KK 254 receptacle bottom entry")', '\t(attr through_hole)',
           f'\t(property "Reference" "REF**" (at {xe / 2:.3f} 4.6 0) (layer "F.SilkS") (uuid "{U()}") '
           '(effects (font (size 1 1) (thickness 0.15))))',
           f'\t(property "Value" "{pn}" (at {xe / 2:.3f} -6.8 0) (layer "F.Fab") (uuid "{U()}") '
           '(effects (font (size 1 1) (thickness 0.15))))',
           rect(xe - 1.22, -4.91, 1.22, 2.79, 'F.Fab', 0.1),
           rect(xe - 2.22, -5.91, 2.22, 3.79, 'F.CrtYd', 0.05),
           line(1.22, 2.79, 1.22, -2.4, 'F.SilkS', 0.2), line(xe - 1.22, 2.79, xe - 1.22, -2.4, 'F.SilkS', 0.2),
           line(0.42, 2.79, 1.22, 2.79, 'F.SilkS', 0.2), line(xe - 0.42, 2.79, xe - 1.22, 2.79, 'F.SilkS', 0.2)]
    for i in range(n):
        x = -i * p
        shape = 'rect' if i == 0 else 'circle'
        out.append(f'\t(pad "{i + 1}" thru_hole {shape} (at {x:.3f} 0) (size 1.605 1.605) (drill 1.07) '
                   f'(layers "*.Cu" "*.Mask") (uuid "{U()}"))')
        out.append(f'\t(pad "{i + 1}" thru_hole circle (at {x:.3f} -{ENTRY_OFFSET}) (size 2.2 2.2) (drill 1.78) '
                   f'(layers "*.Cu" "*.Mask") (uuid "{U()}"))')
    out.append(f'\t(fp_text user "entry from bottom" (at {xe / 2:.3f} -{ENTRY_OFFSET + 1.9:.2f} 0) (layer "F.Fab") '
               f'(uuid "{U()}") (effects (font (size 0.6 0.6) (thickness 0.1))))')
    # SamacSys 22-17-2052: model offset (-0.2, -0.1118, -0.002) inch, rotate (-180, 0, -180); body centred
    out.append(f'\t(model "${{KIPRJMOD}}/3dmodels/{pn}.stp" (offset (xyz {xe / 2:.3f} -2.840 -0.050)) '
               '(scale (xyz 1 1 1)) (rotate (xyz -180 0 -180)))')
    out.append(')')
    return '\n'.join(out) + '\n'


def main():
    os.makedirs(M3D, exist_ok=True)
    for pn, src in STEPS.items():
        shutil.copyfile(src, os.path.join(M3D, f'{pn}.stp'))
    for pn, n in (('22-17-2022', 2), ('22-17-3032', 3), ('22-17-2052', 5)):
        open(os.path.join(LIB, f'Molex_KK254_{pn}_1x{n:02d}_BottomEntry.kicad_mod'), 'w').write(kk(pn, n))
    # ADR1001: add the STEP model to the LCC footprint (model is mm, Y-up, centred)
    p = os.path.join(LIB, 'ADR1001_E-20-1.kicad_mod')
    s = open(p).read()
    if '(model' not in s:
        s = s.rstrip().rstrip(')') + ('\t(model "${KIPRJMOD}/3dmodels/ADR1001AEZ.stp" (offset (xyz 0 0 0)) '
                                      '(scale (xyz 1 1 1)) (rotate (xyz -90 0 0)))\n)\n')
        open(p, 'w').write(s)
    print('footprints written')


if __name__ == '__main__':
    main()
