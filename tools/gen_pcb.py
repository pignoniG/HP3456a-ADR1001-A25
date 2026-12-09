#!/usr/bin/env python3
"""Build 3456-ADR1001.kicad_pcb from the schematic netlist: outline, holes, connectors and placement.

Geometry comes from photos of the original A25 (scaled on the 2.54 mm connector pitch) and the
A20 locator in the manual: A20 header pins on a 0.1" grid, P25 column 0.9" from P24,
P24-1 level with P25A-1, P25B-2..4 level with P24-3..5.  TO BE CONFIRMED with a calliper.

Run with KiCad's Python:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 tools/gen_pcb.py
"""
import os
import subprocess
import sys
import tempfile

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse, find, find1  # noqa: E402
import island  # noqa: E402

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = '3456-ADR1001'
K = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
SYSFP = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints'
MM = pcbnew.FromMM

# ------------------------------------------------------------------ geometry (top view, mm)
X0, Y0 = 100.0, 100.0 - island.BOARD_GROWTH   # board top-left (original A25 top edge was at y = 100)
BW, BH = 39.24, 43.42 + island.BOARD_GROWTH    # original outline 39.24 x 43.42 (photo estimate)
RC = 1.5                        # corner radius
H1 = (132.00, 104.82)           # M3 eyelets (photo estimate, 26.1 x 32.7 mm apart)
H2 = (105.90, 137.52)
P24X = 130.68                   # A20 J24 pin column (entry holes)
P25X = P24X - 22.86             # A20 J25 pin column
ROW0 = 115.78                   # row of P24-1 / P25A-1
PITCH = 2.54
KK_ENTRY = 3.81                 # tail-to-entry offset of the Molex footprint

# ref: (x, y, rotation)   rotation in degrees, KiCad convention (CCW on screen)
# rev 0.4: single bridge (x 112.9..118.3) under U1's lower edge, cover screws H3/H4 at opposite corners,
# 4 layers with ZGND island planes on In1/In2.
# rev 0.3 layout: U1 rotated 180 deg so that ZGND/BUF_F/BUF_GND (pins 12..15) face the left bridge and the
# heater/VIN/PWRGD pins (16..20) face the right bridge.  Reference parts R1, R3/R4 (TSET), R7/C3 (BUF_INP)
# moved onto the island so that no high-impedance node crosses a bridge.
UX, UY = 115.6, 96.3
PLACE = {
    # connectors: position = pad 1 (tail)
    'J1': (P24X + KK_ENTRY, ROW0, 90),                 # pins 1..5 downwards, tails to the right
    'J2': (P25X - KK_ENTRY, ROW0, 270),                # pin 1 = tap, pin 2 one row up
    'J3': (P25X - KK_ENTRY, ROW0 + 4 * PITCH, 270),    # pin 1 = P25B-4 (bottom) .. pin 3 = P25B-2
    'H1': H1 + (0,), 'H2': H2 + (0,),
    'H3': island.SCREWS['H3'] + (0,), 'H4': island.SCREWS['H4'] + (0,),
    # ---- island (under the cover)
    'U1': (UX, UY, 180),
    # left column. FB divider: R5/R6 side by side (isothermal), BUF_S pads at the top, C1 below
    'R5': (105.90, 92.60, 90), 'R6': (108.00, 92.60, 270), 'C1': (107.40, 95.55, 0),
    # BUF_INP filter (REF6P6 -> R7 -> BUF_INP, C3 to ZGND)
    'R7': (107.00, 98.00, 0), 'C3': (107.40, 100.50, 180),
    # start-up clamp and buffer output cap at BUF_F (REFGND) / BUF_GND (ZGND), next to the left bridge
    'D2': (106.90, 103.20, 0), 'C2': (111.60, 103.40, 0),
    # right column: TSET divider R3/R4, RISET R1, VIN bypass C4 at pin 19
    'R3': (122.60, 92.60, 90), 'R4': (122.60, 96.05, 270), 'R1': (122.60, 99.52, 270),
    'C4': (122.60, 103.30, 270),
    # island test points on the bottom side (bring-up only, cover removed)
    'TP3': (117.00, 94.50, 0), 'TP4': (113.60, 95.20, 0), 'TP7': (117.20, 98.00, 0),
    # ---- off island
    'R8': (113.20, 114.60, 0), 'TP1': (108.80, 109.60, 0),
    'R2': (118.80, 111.60, 90), 'R13': (121.40, 113.30, 90), 'C13': (123.80, 114.00, 90),
    'C6': (126.20, 116.60, 90), 'C5': (126.20, 123.60, 90),
    'R9': (130.60, 131.20, 0), 'D1': (135.20, 131.20, 180),
    'TP2': (111.40, 125.60, 0), 'TP5': (126.40, 108.60, 0),
    'TP6': (129.00, 110.40, 0), 'TP8': (112.40, 129.40, 0), 'TP9': (125.60, 128.60, 0),
    'R12': (123.60, 119.80, 90),
    # error amplifier
    'U2': (118.60, 121.00, 0),
    'R10': (112.60, 119.20, 0), 'C9': (112.40, 122.80, 0),
    'C10': (118.60, 126.40, 0), 'R11': (122.40, 126.40, 0),
    'C11': (118.40, 132.00, 0), 'C12': (118.40, 134.60, 0),
}
BOTTOM = {'TP3', 'TP4', 'TP7'}

