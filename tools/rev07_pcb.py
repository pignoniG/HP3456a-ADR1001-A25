#!/usr/bin/env python3
"""One-shot (2026-12-27): board changes of rev 0.7, in place on the rev 0.6 board as edited by hand (KiCad Python).
Run after tools/rev07_sch.py.  Everything not listed here is left as it is.
 - U3 78L05 (TO-92) with C15, C16, D4 at the lower end; R13 (now 47 ohm) moves next to it, top side.
 - The vias in the pads D2-2, U2-4 and U2-7 move off the pads.
 - No solder mask opening on the thin guard line between U2 pins 2 and 3.  Silkscreen: revision, U3 pin names.
Usage: KiCad python3 tools/rev07_pcb.py 3456-ADR1001.kicad_pcb 3456-ADR1001.kicad_sch"""
import re
import sys
import pcbnew

P, SCH = sys.argv[1:3]
b = pcbnew.LoadBoard(P)
V, MM, mm = pcbnew.VECTOR2I_MM, pcbnew.FromMM, pcbnew.ToMM
SYS = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/'
F, B, I1, I2 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu
assert b.FindFootprintByReference('U3') is None and b.FindFootprintByReference('R14'), 'not a rev 0.6 board'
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


# ---- 1. U3 and its parts: pins 1 OUT, 2 GND, 3 IN from left to right at y = YU
YU = 139.2
place('U3', 'Package_TO_SOT_THT', 'TO-92_Inline_Wide', 126.0, YU, {'1': '/V5', '2': 'PGND', '3': '+15V'}, first='3', want=(1, 0),
      refpos=(123.0, 136.1))
