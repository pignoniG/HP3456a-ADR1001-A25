#!/usr/bin/env python3
"""One-shot (2026-12-26): board changes of rev 0.6, in place on the hand-routed rev 0.5 board (KiCad Python).
Run after tools/rev06_sch.py.  Everything not listed here is left as routed by hand.
 - R8 (909) and R13 (1.1k) move from the bridge end to the lower board; VIN goes back up on In2.
 - R14 + TP1/TP2 in the +15 V feed of the heater (net HTR_P), below J1.
 - D3 8.2 V zener ZGND-REFGND on the lower board, bottom.
 - R5 pad 1 leaves the BUF_F node and gets its own track to the J3-3 solder tail (REFGND sense).
 - The vias in the U1 pads 6, 11, 16 and 18 move off the pads.
 - TP3 ZGND, TP4 REFGND, TP5 U2 output.
Usage: KiCad python3 tools/rev06_pcb.py 3456-ADR1001.kicad_pcb 3456-ADR1001.kicad_sch"""
import re
import sys
import pcbnew

P, SCH = sys.argv[1:3]
b = pcbnew.LoadBoard(P)
V, MM, mm = pcbnew.VECTOR2I_MM, pcbnew.FromMM, pcbnew.ToMM
SYS = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/'
F, B, I1, I2 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu
assert b.FindFootprintByReference('R14') is None, 'already rev 0.6'
xy = lambda p: (mm(p.x), mm(p.y))
TRACKS, ZONES, DRAW = list(b.GetTracks()), list(b.Zones()), list(b.GetDrawings())
gone = set()

sch = {}
for m in re.finditer(r'\t\(symbol\n\t\t\(lib_id .*?\n\t\)\n', open(SCH).read(), re.S):
    pr = dict(re.findall(r'\(property "([^"]+)" "((?:[^"\\]|\\.)*)"', m[0]))
    sch[pr['Reference']] = (re.search(r'\n\t\t\(uuid "([^"]+)"', m[0])[1], pr)


def close(p, q, tol=0.03):
    return abs(p[0] - q[0]) < tol and abs(p[1] - q[1]) < tol


def cut(net, layer, *pts):
    """Remove the existing chain of segments through pts; every one must exist."""
    for a, c in zip(pts, pts[1:]):
        hit = [t for t in TRACKS if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == net and t.GetLayer() == layer
               and id(t) not in gone and ((close(xy(t.GetStart()), a) and close(xy(t.GetEnd()), c))
                                          or (close(xy(t.GetStart()), c) and close(xy(t.GetEnd()), a)))]
        assert len(hit) == 1, ('segment', net, a, c, len(hit))
        gone.add(id(hit[0])); b.Remove(hit[0])


def cut_via(net, p):
    hit = [t for t in TRACKS if t.GetClass() == 'PCB_VIA' and t.GetNetname() == net and close(xy(t.GetPosition()), p)
           and id(t) not in gone]
    assert len(hit) == 1, ('via', net, p, len(hit))
    gone.add(id(hit[0])); b.Remove(hit[0])


def net(n):
    if b.FindNet(n) is None:
        b.Add(pcbnew.NETINFO_ITEM(b, n))
    return b.FindNet(n)


def run(n, layer, *pts, w=0.3):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(MM(w)); t.SetLayer(layer); t.SetNet(net(n)); b.Add(t)


def via(n, x, y):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(x, y)); v.SetWidth(MM(0.7)); v.SetDrill(MM(0.35)); v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(F, B); v.SetNet(net(n)); b.Add(v)


def pad(ref, num):
    return next(p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() == num)


def sync(ref):
    """Value and fields from the schematic."""
    f = b.FindFootprintByReference(ref)
    for k, v in sch[ref][1].items():
        v = v.replace('\\"', '"')
        if k == 'Value':
            f.SetValue(v)
        elif k not in ('Reference', 'Footprint'):
            f.SetField(k, v)
            g = f.GetFieldByName(k)
            g.SetVisible(False)


def turn(f, first, want):
    """Turn f until pad 'first' lies in direction want (dx, dy) from the centre."""
    for a in (0, 90, 180, 270):
        f.SetOrientationDegrees(a)
        p = next(q for q in f.Pads() if q.GetNumber() == first).GetPosition() - f.GetPosition()
        if (p.x > 1e5) - (p.x < -1e5) == want[0] and (p.y > 1e5) - (p.y < -1e5) == want[1]:
            return
    raise SystemExit('orientation')


def place(ref, lib, name, x, y, nets, bottom=False, first=None, want=None, refpos=None):
    f = pcbnew.FootprintLoad(SYS + lib + '.pretty', name)
    f.SetFPIDAsString(lib + ':' + name); f.SetReference(ref); f.SetPath(pcbnew.KIID_PATH('/' + sch[ref][0]))
    b.Add(f)
    f.SetPosition(V(x, y))
    if bottom:
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    if want:
        turn(f, first, want)
    for p in f.Pads():
        p.SetNet(net(nets[p.GetNumber()]))
    f.Value().SetVisible(False)
    sync(ref)
    reftext(ref, *refpos)
    return f