def netlist():
    tmp = tempfile.mkdtemp()
    subprocess.run([K, 'sch', 'export', 'netlist', '-o', f'{tmp}/n.net', f'{PROJ}/{NAME}.kicad_sch'],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    t = parse(open(f'{tmp}/n.net').read())
    comps = {}
    for c in find(find1(t, 'components'), 'comp'):
        ref = str(find1(c, 'ref')[1])
        comps[ref] = dict(value=str(find1(c, 'value')[1]), fp=str(find1(c, 'footprint')[1]),
                          uuid=str(find1(c, 'tstamps')[1]))
    nets = {}
    for n in find(find1(t, 'nets'), 'net'):
        name = str(find1(n, 'name')[1]).lstrip('/')
        for nd in find(n, 'node'):
            nets[(str(find1(nd, 'ref')[1]), str(find1(nd, 'pin')[1]))] = name
    return comps, nets


def libpath(nick):
    if nick == NAME:
        return f'{PROJ}/{NAME}.pretty'
    return f'{SYSFP}/{nick}.pretty'


def edge_outline(board):
    def seg(a, b):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I_MM(*a)); s.SetEnd(pcbnew.VECTOR2I_MM(*b))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); board.Add(s)

    def arc(c, start):
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
        s.SetCenter(pcbnew.VECTOR2I_MM(*c)); s.SetStart(pcbnew.VECTOR2I_MM(*start))
        s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); board.Add(s)
    x1, y1, x2, y2 = X0, Y0, X0 + BW, Y0 + BH
    seg((x1 + RC, y1), (x2 - RC, y1)); seg((x2, y1 + RC), (x2, y2 - RC))
    seg((x2 - RC, y2), (x1 + RC, y2)); seg((x1, y2 - RC), (x1, y1 + RC))
    arc((x2 - RC, y1 + RC), (x2 - RC, y1)); arc((x2 - RC, y2 - RC), (x2, y2 - RC))
    arc((x1 + RC, y2 - RC), (x1 + RC, y2)); arc((x1 + RC, y1 + RC), (x1, y1 + RC))


def add_slot(board):
    """Edge.Cuts of the island slot (rounded corners, semicircular ends) from island.slot_outline()."""
    for it in island.slot_outline():
        if it[0] == 'line':
            sh = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
            sh.SetStart(pcbnew.VECTOR2I_MM(*it[1])); sh.SetEnd(pcbnew.VECTOR2I_MM(*it[2]))
        else:
            sh = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
            sh.SetArcGeometry(pcbnew.VECTOR2I_MM(*it[1]), pcbnew.VECTOR2I_MM(*it[2]), pcbnew.VECTOR2I_MM(*it[3]))
        sh.SetLayer(pcbnew.Edge_Cuts); sh.SetWidth(MM(0.1)); board.Add(sh)


def island_cuts(board):
    add_slot(board)
    # cover footprint (flange outline and screw bosses) on the user layers, for reference
    x0, y0, x1, y1 = island.flange()
    for layer in (pcbnew.Cmts_User, pcbnew.F_Fab):
        r = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_RECT)
        r.SetStart(pcbnew.VECTOR2I_MM(x0, y0)); r.SetEnd(pcbnew.VECTOR2I_MM(x1, y1))
        r.SetLayer(layer); r.SetWidth(MM(0.12)); board.Add(r)
        for (sx, sy) in island.SCREWS.values():
            c = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_CIRCLE)
            c.SetCenter(pcbnew.VECTOR2I_MM(sx, sy)); c.SetEnd(pcbnew.VECTOR2I_MM(sx + island.BOSS_D / 2, sy))
            c.SetLayer(layer); c.SetWidth(MM(0.12)); board.Add(c)
    t = pcbnew.PCB_TEXT(board)
    t.SetText('ADR1001 cover: keep flange area free of parts')
    t.SetPosition(pcbnew.VECTOR2I_MM((x0 + x1) / 2, y0 - 0.6))
    t.SetLayer(pcbnew.Cmts_User); t.SetTextSize(pcbnew.VECTOR2I_MM(0.8, 0.8)); board.Add(t)


