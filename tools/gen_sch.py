#!/usr/bin/env python3
"""Generate 3456-ADR1001.kicad_sch: ADR1001 replacement for the HP 3456A A25 reference board.

Traditional drawing: components joined by wires, power symbols for the rails, a few labels.
Junctions and wire splits are added automatically; tools/check_sch.py compares the KiCad
netlist with tools/netlist_rev01.txt.  Run:  python3 tools/gen_sch.py
"""
import math
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse, dump, find, find1, Sym  # noqa: E402
import adr1001_sym  # noqa: E402

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = '3456-ADR1001'
KLIB = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols'
ROOT_UUID = '3bdcf4b6-0d94-42b1-b273-5d6439bbf26d'


def U():
    return str(uuid.uuid4())


# ---------------------------------------------------------------- library symbols
_libcache = {}


def lib_file(lib):
    if lib not in _libcache:
        if lib == NAME:
            _libcache[lib] = parse(adr1001_sym.library_text())
        else:
            _libcache[lib] = parse(open(f'{KLIB}/{lib}.kicad_sym').read())
    return _libcache[lib]


def lib_symbol(lib, name):
    """Flattened symbol (extends resolved), named lib:name for embedding."""
    tree = lib_file(lib)
    syms = {s[1]: s for s in find(tree, 'symbol')}
    s = syms[name]
    ext = find1(s, 'extends')
    if ext:
        parent = lib_symbol(lib, ext[1])
        props = {p[1]: p for p in find(s, 'property')}
        out = [Sym('symbol'), name]
        for x in parent[2:]:
            if isinstance(x, list) and x[0] == 'property':
                out.append(props.pop(x[1], x))
            elif isinstance(x, list) and x[0] == 'symbol':
                sub = list(x)
                sub[1] = name + sub[1][len(ext[1]):]
                out.append(sub)
            else:
                out.append(x)
        out[2:2] = []
        for p in props.values():
            out.insert(2, p)
        s = out
    s = list(s)
    s[1] = f'{lib}:{name}' if ':' not in s[1] else s[1]
    return s


def pins_of(libsym):
    """{number: (x, y, angle, name, type)} for unit 1 / common unit."""
    res = {}
    for sub in find(libsym, 'symbol'):
        parts = sub[1].rsplit('_', 2)
        if parts[-2] not in ('0', '1'):
            continue
        for p in find(sub, 'pin'):
            at = find1(p, 'at')
            res[find1(p, 'number')[1]] = (float(at[1]), float(at[2]), float(at[3]),
                                          find1(p, 'name')[1], str(p[1]))
    return res



# ---------------------------------------------------------------- schematic items
items = []
used_libs = {}
WIRES = []      # [(x1, y1, x2, y2)]
PINPTS = []     # connection points of symbol pins
LBLPTS = []     # label anchors (wires are split there too)
_pwr = [0]
FANG = [0]   # field angle used by fx (set by place for rotated symbols)


def tf(X, Y, rot, x, y, mirror=False):
    if mirror in (True, 'y'):
        x = -x
    elif mirror == 'x':
        y = -y
    r = math.radians(rot)
    xr = x * math.cos(r) - y * math.sin(r)
    yr = x * math.sin(r) + y * math.cos(r)
    return round(X + xr, 3), round(Y - yr, 3)


def fx(key, val, at, hide=False, just=None, ang=0):
    ang = FANG[0]
    e = [Sym('effects'), parse('(font (size 1.27 1.27))')]
    if just:
        e.append([Sym('justify')] + [Sym(j) for j in just.split()])
    if hide:
        e.append([Sym('hide'), Sym('yes')])
    return [Sym('property'), key, val, [Sym('at'), at[0], at[1], ang], e]


def label(net, x, y, ang=0):
    just = {0: 'left bottom', 90: 'left bottom', 180: 'right bottom', 270: 'right bottom'}[ang]
    items.append([Sym('label'), net, [Sym('at'), x, y, ang], [Sym('fields_autoplaced'), Sym('yes')],
                  [Sym('effects'), parse('(font (size 1.27 1.27))'), [Sym('justify')] + [Sym(j) for j in just.split()]],
                  [Sym('uuid'), U()]])
    LBLPTS.append((x, y))