def reftext(ref, x, y, ang=0, show=True):
    t = b.FindFootprintByReference(ref).Reference()
    t.SetTextSize(V(0.8, 0.8)); t.SetTextThickness(MM(0.12)); t.SetTextAngleDegrees(ang)
    t.SetPosition(V(x, y)); t.SetVisible(show)


def silk(s, x, y, size=0.8, layer=pcbnew.F_SilkS):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s); t.SetPosition(V(x, y)); t.SetLayer(layer); t.SetTextSize(V(size, size)); t.SetTextThickness(MM(0.15 * size))
    t.SetMirrored(layer == pcbnew.B_SilkS); b.Add(t)


# ---- 1. R8 and R13 off the bridge end
cut('/ZGND', B, (115.66, 110.12), (116.2, 110.66), (116.2, 112.04))
cut_via('-15V', (116.2, 115.03))
cut_via('+15V', (118.5, 113.46))
r8, r13 = b.FindFootprintByReference('R8'), b.FindFootprintByReference('R13')
r8.SetPosition(V(115.4, 133.5)); turn(r8, '1', (0, -1)); reftext('R8', 113.4, 133.5, 90)
r13.SetPosition(V(131.2, 131.5)); turn(r13, '1', (1, 0)); reftext('R13', 131.2, 133.2)
run('/ZGND', B, (115.66, 110.12), (115.66, 121.0), (115.4, 121.26), xy(pad('R8', '1').GetPosition()))
run('-15V', B, (134.49, 115.78), (136.3, 117.59), (136.3, 136.4), (134.5, 138.2), (117.0, 138.2), (115.4, 136.6),
    xy(pad('R8', '2').GetPosition()))
run('+15V', B, (130.68, 125.94), (132.11, 127.37), xy(pad('R13', '1').GetPosition()))
run('/VIN', B, xy(pad('R13', '2').GetPosition()), (128.95, 131.5))
via('/VIN', 128.95, 131.5)
run('/VIN', I2, (128.95, 131.5), (128.95, 114.4), (127.55, 113.0), (119.86, 113.0), (118.5, 111.64))

# ---- 2. heater feed: +15 V from J1-5 through R14, then the old +15 V track (now HTR_P) to the island
cut('+15V', F, (134.49, 125.94), (136.59, 125.94), (137.3, 125.23))
for t in TRACKS:
    if id(t) not in gone and t.GetNetname() == '+15V' and not (
            t.GetClass() == 'PCB_TRACK' and close(xy(t.GetStart()), (134.49, 125.94)) and close(xy(t.GetEnd()), (130.68, 125.94))):
        t.SetNet(net('/HTR_P'))
for ref, num in (('U1', '18'), ('C5', '1'), ('C14', '1')):
    pad(ref, num).SetNet(net('/HTR_P'))
place('R14', 'Resistor_SMD', 'R_0805_2012Metric', 134.49, 131.0, {'1': '+15V', '2': '/HTR_P'}, first='1', want=(0, -1),
      refpos=(132.9, 131.3, 90))
place('TP1', 'TestPoint', 'TestPoint_Pad_D1.5mm', 130.8, 130.0, {'1': '+15V'}, refpos=(130.8, 130.0, 0, False))
place('TP2', 'TestPoint', 'TestPoint_Pad_D1.5mm', 130.8, 132.6, {'1': '/HTR_P'}, refpos=(130.8, 132.6, 0, False))
p1, p2 = xy(pad('R14', '1').GetPosition()), xy(pad('R14', '2').GetPosition())
run('+15V', F, (134.49, 125.94), p1, (130.8, p1[1]))
run('/HTR_P', F, p2, (136.0, p2[1]), (137.3, p2[1] - 1.3), (137.3, 125.23))
run('/HTR_P', F, p2, (133.8, 132.6), (130.8, 132.6))
silk('HTR+', 130.8, 128.25); silk('HTR-', 130.8, 134.35); silk('10mV/mA', 134.2, 135.8)

# ---- 3. D3 on the lower board, bottom side; cathode (1) to the REFGND shield planes
place('D3', 'Diode_SMD', 'D_SOD-323', 117.5, 128.4, {'1': 'REFGND', '2': '/ZGND'}, bottom=True, first='1', want=(1, 0),
      refpos=(117.5, 130.0))
run('/ZGND', B, xy(pad('D3', '2').GetPosition()), (115.4, 128.4))
run('REFGND', B, xy(pad('D3', '1').GetPosition()), (119.7, 128.4))
via('REFGND', 119.7, 128.4)

# ---- 4. REFGND sense: R5 pad 1 -> J3-3 solder tail, bottom layer, own track over the bridge
cut('REFGND', F, (105.9, 93.51), (105.92, 95.55))
run('REFGND', F, (105.9, 93.51), (107.2, 94.81), w=0.25)
via('REFGND', 107.2, 94.9)
run('REFGND', B, (107.2, 94.9), (111.6, 99.3), (111.6, 104.9), (113.9, 107.2), (113.9, 110.6), (111.95, 112.55), (111.95, 116.2),
    (109.4, 118.75), (106.64, 118.75), (104.53, 120.86))