place('C15', 'Capacitor_SMD', 'C_1206_3216Metric', 134.6, 139.6, {'1': '+15V', '2': 'PGND'}, first='1', want=(0, -1), refpos=(136.4, 139.6, 90))
place('C16', 'Capacitor_SMD', 'C_0805_2012Metric', 122.6, 139.6, {'1': '/V5', '2': 'PGND'}, first='1', want=(0, -1), refpos=(121.0, 139.6, 90))
place('D4', 'Diode_SMD', 'D_SOD-323_HandSoldering', 119.4, 139.6, {'1': '/V5', '2': 'PGND'}, first='1', want=(0, -1), refpos=(117.7, 139.6, 90))
P_ = lambda r_, k: xy(pad(r_, k).GetPosition())
o, g, n_ = P_('U3', '1'), P_('U3', '2'), P_('U3', '3')
# R13 to the top side
cut('/VIN', B, P_('R13', '2'), (128.95, 131.5))
r13 = b.FindFootprintByReference('R13')
r13.Flip(r13.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
r13.SetPosition(V(128.0, 135.4)); turn(r13, '1', (-1, 0)); reftext('R13', 127.5, 133.75)
pad('R13', '1').SetNet(net('/V5'))
a, c = P_('R13', '1'), P_('R13', '2')
run('/VIN', F, c, (128.95, c[1] - (128.95 - c[0])), (128.95, 131.5))
run('/V5', F, a, (a[0], 136.4), (o[0], 136.4 + a[0] - o[0]), o)
# input: the old R13 feed on the bottom, then top to U3 and C15
run('+15V', B, (132.11, 131.5), (132.11, 135.0)); via('+15V', 132.11, 135.0)
k = P_('C15', '1')
run('+15V', F, (132.11, 135.0), (132.11, k[1]), (n_[0] + abs(n_[1] - k[1]), k[1]), n_)
run('+15V', F, (132.11, k[1]), k)
# output: C16 and D4 on top
k6, d4 = P_('C16', '1'), P_('D4', '1')
run('/V5', F, o, (o[0] - (o[1] - k6[1]), k6[1]), k6)
run('/V5', F, k6, (d4[0] + abs(d4[1] - k6[1]), k6[1]), d4)
# ground: one rail below the pins, then In1 to the P24-3 tail (PGND)
yg = P_('C15', '2')[1]
run('PGND', F, P_('C15', '2'), (g[0] + 0.8, yg), (g[0], yg - 0.8), g)
run('PGND', F, (g[0], yg - 0.8), (g[0] - 0.8, yg), (P_('C16', '2')[0] + yg - P_('C16', '2')[1], yg), (P_('D4', '2')[0] + yg - P_('D4', '2')[1], yg), P_('D4', '2'))
run('PGND', F, P_('C16', '2'), (P_('C16', '2')[0] + yg - P_('C16', '2')[1], yg))
p3 = xy(next(p for p in b.FindFootprintByReference('J1').Pads() if p.GetNumber() == '3' and mm(p.GetPosition().x) > 133).GetPosition())
run('PGND', I1, p3, (136.3, p3[1] + 136.3 - p3[0]), (136.3, 135.85), (134.4, 137.75), (g[0] + YU - 137.75, 137.75), g)
sync('R13')

# ---- 2. vias off the pads D2-2, U2-7 and U2-4
cut_via('/ZGND', (108.0, 103.2)); run('/ZGND', F, (108.0, 103.2), (108.0, 102.0), (108.78, 101.2))
cut_via('PGND', (121.61, 123.22)); via('PGND', 123.1, 123.215); run('PGND', F, (121.615, 123.215), (123.1, 123.215))
cut_via('-18V', (116.66, 125.75)); via('-18V', 118.0, 126.55)
run('-18V', F, (116.66, 125.755), (117.455, 126.55), (118.0, 126.55)); run('-18V', B, (118.0, 126.55), (117.56, 126.11), (117.56, 125.75))

# ---- 3. guard line between U2 pins 2 and 3 under solder mask; silkscreen
hit = [q for q in DRAW if q.GetClass() == 'PCB_SHAPE' and q.IsOnLayer(F) and close(xy(q.GetStart()), (117.75, 123.85)) and close(xy(q.GetEnd()), (115.54, 123.85))]
assert len(hit) == 1 and hit[0].HasSolderMask()
hit[0].SetHasSolderMask(False)
silk('78L05', 123.0, 137.4)
silk('O', 124.6, 140.0); silk('IN', 132.55, 139.95)         # OUT and IN next to the outer pins
silk('rev 0.7', 113.6, 139.6, 1.0)
htr = [q for q in DRAW if q.GetClass() == 'PCB_TEXT' and q.GetText() == 'HTR-']
assert len(htr) == 1
htr[0].SetPosition(V(131.15, 134.35))             # clear of R13
title = [q for q in DRAW if q.GetClass() == 'PCB_TEXT' and 'A25 replacement' in q.GetText()]
assert len(title) == 1
title[0].SetPosition(V(119.2, 142.0))            # clear of C15

n = 0
for z in ZONES:                                        # teardrops of re-netted pads
    c = z.GetBoundingBox().GetCenter()
    if z.GetZoneName().startswith('$teardrop') and z.GetNetname() == '+15V' and z.IsOnLayer(B) and close((mm(c.x), mm(c.y)), (132.11, 131.5), 1.2):
        b.Remove(z); n += 1
    elif z.GetZoneName().startswith('$teardrop') and any(close((mm(c.x), mm(c.y)), q, 0.9) and z.GetNetname() == m for m, q in
            (('/ZGND', (108.0, 103.2)), ('PGND', (121.61, 123.22)), ('-18V', (116.66, 125.75)), ('/VIN', (130.29, 131.5)))):
        b.Remove(z); n += 1
print('teardrops removed', n)
b.GetTitleBlock().SetRevision('0.7'); b.GetTitleBlock().SetDate('2026-12-27')
b.BuildConnectivity()
pcbnew.ZONE_FILLER(b).Fill([z for z in b.Zones() if not z.GetIsRuleArea()])
pcbnew.SaveBoard(P, b)
print('saved', P)