def w(*pts):
    """Orthogonal polyline through the given points."""
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        assert x1 == x2 or y1 == y2, (pts,)
        WIRES.append((round(x1, 3), round(y1, 3), round(x2, 3), round(y2, 3)))


def noconn(p):
    items.append([Sym('no_connect'), [Sym('at'), p[0], p[1]], [Sym('uuid'), U()]])


def text(s, x, y, size=1.27, bold=False):
    font = f'(font (size {size} {size}){" (bold yes)" if bold else ""})'
    items.append([Sym('text'), s, [Sym('exclude_from_sim'), Sym('no')], [Sym('at'), x, y, 0],
                  [Sym('effects'), parse(font), parse('(justify left top)')], [Sym('uuid'), U()]])


def place(lib, name, ref, value, X, Y, rot=0, mirror=False, fields=None, dnp=False,
          ref_at=None, val_at=None, footprint=None, just=None, power=False, val_just=None):
    key = f'{lib}:{name}'
    if key not in used_libs:
        used_libs[key] = lib_symbol(lib, name)
    ls = used_libs[key]
    pins = pins_of(ls)
    lprops = {p[1]: p for p in find(ls, 'property')}
    fp = footprint if footprint is not None else lprops.get('Footprint', [0, 0, ''])[2]
    if ref_at is None:
        ref_at = (X + 2.54, Y - 1.27)
    if val_at is None:
        val_at = (X + 2.54, Y + 1.27)
    FANG[0] = 90 if rot in (90, 270) else 0
    if rot == 180:  # KiCad mirrors justification of fields on 180-degree symbols
        sw = {'left': 'right', 'right': 'left'}
        just = sw.get(just, just)
        val_just = sw.get(val_just, val_just)
    props = [fx('Reference', ref, ref_at, just=just, hide=power), fx('Value', value, val_at, just=val_just or just),
             fx('Footprint', fp, (X, Y), hide=True),
             fx('Datasheet', lprops.get('Datasheet', [0, 0, ''])[2], (X, Y), hide=True),
             fx('Description', lprops.get('Description', [0, 0, ''])[2], (X, Y), hide=True)]
    for k, v in (fields or {}).items():
        props.append(fx(k, v, (X, Y), hide=True))
    FANG[0] = 0
    sym = [Sym('symbol'), [Sym('lib_id'), key], [Sym('at'), X, Y, rot]]
    if mirror:
        sym.append([Sym('mirror'), Sym('x' if mirror == 'x' else 'y')])
    sym += [[Sym('unit'), 1], [Sym('exclude_from_sim'), Sym('no')],
            [Sym('in_bom'), Sym('no' if power else 'yes')], [Sym('on_board'), Sym('yes')],
            [Sym('dnp'), Sym('yes' if dnp else 'no')],
            [Sym('uuid'), str(uuid.uuid5(uuid.NAMESPACE_URL, f'3456-ADR1001/{ref}'))]] + props
    for num in pins:
        sym.append([Sym('pin'), num, [Sym('uuid'), U()]])
    sym.append([Sym('instances'), [Sym('project'), NAME,
                                   [Sym('path'), '/' + ROOT_UUID, [Sym('reference'), ref], [Sym('unit'), 1]]]])
    items.append(sym)
    out = {}
    for num, (px, py, pa, pname, ptype) in pins.items():
        out[num] = tf(X, Y, rot, px, py, mirror)
        if ptype != 'no_connect':
            PINPTS.append(out[num])
    return out


R0805 = 'Resistor_SMD:R_0805_2012Metric'
R1206 = 'Resistor_SMD:R_1206_3216Metric'
C0805 = 'Capacitor_SMD:C_0805_2012Metric'
C1206 = 'Capacitor_SMD:C_1206_3216Metric'