STAR_VIA = (113.70, 99.00)   # the only connection of the inner island planes to ZGND (U1 pins 14/15)


def island_planes(board, net):
    """Solid ZGND pours on In1/In2, island only: heat spreader (R5/R6, R3/R4, R1 isothermal with U1) and
    guard under the reference nodes.  Tied to ZGND at STAR_VIA only, so no return current flows in them;
    they stop 0.5 mm short of the slot and do not cross the bridges (thermal isolation kept)."""
    x0, y0, x1, y1 = island.ISLAND
    e = 0.5
    for layer in (pcbnew.In1_Cu, pcbnew.In2_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(net)
        z.SetZoneName('ISLAND_PLANE')
        z.SetLocalClearance(MM(0.3))
        z.SetMinThickness(MM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
        ol = z.Outline()
        ol.NewOutline()
        for (x, y) in ((x0 + e, y0 + e), (x1 - e, y0 + e), (x1 - e, y1 - e), (x0 + e, y1 - e)):
            ol.Append(MM(x), MM(y))
        board.Add(z)


def build():
    comps, nets = netlist()
    board = pcbnew.NewBoard(f'{PROJ}/{NAME}.kicad_pcb')
    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(4)
    board.SetCopperLayerCount(4)
    ds.m_TrackMinWidth = MM(0.2)
    ds.m_MinClearance = MM(0.2)
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetClearance(MM(0.25)); nc.SetTrackWidth(MM(0.3)); nc.SetViaDiameter(MM(0.7)); nc.SetViaDrill(MM(0.35))
    edge_outline(board)
    island_cuts(board)
    netinfo = {}
    for name in sorted(set(nets.values())):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netinfo[name] = ni
    for ref, c in sorted(comps.items()):
        nick, fpname = c['fp'].split(':')
        fp = pcbnew.FootprintLoad(libpath(nick), fpname)
        if fp is None:
            raise SystemExit(f'{ref}: footprint {c["fp"]} not found')
        fp.SetReference(ref)
        fp.SetValue(c['value'])
        fp.SetFPIDAsString(c['fp'])
        fp.SetPath(pcbnew.KIID_PATH('/' + c['uuid']))
        x, y, rot = PLACE[ref]
        board.Add(fp)
        fp.SetPosition(pcbnew.VECTOR2I_MM(x, y))
        fp.SetOrientationDegrees(rot)
        if ref in BOTTOM:
            fp.SetLayerAndFlip(pcbnew.B_Cu)
        fp.Reference().SetTextSize(pcbnew.VECTOR2I_MM(0.8, 0.8))
        fp.Reference().SetTextThickness(MM(0.12))
        fp.Value().SetVisible(False)
        if ref.startswith('H'):
            fp.Reference().SetVisible(False)
        if ref in ('U1', 'J1', 'J2', 'J3'):   # reference text inside the body
            fp.Reference().SetPosition(pcbnew.VECTOR2I_MM(*(PLACE[ref][:2] if ref == 'U1' else
                {'J1': (133.4, 121.0), 'J2': (102.4, 114.5), 'J3': (102.4, 123.4)}[ref])))
            fp.Reference().SetTextAngleDegrees(0)
        for pad in fp.Pads():
            n = nets.get((ref, pad.GetNumber()))
            if n and not n.startswith('unconnected-'):
                pad.SetNet(netinfo[n])
    island_planes(board, netinfo['ZGND'])
    board.BuildConnectivity()
    return board


if __name__ == '__main__':
    b = build()
    # sanity: entry holes of the connectors must sit on the A20 grid
    for ref in ('J1', 'J2', 'J3'):
        fp = b.FindFootprintByReference(ref)
        npth = sorted((round(pcbnew.ToMM(p.GetPosition().x), 2), round(pcbnew.ToMM(p.GetPosition().y), 2))
                      for p in fp.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH)
        tails = {p.GetNumber(): (round(pcbnew.ToMM(p.GetPosition().x), 2), round(pcbnew.ToMM(p.GetPosition().y), 2))
                 for p in fp.Pads() if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH}
        print(ref, 'entry', npth, 'tails', tails)
    pcbnew.SaveBoard(f'{PROJ}/{NAME}.kicad_pcb', b)
    print('saved')
