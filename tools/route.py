#!/usr/bin/env python3
"""Simple 2-layer grid router for 3456-ADR1001.kicad_pcb (no Freerouting available here).

Grid A* (8-connected, two layers, via cost) over clearance-inflated obstacle maps.
Each net is routed as a tree: every next pad connects to the copper already routed for that net.
Replaces all tracks/vias.  Run with the system python3 (needs numpy) after tools/gen_pcb.py;
KiCad's Python is called through tools/pcbio.py to read pads and write tracks.
"""
import heapq
import math
import os
import random
import sys

import json
import subprocess
import tempfile

import numpy as np

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(PROJ, '3456-ADR1001.kicad_pcb')

G = 0.1                 # grid, mm
CLR = 0.25              # clearance, mm
TW = {'default': 0.25}   # track width per net
WIDE = {'+15V': 0.4, '-15V': 0.4, 'PGND': 0.4, '-18V': 0.4, '+5V': 0.4}
VIA_D, VIA_DR = 0.7, 0.35
VIA_COST = 60           # in grid steps
BOTTOM_PENALTY = 2.5    # cost factor for bottom-layer steps (keep most copper on top)
EDGE_CLR = 0.5

KPY = '/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3'
HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp()
subprocess.run([KPY, f'{HERE}/pcbio.py', 'export', PCB, f'{TMP}/g.json'], check=True,
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
GEOM = json.load(open(f'{TMP}/g.json'))
BX0, BY0, BXW, BYW = GEOM['box']
NX, NY = int(BXW / G) + 1, int(BYW / G) + 1


def cell(x, y):
    return int(round((y - BY0) / G)), int(round((x - BX0) / G))


def xy(iy, ix):
    return BX0 + ix * G, BY0 + iy * G


YY, XX = np.mgrid[0:NY, 0:NX]
PX, PY = BX0 + XX * G, BY0 + YY * G

# ------------------------------------------------------------------ copper shapes
# each shape: (kind, params, layers, net)  kind 'rect' (x0,y0,x1,y1) / 'circ' (x,y,r)
shapes = []
pads_of_net = {}
for pd in GEOM['pads']:
    x, y = pd['x'], pd['y']
    if pd['npth']:
        shapes.append(('circ', (x, y, pd['drill'] / 2), [0, 1], '#hole'))
        continue
    layers = [L for L, on in ((0, pd['top']), (1, pd['bot'])) if on]
    net = pd['net'] or None
    if pd['circle']:
        sh = ('circ', (x, y, pd['size'] / 2))
    else:
        sh = ('rect', tuple(pd['box']))
    if not net or net.startswith('unconnected-'):
        net = '#nc'
    shapes.append(sh + (layers, net))
    if not net.startswith('#'):
        pads_of_net.setdefault(net, []).append((pd['ref'] + '.' + pd['num'], sh, layers))


# slots around the ADR1001 island are board edges (EDGE_CLR from copper)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import island  # noqa: E402
_g = EDGE_CLR - CLR
for (x0, y0, x1, y1) in island.slot_rects():
    shapes.append(('rect', (x0 - _g, y0 - _g, x1 + _g, y1 + _g), [0, 1], '#edge'))


def dist(sh):
    kind, p = sh[0], sh[1]
    if kind == 'circ':
        x, y, r = p
        return np.hypot(PX - x, PY - y) - r
    x0, y0, x1, y1 = p
    dx = np.maximum(np.maximum(x0 - PX, PX - x1), 0)
    dy = np.maximum(np.maximum(y0 - PY, PY - y1), 0)
    inside = (dx == 0) & (dy == 0)
    d = np.hypot(dx, dy)
    d[inside] = -np.minimum(np.minimum(PX - x0, x1 - PX), np.minimum(PY - y0, y1 - PY))[inside]
    return d


# per layer: nearest distance to copper of each "other" net is what matters. Keep, per layer,
# owner (net id of copper within the keep-out radius) with -2 for conflicts.
# inner island planes (In1/In2, ZGND) are tied to ZGND only through this via (see gen_pcb.STAR_VIA)
STAR = (113.70, 99.00)
_star = ('circ', (STAR[0], STAR[1], VIA_D / 2))
shapes.append(_star + ([0, 1], 'ZGND'))
pads_of_net['ZGND'].append(('STAR.1', _star, [0, 1]))

# Star topology: these nets are routed as separate branches, each from its own pads to the star pad(s).
# Branches of one net may not touch each other (or the net's other pads) except at the star.
GROUPS = {
    # ZGND star = U1 pins 14/15 (REF_GND).  Buffer return, VIN bypass, R8 current path and the
    # error-amp reference sense (R10) are separate branches; the R8 path carries ~10 mA.
    'ZGND#join': ['U1.14', 'U1.15', 'STAR.1'],
    'ZGND#buf': ['U1.14', 'U1.13', 'C2.2', 'D2.2'],
    'ZGND#fb': ['U1.14', 'R6.2', 'C3.2'],
    'ZGND#set': ['U1.15', 'R4.2', 'R1.2'],
    'ZGND#vin': ['U1.15', 'C4.2'],
    'ZGND#r8': ['U1.14', 'R8.1', 'TP1.1'],
    'ZGND#sense': ['U1.14', 'R10.1'],
    # REFGND star = U1 pin 12 (BUF_F): divider sense, output cap/clamp and the line to the meter
    'REFGND#fb': ['U1.12', 'R5.1', 'C1.1'],
    'REFGND#c2': ['U1.12', 'C2.1', 'D2.1'],
    'REFGND#out': ['U1.12', 'J3.3', 'TP2.1', 'C9.2', 'R12.2', 'C13.2'],
}
for g, refs in GROUPS.items():
    real = g.split('#')[0]
    pads_of_net[g] = [pd for pd in pads_of_net[real] if pd[0] in refs]
    assert len(pads_of_net[g]) == len(refs), (g, refs)
REAL = {g: g.split('#')[0] for g in GROUPS}
NETS = sorted(pads_of_net)
NID = {n: i for i, n in enumerate(NETS)}
ISX0, ISY0, ISX1, ISY1 = island.ISLAND
ON_ISLAND = (PX > ISX0 - 1) & (PX < ISX1 + 1) & (PY > ISY0 - 1) & (PY < ISY1 + 0.2)


def pad_center(sh):
    if sh[0] == 'circ':
        return sh[1][0], sh[1][1]
    x0, y0, x1, y1 = sh[1]
    return (x0 + x1) / 2, (y0 + y1) / 2


def touches_island(n):
    return any(ISX0 <= pad_center(p[1])[0] <= ISX1 and ISY0 <= pad_center(p[1])[1] <= ISY1 for p in pads_of_net[n])
FREE, BLOCK = -1, -2


def new_owner():
    return np.full((2, NY, NX), FREE, dtype=np.int32)


def mark(owner, mask, layer, nid):
    o = owner[layer]
    if nid is None:
        o[mask] = BLOCK
        return
    m_free = mask & (o == FREE)
    m_conf = mask & (o != FREE) & (o != nid)
    o[m_free] = nid
    o[m_conf] = BLOCK


def base_owner(halfw):
    """Obstacle map for track centres of half-width halfw."""
    owner = new_owner()
    # board edge
    dx = np.minimum(PX - BX0, BX0 + BXW - PX)
    dy = np.minimum(PY - BY0, BY0 + BYW - PY)
    edge = np.minimum(dx, dy) < EDGE_CLR + halfw
    owner[0][edge] = BLOCK
    owner[1][edge] = BLOCK
    for sh in shapes:
        d = dist(sh)
        net = sh[3]
        nid = NID.get(net)
        for L in sh[2]:
            mark(owner, d < CLR + halfw, L, nid)
    return owner


def pad_cells(sh, layers):
    d = dist(sh)
    m = d < -0.05
    if not m.any():
        m = d < G
    return [(L, iy, ix) for L in layers for iy, ix in zip(*np.nonzero(m))]


DIRS = [(0, 1, 1.0), (0, -1, 1.0), (1, 0, 1.0), (-1, 0, 1.0),
        (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]


def astar(owner_t, owner_v, nid, starts, targets):
    tset = set(targets)
    tl = np.array([(t[1], t[2]) for t in targets])
    ty, tx = tl[:, 0].mean(), tl[:, 1].mean()

    def h(iy, ix):
        return math.hypot(iy - ty, ix - tx) * 0.9
    openh = []
    gbest = {}
    prev = {}
    for s in starts:
        gbest[s] = 0.0
        heapq.heappush(openh, (h(s[1], s[2]), 0.0, s))
    ok_t = (owner_t == FREE) | (owner_t == nid)
    ok_v = (owner_v == FREE) | (owner_v == nid)
    while openh:
        f, g, cur = heapq.heappop(openh)
        if g > gbest.get(cur, 1e18):
            continue
        if cur in tset:
            path = [cur]
            while path[-1] in prev:
                path.append(prev[path[-1]])
            return path[::-1]
        L, iy, ix = cur
        fac = BOTTOM_PENALTY if L == 1 else 1.0
        for dy, dx, c in DIRS:
            ny_, nx_ = iy + dy, ix + dx
            if not (0 <= ny_ < NY and 0 <= nx_ < NX) or not ok_t[L, ny_, nx_]:
                continue
            if dy and dx and not (ok_t[L, iy, nx_] and ok_t[L, ny_, ix]):
                continue
            nxt = (L, ny_, nx_)
            ng = g + c * fac
            if ng < gbest.get(nxt, 1e18):
                gbest[nxt] = ng
                prev[nxt] = cur
                heapq.heappush(openh, (ng + h(ny_, nx_), ng, nxt))
        if ok_v[0, iy, ix] and ok_v[1, iy, ix]:
            nxt = (1 - L, iy, ix)
            ng = g + VIA_COST
            if ng < gbest.get(nxt, 1e18):
                gbest[nxt] = ng
                prev[nxt] = cur
                heapq.heappush(openh, (ng + h(iy, ix), ng, nxt))
    return None


def disk_mask(cells_xy, r):
    m = np.zeros((NY, NX), bool)
    rr = int(math.ceil(r / G))
    for iy, ix in cells_xy:
        y0, y1 = max(0, iy - rr), min(NY, iy + rr + 1)
        x0, x1 = max(0, ix - rr), min(NX, ix + rr + 1)
        sub = (YY[y0:y1, x0:x1] - iy) ** 2 + (XX[y0:y1, x0:x1] - ix) ** 2 <= (r / G) ** 2
        m[y0:y1, x0:x1] |= sub
    return m


def mst_order(pads):
    """Prim order of pad indices by centre distance."""
    def cen(sh):
        if sh[0] == 'circ':
            return sh[1][0], sh[1][1]
        x0, y0, x1, y1 = sh[1]
        return (x0 + x1) / 2, (y0 + y1) / 2
    cs = [cen(p[1]) for p in pads]
    done = [0]
    rest = list(range(1, len(pads)))
    order = []
    while rest:
        best = min(((math.dist(cs[i], cs[j]), j) for i in done for j in rest))
        order.append(best[1])
        done.append(best[1])
        rest.remove(best[1])
    return order


def route_all(order, maxw):
    # routed copper of all nets, as (net, layer, cells) for building obstacle maps
    routed = {n: {0: [], 1: []} for n in NETS}
    vias = {n: [] for n in NETS}
    result = {}
    base = {}
    for n in order:
        hw = WIDE.get(n, TW['default']) / 2
        key = round(hw, 3)
        if key not in base:
            base[key] = (base_owner(hw), base_owner(VIA_D / 2))
        ot, ov = base[key][0].copy(), base[key][1].copy()
        # add other nets' routed copper
        for m, cps in routed.items():
            if m == n:
                continue
            mid = NID[m]
            mw = WIDE.get(m, TW['default']) / 2
            for L in (0, 1):
                if cps[L]:
                    mark(ot, disk_mask(cps[L], mw + CLR + hw), L, mid)
                    mark(ov, disk_mask(cps[L], mw + CLR + VIA_D / 2), L, mid)
            for (iy, ix) in vias[m]:
                for L in (0, 1):
                    mark(ot, disk_mask([(iy, ix)], VIA_D / 2 + CLR + hw), L, mid)
                    mark(ov, disk_mask([(iy, ix)], VIA_D / 2 + CLR + VIA_D / 2), L, mid)
        nid = NID[n]
        real = REAL.get(n)
        if real:
            # the real net's pads are passable only if they belong to this branch
            rid = NID[real]
            mine = {p[0] for p in pads_of_net[n]}
            mt, mv = ot == rid, ov == rid
            ot[mt] = BLOCK
            ov[mv] = BLOCK
            for ref, sh, lay in pads_of_net[real]:
                if ref in mine:
                    d = dist(sh)
                    for L in lay:
                        ot[L][mt[L] & (d < CLR + hw)] = nid
                        ov[L][mv[L] & (d < CLR + VIA_D / 2)] = nid
        if real == 'ZGND':
            for L in (0, 1):
                ov[L][ON_ISLAND] = BLOCK
        if not touches_island(n):
            for L in (0, 1):
                ot[L][ON_ISLAND] = BLOCK
                ov[L][ON_ISLAND] = BLOCK
        pads = pads_of_net[n]
        if len(pads) < 2:
            continue
        tree = set(pad_cells(pads[0][1], pads[0][2]))
        paths = []
        for j in mst_order(pads):
            tgt = pad_cells(pads[j][1], pads[j][2])
            if set(tgt) & tree:
                tree |= set(tgt)
                continue
            p = astar(ot[0:2] if False else ot, ov, nid, list(tree), tgt)
            if p is None:
                return None, n, pads[j][0]
            paths.append(p)
            tree |= set(p) | set(tgt)
            for (L, iy, ix) in p:
                routed[n][L].append((iy, ix))
            for a, b in zip(p, p[1:]):
                if a[0] != b[0]:
                    vias[n].append((a[1], a[2]))
            # own copper must not block later branches of the same net: nothing to do (owner==nid ok)
        result[n] = paths
    return result, None, None


def emit(result):
    tracks, vias = [], []
    for n, paths in result.items():
        w = WIDE.get(n, TW['default'])
        for p in paths:
            run = [p[0]]
            for a, b in zip(p, p[1:]):
                if a[0] != b[0]:
                    put_run(run, n, w, tracks)
                    x, y = xy(a[1], a[2])
                    vias.append(dict(x=x, y=y, d=VIA_D, drill=VIA_DR, net=REAL.get(n, n)))
                    run = [b]
                else:
                    run.append(b)
            put_run(run, n, w, tracks)
    vias.append(dict(x=STAR[0], y=STAR[1], d=VIA_D, drill=VIA_DR, net='ZGND'))
    json.dump(dict(tracks=tracks, vias=vias), open(f'{TMP}/r.json', 'w'))
    out = subprocess.run([KPY, f'{HERE}/pcbio.py', 'apply', PCB, f'{TMP}/r.json'], check=True,
                         capture_output=True, text=True).stdout
    print(out.strip())


def put_run(run, n, w, tracks):
    if len(run) < 2:
        return
    L = run[0][0]
    pts = [run[0]]
    for i in range(1, len(run) - 1):
        d1 = (run[i][1] - run[i - 1][1], run[i][2] - run[i - 1][2])
        d2 = (run[i + 1][1] - run[i][1], run[i + 1][2] - run[i][2])
        if d1 != d2:
            pts.append(run[i])
    pts.append(run[-1])
    for a, b in zip(pts, pts[1:]):
        (x1, y1), (x2, y2) = xy(a[1], a[2]), xy(b[1], b[2])
        tracks.append(dict(x1=x1, y1=y1, x2=x2, y2=y2, w=w, layer=L, net=REAL.get(n, n)))


if __name__ == '__main__':
    multi = [n for n in NETS if len(pads_of_net[n]) > 1 and n not in GROUPS.values() and n not in ('ZGND', 'REFGND')]
    # big nets first, then by span
    order = sorted(multi, key=lambda n: (not touches_island(n), -len(pads_of_net[n])))
    rnd = random.Random(1)
    for attempt in range(40):
        res, fail, pad = route_all(order, None)
        if res is not None:
            print(f'routed all {len(res)} nets on attempt {attempt + 1}')
            emit(res)
            sys.exit(0)
        print(f'attempt {attempt + 1}: failed {fail} at {pad}')
        order.remove(fail)
        order.insert(0, fail)
        if attempt % 5 == 4:
            rnd.shuffle(order)
    sys.exit('routing failed')