def _two(kind, ref, val, X, Y, rot, fp, spec, dnp, left=False):
    """R or C. rot 0: pin 1 top; 180: pin 1 bottom; 90: pin 1 left; 270: pin 1 right."""
    if rot in (0, 180):
        ra, va, j = (X + 2.54, Y - 1.27), (X + 2.54, Y + 1.27), 'left'
        if left:
            ra, va, j = (X - 2.54, Y - 1.27), (X - 2.54, Y + 1.27), 'right'
    else:
        ra, va, j = (X, Y - 2.54), (X, Y + 2.54), None
    return place('Device', kind, ref, val, X, Y, rot, fields={'Spec': spec} if spec else None, dnp=dnp,
                 footprint=fp, ref_at=ra, val_at=va, just=j)


def res(ref, val, X, Y, rot=0, fp=R0805, spec='', dnp=False, left=False):
    return _two('R', ref, val, X, Y, rot, fp, spec, dnp, left)


def cap(ref, val, X, Y, rot=0, fp=C0805, spec='', dnp=False):
    return _two('C', ref, val, X, Y, rot, fp, spec, dnp)


# power symbol: kind in +15V -15V +5V GND GNDREF; net = value. dir = where the body points
PWR_LIB = {'+15V': '+15V', '-15V': '-15V', '-18V': '-15V', '+5V': '+5V', 'PGND': 'GND', 'REFGND': 'GNDREF'}
UPWARD = {'+15V', '-15V', '+5V'}   # lib body above the pin


def pwr(net, p, dir=None):
    name = PWR_LIB[net]
    nat = 'up' if name in UPWARD else 'down'
    dir = dir or nat
    rot = {('up', 'up'): 0, ('up', 'down'): 180, ('up', 'right'): 270, ('up', 'left'): 90,
           ('down', 'down'): 0, ('down', 'up'): 180, ('down', 'right'): 90, ('down', 'left'): 270}[(nat, dir)]
    x, y = p
    if dir == 'up':
        va, j = (x, y - 3.81), None
    elif dir == 'down':
        va, j = (x, y + (4.445 if nat == 'down' else 4.445)), None
    elif dir == 'right':
        va, j = (x + 3.175 if nat == 'up' else x + 3.81, y), 'left'
    else:
        va, j = (x - 3.175 if nat == 'up' else x - 3.81, y), 'right'
    _pwr[0] += 1
    place('power', name, f'#PWR0{_pwr[0]:02d}', net, x, y, rot, footprint='', power=True,
          ref_at=(x, y), val_at=va, val_just=j)


_flg = [0]


def flag(p, dir='left'):
    _flg[0] += 1
    rot = {'up': 0, 'left': 90, 'down': 180, 'right': 270}[dir]
    x, y = p
    va = {'up': (x, y - 3.81), 'left': (x - 3.81, y), 'down': (x, y + 3.81), 'right': (x + 3.81, y)}[dir]
    j = {'up': None, 'down': None, 'left': 'right', 'right': 'left'}[dir]
    place('power', 'PWR_FLAG', f'#FLG0{_flg[0]}', 'PWR_FLAG', x, y, rot, footprint='', power=True,
          ref_at=(x, y), val_at=va, val_just=j)


def tp(ref, net, p, dir='up', left=False):
    """Test point whose body points `dir` from connection p."""
    rot = {'up': 0, 'left': 90, 'down': 180, 'right': 270}[dir]
    x, y = p
    ra = {'up': (x + 2.54, y - 3.81), 'down': (x + 2.54, y + 3.81),
          'left': (x - 3.81, y - 2.54), 'right': (x + 3.81, y - 2.54)}[dir]
    j = 'right' if dir == 'left' else 'left'
    va = (ra[0], ra[1] + 1.27 if dir != 'up' else ra[1] + 1.27)
    if dir == 'up':
        ra, va = (x + 2.54, y - 5.08), (x + 2.54, y - 3.81)
        if left:
            ra, va, j = (x - 2.54, y - 5.08), (x - 2.54, y - 3.81), 'right'
    place('Connector', 'TestPoint', ref, net, x, y, rot, footprint='TestPoint:TestPoint_Pad_D1.5mm',
          ref_at=ra, val_at=va, just=j)


