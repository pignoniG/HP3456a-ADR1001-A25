#!/usr/bin/env python3
"""Write a25_rev05.asc: an LTspice schematic of the rev 0.5 deck (a25_rev05.inc + seq5.cir parameters).

Same circuit and same model workarounds as the text decks (node 0 = ZGND, RG = meter REFGND, chip VIN/heater fed
from ZGND-referenced sources with their currents copied into the real network).

Layout: U1 and U2 carry net labels on their pins. Every other part sits in a functional block, standing upright in a
row; within a block, pins of the same net are joined by a wire rail above or below the row and labelled once, and
node 0 (ZGND) is drawn with the ground symbol. Blocks talk to each other through net labels.
Uses LTspice's own ADR1001 and ADA4522-1 symbols. Runs only in Windows LTspice (see README.txt).
  python3 make_asc.py
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'a25_rev05.asc')

# two-terminal symbols: (top pin, bottom pin) offsets in R0
PINS2 = {
    'res': ((16, 16), (16, 96)), 'cap': ((16, 0), (16, 64)), 'voltage': ((0, 16), (0, 96)),
    'current': ((0, 0), (0, 80)), 'bi': ((0, 0), (0, 80)), 'f': ((0, 0), (0, 80)),
    'diode': ((16, 0), (16, 64)), 'zener': ((16, 0), (16, 64)), 'LED': ((16, 0), (16, 64)),
}
GRID = 16
LEVEL = 32          # vertical pitch of the wire rails
CHAR = 11           # rough width of one character of size-2 text


def snap(v):
    return int(round(v / GRID)) * GRID


class Sheet:
    def __init__(self):
        self.wires, self.flags, self.syms, self.texts = [], [], [], []

    def wire(self, a, b):
        if a != b:
            self.wires.append(f'WIRE {a[0]} {a[1]} {b[0]} {b[1]}')

    def flag(self, p, net):
        self.flags.append(f'FLAG {p[0]} {p[1]} {net}')

    def text(self, x, y, s, size=2, directive=False):
        s = s.replace('\n', '\\n')
        self.texts.append(f'TEXT {x} {y} Left {size} {"!" if directive else ";"}{s}')

    def symbol(self, sym, x, y, name, value, rot='R0'):
        self.syms += [f'SYMBOL {sym} {x} {y} {rot}', f'SYMATTR InstName {name}', f'SYMATTR Value {value}']

    def pin_labels(self, pins):
        """pins: [((x, y), net, direction[, stub length])] - a stub with a label, ground symbol for node 0."""
        d = {'u': (0, -1), 'd': (0, 1), 'l': (-1, 0), 'r': (1, 0)}
        for pin in pins:
            (x, y), net, k = pin[:3]
            n = pin[3] if len(pin) > 3 else 32
            ux, uy = d[k]
            e = (x + n * ux, y + n * uy)
            self.wire((x, y), e)
            self.flag(e, net)

    def side(self, pins, ypin, up):
        """Join the pins of one side of a block row. pins: [(x, net)], all at height ypin.
        Each net with 2+ pins gets a horizontal rail; rails that would overlap go to different levels."""
        sgn = -1 if up else 1
        nets = {}
        for x, net in pins:
            if net == '0':
                continue
            nets.setdefault(net, []).append(x)
        spans = sorted(((min(xs), max(xs), net) for net, xs in nets.items()), key=lambda s: (s[1] - s[0], s[0]))
        levels = []   # list of lists of (x0, x1)
        lev = {}
        for x0, x1, net in spans:
            for i, used in enumerate(levels):
                if all(x1 + 48 < a or x0 - 48 > b for a, b in used):
                    used.append((x0, x1)); lev[net] = i; break
            else:
                levels.append([(x0, x1)]); lev[net] = len(levels) - 1
        for net, xs in nets.items():
            yr = ypin + sgn * ((LEVEL if up else 48) + LEVEL * lev[net])
            for x in xs:
                self.wire((x, ypin), (x, yr))
            self.wire((min(xs), yr), (max(xs), yr))
            self.flag((min(xs), yr), net)
        for x, net in pins:
            if net == '0':
                self.wire((x, ypin), (x, ypin + 16))
                self.flag((x, ypin + 16), '0')
        return len(levels)

    def block(self, x, y, title, parts):
        """A row of upright parts; y = height of the top pins. Returns the x after the block."""
        self.text(x, y - LEVEL * 4 - 32, title)
        top, bot = [], []
        xp = x + 32
        ybot = y + 96
        for p in parts:
            sym, name, value, nets = p[:4]
            if sym == 'pnp':                        # C top, B left, E bottom
                xp += 32
                sx, sy = xp - 64, y
                self.symbol(sym, sx, sy, name, value)
                top.append((xp, nets[0]))
                self.wire((sx, sy + 48), (sx - 32, sy + 48))
                self.flag((sx - 32, sy + 48), nets[1])
                self.wire((xp, y + 96), (xp, ybot))
                bot.append((xp, nets[2]))
                w = 64 + CHAR * max(len(name), len(value))
            else:
                (tx, ty), (bx, by) = PINS2[sym]
                a, b = nets
                rot = 'R0'
                if a == '0' and b != '0':           # turn it over (pin 2 on top) so currents keep their sign
                    rot = 'R180'
                    a, b = b, a
                if rot == 'R0':
                    sx, sy = xp - tx, y - ty
                    pb = (sx + bx, sy + by)
                else:
                    sx, sy = xp + bx, y + by        # R180 maps (u, v) -> (-u, -v)
                    pb = (sx - tx, sy - ty)
                self.symbol(sym, sx, sy, name, value, rot)
                top.append((xp, a))
                self.wire(pb, (xp, ybot))
                bot.append((xp, b))
                w = 48 + CHAR * max(len(name), len(value))
            xp += max(112, snap(w + 24))
        self.side(top, y, True)
        self.side(bot, ybot, False)
        return max(xp + 64, x + snap(CHAR * len(title)) + 96)


ADR_PINS = [(-144, 304), (-208, -336), (128, -336), (-32, -336), (208, -336), (640, 16), (640, 112), (640, -144),
            (304, -336), (400, -336), (640, -96), (480, 304), (-32, 304), (-496, 304), (-608, 304), (-608, -336),
            (48, -336), (-464, -336), (-336, -336)]
ADR_NETS = ['ISET', 'TSET', 'REF6P6', 'REF6P6', 'REF6P6', 'INV2', 'INV1', 'FB', 'VDOUT', 'BUF_INP', 'RG', '0', '0',
            'HGN', 'HTR_ILIM', 'HTRC', 'VINC', 'PWRGD', 'TCHIP']

DIRECTIVES = """.param tr=5m trn=5m tdp=0 tdn=0 tstep1=100 tstep2=100 tstep3=100 tstep4=100 dvp=0 dvn=0 dit=0 dim=0
.param vinz=15.2 vhz=22 c1=100n c2=1u r8=806 r13=1k c4=2.2u c4b=10u dcl=1 c10=39p cld=1u c9=1p r11=1m
.tran 0 0.4 0 startup
.model DSCH D(IS=1e-7 N=1.05 RS=2 CJO=10p)
.model LED D(IS=1e-20 N=1.8 RS=10)
.model DZ9 D(IS=1e-14 BV=9.09 IBV=1m RS=10)
.model DSI D(IS=2.5e-9 N=1.75 RS=0.5 CJO=2p)
.model QP PNP(BF=150 IS=1e-14 VAF=80 CJC=8p CJE=20p TF=0.5n RB=50)
.meas tran zg FIND -V(RG) AT=0.39
.meas tran zabove MIN V(RG) FROM 0 TO 0.39
.meas tran vin FIND V(VIN) AT=0.39
.meas tran i13 FIND I(R13) AT=0.39
.meas tran ir8 FIND I(R8) AT=0.39
.meas tran m12 FIND V(M12VA,RG) AT=0.39"""

NOTES = """A25 rev 0.5 (ADR1001 upside down) with the A20 error-amplifier loop. Generated by make_asc.py from a25_rev05.inc;
parameters as seq5.cir (both rails ramp together in 5 ms). Edit the .param lines for the other cases.
GROUND SYMBOL = ZGND (node 0), NOT the meter ground. The ADI ADR1001 model only works with its grounds at node 0
(see README.txt), so the meter reference ground REFGND is net RG, held by the buffer. Read voltages relative to RG:
V(RG) = REFGND - ZGND = +6.96 V running; ZGND = -V(RG).
The chip's VIN and HTR_IN pins see ideal ZGND-referenced sources (VVC, VHC); B2 and F3 copy those currents into
the real network. Runs only in Windows LTspice 24+ (the Mac LTspice 17 cannot run the ADR1001 model)."""


def main():
    s = Sheet()
    s.text(96, -160, 'HP 3456A A25 reference, rev 0.5: ADR1001 + U2 error amplifier, with the A20 -12 VA follower', size=3)

    # row 1: supplies and model workarounds
    x = s.block(96, 128, 'Supplies (referred to REFGND = RG)', [
        ('voltage', 'V15', 'PWL(0 0 {tdp+1n} 0 {tdp+tr} 15 {tstep1} 15 {tstep1+1u} {15+dvp})', ['P15', 'RG']),
        ('voltage', 'V15N', 'PWL(0 0 {tdn+1n} 0 {tdn+trn} -15 {tstep2} -15 {tstep2+1u} {-15+dvn})', ['N15', 'RG']),
        ('voltage', 'V18N', 'PWL(0 0 {tdn+1n} 0 {tdn+trn} -18)', ['N18', 'RG']),
    ])
    s.block(x + 64, 128, 'Model workarounds (not on the board): chip VIN/HTR_IN fed from ZGND, B2/F3 copy the currents', [
        ('voltage', 'VVC', '{vinz}', ['VINC', '0']),
        ('bi', 'B2', 'I=-I(VVC)*limit(V(VIN)/9,0,1)', ['VIN', '0']),
        ('voltage', 'VHC', '{vhz}', ['HTRC', '0']),
        ('voltage', 'VHG', '0', ['HGN', '0']),
        ('f', 'F3', 'VHG 1', ['P15', 'N15']),
        ('res', 'RTS', '1G', ['TSET', '0']),
        ('res', 'RI1', '1G', ['INV1', '0']),
        ('res', 'RI2', '1G', ['INV2', '0']),
        ('res', 'RTC', '1G', ['TCHIP', '0']),
    ])

    # row 2: U1 with its network to the right
    ux, uy = 800, 1000
    s.symbol('References\\ADR1001', ux, uy, 'U1', 'ADR1001')
    top = sorted((px, net) for (px, py), net in zip(ADR_PINS, ADR_NETS) if py < 0 and px not in (128, 208, 640))
    s.pin_labels([((ux + px, uy - 336), net, 'u', 32 if i % 2 == 0 else 96) for i, (px, net) in enumerate(top)])
    for px in (128, 208):                                   # REF6P6_F and VDIN joined, one label
        s.wire((ux + px, uy - 336), (ux + px, uy - 464))
    s.wire((ux + 128, uy - 464), (ux + 208, uy - 464))
    s.flag((ux + 208, uy - 464), 'REF6P6')
    s.pin_labels([((ux + px, uy + py), net, 'd' if py > 0 else 'r', 32 if py > 0 else 64)
                  for (px, py), net in zip(ADR_PINS, ADR_NETS) if py >= 0 or px == 640])
    s.text(ux - 608, uy + 400, 'U1 ADR1001: 1 ISET, 2 TSET, 3/4/5 REF6P6 F/S/VDIN, 6 INV2, 7 INV1, 8 BUF_S (FB), 9 VDOUT, 10 BUF_INP,')
    s.text(ux - 608, uy + 432, '11 BUF_F (= REFGND), 12 BUF_GND, 13 REF_GND, 14 HTR_GND, 15 HTR_ILIM, 16 HTR_IN, 17 VIN, 18 PWRGD,')
    s.text(ux - 608, uy + 464, '19 TCHIP (sim only: V = chip temperature in deg C). TSET open = 70 C oven.')

    x0 = 1700
    x = s.block(x0, 720, 'Reference network', [
        ('res', 'R1', '102', ['ISET', '0']),
        ('res', 'R2', '10', ['HTR_ILIM', 'HGN']),
        ('res', 'R7', '1m', ['REF6P6', 'BUF_INP']),
    ])
    x = s.block(x, 720, 'Buffer gain: REFGND - ZGND = 6.96 V', [
        ('res', 'R5', '1.10k', ['RG', 'FB']),
        ('cap', 'C1', '{c1}', ['RG', 'FB']),
        ('cap', 'C2', '{c2}', ['RG', '0']),
        ('res', 'R6', '20.0k', ['FB', '0']),
    ])
    s.block(x, 720, 'PWRGD LED', [
        ('res', 'R9', '39k', ['P15', 'LEDA']),
        ('LED', 'D1', 'LED', ['LEDA', 'PWRGD']),
    ])
    x = s.block(x0, 1200, 'VIN feed, ZGND clamp, pull-down', [
        ('res', 'R13', '{r13}', ['P15', 'VIN']),
        ('cap', 'C4', '{c4}', ['VIN', '0']),
        ('cap', 'C4B', '{c4b}', ['VIN', 'RG']),
        ('diode', 'DCL', 'DSCH {dcl}', ['0', 'RG']),
        ('res', 'R8', '{r8}', ['0', 'N15']),
    ])
    s.block(x, 1200, 'Test current', [
        ('current', 'ITZ', 'PWL(0 0 {tstep3} 0 {tstep3+1u} {dit})', ['RG', '0']),
    ])

    # row 3: U2 and the A20 side
    vx, vy = 256, 1840
    s.symbol('OpAmps\\ADA4522-1', vx, vy, 'U2', 'ADA4522-1')
    s.pin_labels([((vx - 32, vy + 48), 'TAP', 'l', 64), ((vx, vy + 32), 'RG', 'u', 48),
                  ((vx, vy + 96), 'N18', 'd', 48), ((vx + 32, vy + 64), 'EA_OUT', 'r', 80)])
    s.wire((vx - 32, vy + 80), (vx - 64, vy + 80)); s.wire((vx - 64, vy + 80), (vx - 64, vy + 144))
    s.wire((vx - 64, vy + 144), (vx - 96, vy + 144)); s.flag((vx - 96, vy + 144), 'EA_P')
    s.text(vx - 96, vy - 96, 'U2 error amplifier (on the A25)')
    x = s.block(640, 1920, 'U2 network', [
        ('res', 'R10', '1k', ['0', 'EA_P']),
        ('cap', 'C9', '{c9}', ['EA_P', '0']),
        ('cap', 'C10', '{c10}', ['EA_OUT', 'TAP']),
        ('res', 'R11', '{r11}', ['EA_OUT', 'Q501B']),
    ])
    s.block(x + 64, 1920, 'A20 side (approximate): Q501 PNP follower makes -12 VA, load, divider tap back to U2', [
        ('pnp', 'Q501', 'QP', ['QC', 'Q501B', 'M12VA']),
        ('res', 'R512', '390', ['QC', 'N18']),
        ('cap', 'C506', '100n', ['QC', 'RG']),
        ('zener', 'DZ503', 'DZ9', ['QC', 'M12VA']),
        ('diode', 'D502', 'DSI', ['M12VA', 'RG']),
        ('res', 'RLD', '4k', ['M12VA', 'RG']),
        ('current', 'IM12', 'PWL(0 0 {tstep4} 0 {tstep4+1u} {dim})', ['RG', 'M12VA']),
        ('cap', 'CLD', '{cld}', ['M12VA', 'RG']),
        ('res', 'RDT', '45k', ['M12VA', 'TAP']),
        ('res', 'RDB', '59.6k', ['TAP', 'RG']),
    ])

    s.text(96, 2320, DIRECTIVES, directive=True)
    s.text(1600, 2320, NOTES)
    lines = ['Version 4', 'SHEET 1 4400 2900'] + s.wires + s.flags + s.syms + s.texts
    open(OUT, 'w', newline='\r\n').write('\n'.join(lines) + '\n')
    print('wrote', OUT)


if __name__ == '__main__':
    main()