# ---- 5. vias off the U1 pads
cut_via('/REF6P6', (115.6, 92.1)); cut('/REF6P6', I1, (115.6, 93.96), (115.6, 92.1))
via('/REF6P6', 120.2, 91.6)
run('/REF6P6', I1, (115.6, 93.96), (116.56, 93.0), (118.8, 93.0), (120.2, 91.6))
cut_via('Net-(U1-BUF_INP)', (111.4, 96.3)); cut('Net-(U1-BUF_INP)', I1, (111.4, 96.3), (109.08, 96.3))
via('Net-(U1-BUF_INP)', 110.1, 95.9)
run('Net-(U1-BUF_INP)', F, (111.4, 96.3), (110.5, 96.3), (110.1, 95.9))
run('Net-(U1-BUF_INP)', I1, (110.1, 95.9), (109.7, 96.3), (109.08, 96.3))
cut_via('-15V', (115.6, 100.5)); cut('-15V', F, (115.6, 100.5), (115.8, 100.3))
cut('-15V', B, (115.82, 96.77), (115.82, 100.28), (115.6, 100.5))
via('-15V', 115.6, 98.9)
run('-15V', F, (115.6, 100.5), (115.6, 98.9)); run('-15V', B, (115.82, 96.77), (115.82, 98.68), (115.6, 98.9))
cut_via('/HTR_P', (118.14, 100.5)); cut('/HTR_P', B, (118.14, 98.53), (118.14, 100.5))
via('/HTR_P', 118.14, 101.93)
run('/HTR_P', B, (118.14, 98.53), (118.14, 101.93))

# ---- 6. test pads
y = 133.0
place('TP3', 'TestPoint', 'TestPoint_Pad_D1.5mm', 112.6, y, {'1': '/ZGND'}, refpos=(112.6, y, 0, False))
place('TP4', 'TestPoint', 'TestPoint_Pad_D1.5mm', 119.7, y, {'1': 'REFGND'}, refpos=(119.7, y, 0, False))
place('TP5', 'TestPoint', 'TestPoint_Pad_D1.5mm', 123.2, y, {'1': '/Q501B'}, refpos=(123.2, y, 0, False))
run('/ZGND', B, (114.0, 119.85), (114.5, 120.35), (114.5, 130.1), (113.4, 131.2)); via('/ZGND', 113.4, 131.2)
run('/ZGND', F, (113.4, 131.2), (112.6, 132.0), (112.6, y))
run('REFGND', B, (119.7, 128.4), (119.7, 131.2)); via('REFGND', 119.7, 131.2); run('REFGND', F, (119.7, 131.2), (119.7, y))
run('/Q501B', F, (123.2, 129.31), (123.2, y))
silk('ZGND', 112.6, y + 1.75); silk('REFGND', 118.9, y + 1.75); silk('U2 OUT', 124.1, y + 1.75)
silk('rev 0.6', 126.5, 140.8, 1.0)

# ---- values
for ref in ('R8', 'R13', 'R4', 'R5', 'U2', 'D2'):
    sync(ref)

# ---- teardrops that belonged to removed tracks or changed nets (KiCad redraws them on the next edit)
spots = [(116.2, 112.04), (116.2, 114.96), (116.2, 115.03), (118.5, 113.46), (134.49, 125.94), (105.9, 93.51), (105.92, 95.55),
         (115.6, 92.1), (111.4, 96.3), (115.6, 100.5), (118.14, 100.5), (115.82, 96.77), (118.14, 98.53)]
n = 0
for z in ZONES:
    if z.GetZoneName().startswith('$teardrop'):
        o = z.Outline()
        old15 = z.GetNetname() == '+15V'
        hit = old15 or any(o.Contains(V(*q)) and z.GetNetname() in ('/ZGND', '-15V', 'REFGND', '/REF6P6', 'Net-(U1-BUF_INP)')
                           for q in spots)
        bb = z.GetBoundingBox()                            # the tips next to the old R8 pads
        c = (mm(bb.GetCenter().x), mm(bb.GetCenter().y))
        hit = hit or (z.GetNetname() == '/ZGND' and close(c, (116.2, 111.5), 0.4)) \
            or (z.GetNetname() == 'REFGND' and (close(c, (105.925, 94.81), 0.1) or close(c, (105.905, 94.03), 0.1))) \
            or (z.GetNetname() == '-15V' and (close(c, (116.55, 115.03), 0.3) or close(c, (116.0, 114.8), 0.3)))
        if hit:
            b.Remove(z); n += 1
assert n == 20, n                # incl. the two that bridged R5 pad 1 to C1 pad 1: see tools/check_kelvin.py
print('teardrops removed', n)
b.GetTitleBlock().SetRevision('0.6'); b.GetTitleBlock().SetDate('2026-12-26')
b.BuildConnectivity()
pcbnew.ZONE_FILLER(b).Fill([z for z in b.Zones() if not z.GetIsRuleArea()])
pcbnew.SaveBoard(P, b)
print('saved', P)