# ================================================================== circuit
# ---------------------------------------------------------------- U1 ADR1001 (upside down)
XU, YU = 175.26, 106.68
u1 = place(NAME, 'ADR1001', 'U1', 'ADR1001AEZ', XU, YU,
           fields={'Spec': 'Do not reflow twice; SHR shift ~80 ppm (5 V). Mount per AN-82 / flex or wire spider'},
           ref_at=(XU, YU - 2.54), val_at=(XU, YU))
YTOP = 76.2       # R7 row above U1
YZ = 137.16       # ZGND bus
YP = 81.28        # power symbols on the top edge

# top edge
r13 = res('R13', '1.0k', u1['19'][0], YP - 3.81, spec='VIN dropper, OFF the island (bottom, next to R8): VIN ~15 V above ZGND = datasheet Table 10 condition; ~45 mW kept out of U1. Thick film 1% 0805', left=True)
pwr('+15V', r13['1']); w(r13['2'], u1['19']); label('VIN', u1['19'][0], YP + 1.27, 180)
w(u1['18'], (u1['18'][0], YP)); pwr('+15V', (u1['18'][0], YP))
r2 = res('R2', '10', u1['17'][0], YP - 7.62, rot=180, spec='RILIM: heater start-up limit ~58 mA', left=True)
w(u1['17'], r2['1']); pwr('-15V', r2['2'])
w(u1['16'], (u1['16'][0], YP)); pwr('-15V', (u1['16'][0], YP))
# REF6P6 -> R7 -> BUF_INP
XB = 203.2
for p in ('4', '5', '6'):
    w(u1[p], (XB, u1[p][1]))
w((XB, u1['6'][1]), (XB, YTOP))
r7 = res('R7', '0', 193.04, YTOP, rot=270, spec='BUF_INP feed; may become 1k with C3 as noise filter')
w((XB, YTOP), r7['1']); w(r7['2'], (u1['11'][0], YTOP), u1['11'])
label('REF6P6', XB, 86.36, 0)
c3 = cap('C3', '1u', u1['11'][0], YTOP - 3.81, rot=180, fp=C1206, spec='optional BUF_INP filter, film', dnp=True)
w(c3['2'], (c3['2'][0], 66.04)); label('ZGND', c3['2'][0], 66.04, 90)
noconn(u1['10'])   # VDOUT not used
# buffer divider: BUF_F = REFGND (meter reference ground), BUF_S = FB
XD = 213.36
r5 = res('R5', '1.00k', XD, u1['12'][1] + 3.81, spec='Ra, ratio pair with R6, foil/metal film <=2 ppm/K tracking; top end Kelvin at the BUF_F pad')
r6 = res('R6', '20.0k', XD, u1['9'][1] + 3.81, spec='Rb, ratio pair with R5; bottom end Kelvin at REF_GND pins 14/15')
c1 = cap('C1', '100n', 223.52, u1['12'][1] + 3.81, fp=C1206, spec='CFB, film or C0G (datasheet Fig. 46: 0.1 uF BUF_S-BUF_F)')
c2 = cap('C2', '1u', 233.68, u1['12'][1] + 3.81, fp=C1206, spec='COUT >=0.2 uF effective at BUF_F (stability). X7R 50 V or film. Value to be confirmed by LTspice')
w(u1['12'], r5['1']); w(r5['1'], c1['1'], c2['1'])
w(u1['9'], r5['2']); w(r5['2'], c1['2'])
w(r6['2'], (XD, YZ)); w(c2['2'], (c2['2'][0], YZ))
# REFGND to the meter: P25B-2
XR = 307.34
YR = u1['12'][1]
w(c2['1'], (XR, YR))
w((243.84, YR), (243.84, YR + 2.54)); pwr('REFGND', (243.84, YR + 2.54))
text('REFGND = meter reference ground (was LM399 pin 1)', 248.92, YR + 1.27)
for p in ('7', '8'):
    noconn(u1[p])
# left edge
yp = u1['20'][1]
noconn(u1['20'])   # PWRGD not used (LED and test points removed in rev 0.4)
noconn(u1['2'])
XT = 137.16
yt = u1['3'][1]
w(u1['3'], (XT, yt))
r3 = res('R3', '79k', XT - 3.81, yt, rot=270, spec='TSET to 6V6: 79k = 60 C (DNP = 70 C)', dnp=True)
r4 = res('R4', '63k', XT, yt + 3.81, spec='TSET to REF_GND: 63k = 90 C (DNP = 70 C)', dnp=True)
w(r3['2'], (r3['2'][0] - 2.54, yt)); label('REF6P6', r3['2'][0] - 2.54, yt, 180)
w(r4['2'], (XT, YZ))
w(u1['1'], (144.78, u1['1'][1]))
r1 = res('R1', '102', 144.78, u1['1'][1] + 3.81,
         spec='RISET, foil 0.2 ppm/K (e.g. Vishay Y1629 / VFCP 0805), next to U1 under the cap; Iz ~4 mA at 70 C')
w(r1['2'], (144.78, YZ))
# bottom: grounds -> ZGND bus
for p in ('14', '15', '13'):
    w(u1[p], (u1[p][0], YZ))
c4 = cap('C4', '2.2u', 119.38, YZ - 3.81, fp=C0805, spec='VIN local bypass to REF_GND at U1 pin 19 (datasheet: >=1 uF): X7R 50 V 0805, ~1.2 uF at 15 V. Charging current limited by R13 1k (LTspice rev 0.5)')
w(c4['1'], (119.38, YZ - 12.7)); label('VIN', 119.38, YZ - 12.7, 90)
w((119.38, YZ - 10.16), (111.76, YZ - 10.16)); flag((111.76, YZ - 10.16), 'up')
w((111.76, YZ - 10.16), (104.14, YZ - 10.16))
c13 = cap('C13', '10u', 104.14, YZ - 6.35, fp=C1206, spec='VIN bulk with R13 1k (~11 ms), returned to REFGND (not ZGND) so its charging current bypasses the servo; X7R 50 V')
w((104.14, YZ - 10.16), c13['1']); pwr('REFGND', c13['2'], 'down')
XZE = 246.38
w(c4['2'], (XZE, YZ))
# power-up clamp: keeps BUF_F (REFGND) from going more than ~0.3 V below REF_GND (ZGND), e.g. when -15 V lags +15 V
XDC = 254.0
d2 = place('Device', 'D_Schottky', 'D2', 'BAT54J', XDC, (YR + YZ) / 2, 270, footprint='Diode_SMD:D_SOD-323F',
           fields={'Spec': 'Schottky clamp ZGND->REFGND (abs max: BUF_F not below REF_GND); low leakage at 7 V reverse'},
           ref_at=(XDC + 3.81, (YR + YZ) / 2 - 1.27), val_at=(XDC + 3.81, (YR + YZ) / 2 + 1.27))
_k, _a = (d2['1'], d2['2']) if d2['1'][1] < d2['2'][1] else (d2['2'], d2['1'])
w(_k, (XDC, YR)); w(_a, (XDC, YZ)); w((XZE, YZ), (XDC, YZ))
label('ZGND', 190.5, YZ, 0)
text('ZGND = zener node (was LM399 pin 2), about -6.96 V', 154.94, YZ + 2.54)
r8 = res('R8', '806', 238.76, YZ + 3.81, fp=R1206,
         spec='RPD, 0.25 W, 1%: sets ~10 mA = VIN current (~7 mA) + ~3 mA buffer sink. Tune after LTspice/bench')
w(r8['2'], (238.76, YZ + 10.16)); pwr('-15V', (238.76, YZ + 10.16), 'down')

# ---------------------------------------------------------------- U2 error amplifier (was U501)
XA, YA = 276.86, 165.1
u2 = place('Amplifier_Operational', 'ADA4522-1', 'U2', 'ADA4522-1', XA, YA,
           ref_at=(XA + 2.54, YA + 6.35), val_at=(XA + 2.54, YA + 7.62), just='left',
           footprint='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm')
r10 = res('R10', '1k', 256.54, u2['3'][1], rot=90, spec='was R502 25.5k (OP07 bias balance). ADA4522 IB/IOS opposite-signed: no balance gain; 1k only limits input-clamp current, removes ~0.4 uVpp current noise')
w((XZE, YZ), (XZE, u2['3'][1]), r10['1']); w(r10['2'], u2['3'])
c9 = cap('C9', '1u', 262.89, u2['3'][1] + 3.81, fp=C1206, spec='optional, film; with R10 = 1k only a 160 Hz filter - normally not needed', dnp=True)
pwr('REFGND', c9['2'])
XN = 266.7
YC = 187.96
w(u2['2'], (XN, u2['2'][1]), (XN, YC))
c10 = cap('C10', '39p', XA, YC, rot=270, spec='= original C501; C0G. Re-check for ADA4522 in LTspice')
XO = 287.02
w((XN, YC), c10['2']); w(c10['1'], (XO, YC), (XO, YA)); w(u2['6'], (XO, YA))
r11 = res('R11', '0', 293.37, YA, rot=90, spec='series option to Q501 base')
w((XO, YA), r11['1'])
w(u2['7'], (u2['7'][0], u2['7'][1] - 2.54)); pwr('PGND', (u2['7'][0], u2['7'][1] - 2.54), 'up')
w(u2['4'], (u2['4'][0], u2['4'][1] + 2.54)); pwr('-18V', (u2['4'][0], u2['4'][1] + 2.54), 'down')
# P25A / P25B
XJ = 322.58
YT = 195.58
j2 = place('Connector_Generic', 'Conn_01x02', 'J2', 'P25A', XJ, YT, footprint='3456-ADR1001:Molex_KK254_22-17-2022_1x02_BottomEntry',
           fields={'MPN': 'Molex 22-17-2022'}, ref_at=(XJ + 2.54, YT), val_at=(XJ + 2.54, YT + 2.54), just='left')
w((XN, YC), (XN, YT), j2['1'])
noconn(j2['2'])
j3 = place('Connector_Generic', 'Conn_01x03', 'J3', 'P25B', XJ, YA, mirror='x', footprint='3456-ADR1001:Molex_KK254_22-17-3032_1x03_BottomEntry',
           fields={'MPN': 'Molex 22-17-3032'}, ref_at=(XJ + 2.54, YA - 1.27), val_at=(XJ + 2.54, YA + 1.27), just='left')
# J3 pin numbers follow the board: pin 1 = P25B-4 (-12Va), pin 3 = P25B-2 (REFGND); drawn mirrored so pin 3 is on top
w(r11['2'], j3['2'])
w((XR, YR), (XR, j3['3'][1]), j3['3'])
noconn(j3['1'])
label('TAP', 294.64, YT, 0)
label('Q501B', 299.72, YA, 0)
text('J3-3 = P25B-2 (REFGND)\nJ3-2 = P25B-3: to Q501 base on A20\nJ3-1 = P25B-4: -12Va, not used', 335.28, YA - 3.81)
text('P25A-1: fine-line tap on A20', 335.28, YT - 1.27)

# ---------------------------------------------------------------- P24, regulator, bypass
j1 = place('Connector_Generic', 'Conn_01x05', 'J1', 'P24', 33.02, 66.04, mirror=True,
           footprint='3456-ADR1001:Molex_KK254_22-17-2052_1x05_BottomEntry', fields={'MPN': 'Molex 22-17-2052'},
           ref_at=(33.02, 57.15), val_at=(33.02, 74.93), just=None)
w(j1['1'], (43.18, j1['1'][1]), (43.18, 55.88)); pwr('-15V', (43.18, 55.88))
for p, net, x, y, d in (('5', '+15V', 43.18, 78.74, 'down'), ('4', '-18V', 48.26, 86.36, 'down'),
                        ('3', 'PGND', 53.34, 93.98, 'down')):
    w(j1[p], (x, j1[p][1]), (x, y)); pwr(net, (x, y), d)
r12 = res('R12', '8.66k', 63.5, 69.85, spec='= original R500, load of the +12 V buffer U505 on A20')
w(j1['2'], (63.5, j1['2'][1]), r12['1']); w(r12['2'], (63.5, 76.2)); pwr('REFGND', (63.5, 76.2))
text('U505 +12 V', 48.26, 60.96)

YBP = 147.32
for ref, val, x, top, fp, spec in (
        ('C5', '1u', 40.64, '+15V', C1206, 'HTR_IN bulk bypass to PGND, off the island (local bypass: C14)'),
        ('C6', '1u', 53.34, '-15V', C1206, 'HTR_GND bulk bypass to PGND, off the island (local bypass: C14)'),
        ('C11', '1u', 66.04, '-18V', C1206, '= original C500'),
        ('C12', '100n', 78.74, '-18V', C0805, '')):
    c = cap(ref, val, x, YBP, fp=fp, spec=spec)
    w(c['1'], (x, YBP - 6.35)); pwr(top, (x, YBP - 6.35))
    w(c['2'], (x, YBP + 6.35)); pwr('PGND', (x, YBP + 6.35))
text('U1 heater and U2 supply bypass', 38.1, 133.35)
c14 = cap('C14', '4.7u', 91.44, YBP, fp=C1206, spec='HTR_IN to HTR_GND local bypass on the island at U1 pins 18/16 (datasheet: >=1 uF): X7R 50 V 1206, ~1.5 uF at 30 V')
w(c14['1'], (91.44, YBP - 6.35)); pwr('+15V', (91.44, YBP - 6.35))
w(c14['2'], (91.44, YBP + 6.35)); pwr('-15V', (91.44, YBP + 6.35))
YF = 172.72
for i, net in enumerate(('+15V', '-15V', '-18V', 'PGND')):
    x = 40.64 + i * 17.78
    pwr(net, (x, YF))
    w((x, YF), (x + 7.62, YF)); flag((x + 7.62, YF), 'up')

place('Mechanical', 'MountingHole', 'H1', 'MountingHole', 106.68, 167.64, footprint='MountingHole:MountingHole_3.2mm_M3_Pad',
      ref_at=(111.76, 166.37), val_at=(111.76, 168.91), just='left')
place('Mechanical', 'MountingHole', 'H2', 'MountingHole', 106.68, 177.8, footprint='MountingHole:MountingHole_3.2mm_M3_Pad',
      ref_at=(111.76, 176.53), val_at=(111.76, 179.07), just='left')
for i, ref in enumerate(('H3', 'H4')):
    y = 187.96 + i * 7.62
    place('Mechanical', 'MountingHole', ref, 'M2 cover screw', 106.68, y, footprint='MountingHole:MountingHole_2.2mm_M2',
          ref_at=(111.76, y - 1.27), val_at=(111.76, y + 1.27), just='left')
text('H3, H4: M2 countersunk screws (opposite corners)\nclamping the ADR1001 top cover and bottom plate', 139.7, 187.96)

# ---------------------------------------------------------------- text
text('HP 3456A  A25 replacement - ADR1001 reference board  (replaces 03456-66525 completely)', 25.4, 20.32, 2.0, bold=True)
text('P24 (A20) / SUPPLIES', 25.4, 45.72, 1.524, bold=True)
text('REFERENCE  U1 ADR1001, ground floating at ZGND', 124.46, 50.8, 1.524, bold=True)
text('ERROR AMPLIFIER (was U501) / P25 (A20)', 248.92, 144.78, 1.524, bold=True)
text(
    'Principle: U1 is mounted "upside down". BUF_F (pin 12) is the meter reference ground REFGND (P25B-2).\n'
    'R8 pulls U1 ground (REF_GND/BUF_GND = ZGND) toward -15 V; the internal buffer servos ZGND to\n'
    '-(1 + R5/R6) x 6.6 V = about -6.96 V while it SINKS current (keep sink 1..8 mA).  ZGND replaces the LM399\n'
    'zener node: U2 compares it with the fine-line tap (P25A-1) and drives Q501 on A20 -> -12Va.\n'
    'Required |ZGND| window: 6.768 - 7.157 V (A20 coarse jumpers J26-J28; manual 6.8-7.1 V).\n'
    'ADR1001 6.6 V = 6.491-6.702 V  x 1.050  -> 6.82-7.04 V.  Ratio drift of R5/R6 reaches the output x0.048.\n'
    'VIN = +15 V via R13 1.0k (off the island), C4 2.2u to ZGND + C13 10u to REFGND: ~15 V above ZGND (U1 ~124 mW); heater +15/-15 V.  D2 clamps ZGND <= REFGND + 0.3 V.\n'
    'HTR_GND = -15 V is the lowest potential on U1 (substrate).  R501 removed: -12Va (P25B-4) unused.\n'
    'Layout: Kelvin at U1: R5 top at BUF_F pad, R6 bottom and R10 at REF_GND pins; R8 / C2 / C4 return at BUF_GND.\n'
    'Heater return never through REFGND/ZGND.  U1, R1, R5/R6, C1, C2 on a slotted island under a printed cover (tools/island.py).\n'
    'LTspice (ADI models, rev 0.3): ZGND -7.0015 V, buffer sinks ~3 mA, steps settle <40 us (C2 0.47-2.2u); U2/Q501 PM >55 deg, C10 39p, R11 0R (no RC after U2). R10 1k: chopper input-current noise.\n'
    'TO DO: measure A25 outline/pins; check A20 supply sequencing (+15 V before -15 V lifts ZGND: D2).',
    25.4, 205.74, 1.524)


# ================================================================== connectivity helpers
def _on(seg, p):
    x1, y1, x2, y2 = seg
    x, y = p
    if x1 == x2 == x:
        return min(y1, y2) < y < max(y1, y2)
    if y1 == y2 == y:
        return min(x1, x2) < x < max(x1, x2)
    return False


def finish_wires():
    segs = [s for s in WIRES if (s[0], s[1]) != (s[2], s[3])]
    pts = set(PINPTS) | set(LBLPTS) | {(s[0], s[1]) for s in segs} | {(s[2], s[3]) for s in segs}
    changed = True
    while changed:
        changed = False
        for i, s in enumerate(segs):
            for p in pts:
                if _on(s, p):
                    segs[i:i + 1] = [(s[0], s[1], p[0], p[1]), (p[0], p[1], s[2], s[3])]
                    changed = True
                    break
            if changed:
                break
    segs = list(dict.fromkeys(segs))
    deg = {}
    for s in segs:
        for p in ((s[0], s[1]), (s[2], s[3])):
            deg[p] = deg.get(p, 0) + 1
    for p in PINPTS:
        if p in deg:
            deg[p] += 1
    for s in segs:
        items.append([Sym('wire'), [Sym('pts'), [Sym('xy'), s[0], s[1]], [Sym('xy'), s[2], s[3]]],
                      parse('(stroke (width 0) (type default))'), [Sym('uuid'), U()]])
    for p, d in deg.items():
        if d >= 3:
            items.append([Sym('junction'), [Sym('at'), p[0], p[1]], [Sym('diameter'), 0],
                          parse('(color 0 0 0 0)'), [Sym('uuid'), U()]])


finish_wires()

# ================================================================== write
sch = [Sym('kicad_sch'), [Sym('version'), 20250114], [Sym('generator'), 'eeschema'],
       [Sym('generator_version'), '9.0'], [Sym('uuid'), ROOT_UUID], [Sym('paper'), 'A3'],
       [Sym('title_block'), [Sym('title'), 'HP 3456A A25 replacement - ADR1001 reference'],
        [Sym('date'), '2026-12-07'], [Sym('rev'), '0.5'],
        [Sym('comment'), 1, 'Replaces A25 03456-66525 (LM399 + U501). Generated by tools/gen_sch.py']],
       [Sym('lib_symbols')] + list(used_libs.values())] + items + [
    [Sym('sheet_instances'), [Sym('path'), '/', [Sym('page'), '1']]],
    [Sym('embedded_fonts'), Sym('no')]]

open(os.path.join(PROJ, f'{NAME}.kicad_sch'), 'w').write(dump(sch) + '\n')
open(os.path.join(PROJ, f'{NAME}.kicad_sym'), 'w').write(adr1001_sym.library_text())
open(os.path.join(PROJ, 'sym-lib-table'), 'w').write(
    '(sym_lib_table\n  (version 7)\n  (lib (name "3456-ADR1001")(type "KiCad")(uri "${KIPRJMOD}/3456-ADR1001.kicad_sym")(options "")(descr "project"))\n)\n')
print('ok', len(items), 'items')
