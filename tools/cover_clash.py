#!/usr/bin/env python3
"""Check the cover footprint (flange + screw ears, top and bottom) against component courtyards and THT pin tails.
usage: cover_clash.py crt.json [hull|ears]   (crt.json: [ref, 'F'|'B', [[x, y], ...]] in board mm, from tools/crtdump.py)
Bottom-side parts on the island are checked against the bottom-plate pockets (island.BOT_POCKETS) instead."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import island as I  # noqa: E402

def rrect_pts(x0, y0, x1, y1, r, n=12):
    P = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        P += [(cx + r * math.cos(math.radians(a0 + 90 * k / n)), cy + r * math.sin(math.radians(a0 + 90 * k / n))) for k in range(n + 1)]
    return P

def hull(P):
    P = sorted(set(P))
    def half(Q):
        H = []
        for p in Q:
            while len(H) > 1 and (H[-1][0]-H[-2][0])*(p[1]-H[-2][1]) - (H[-1][1]-H[-2][1])*(p[0]-H[-2][0]) <= 0: H.pop()
            H.append(p)
        return H
    return half(P)[:-1] + half(P[::-1])[:-1]

def inside(poly, p):           # convex, counter-clockwise
    return all((b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0]) >= 0 for a, b in zip(poly, poly[1:] + poly[:1]))

def circle(c, r, n=48):
    return [(c[0] + r*math.cos(2*math.pi*k/n), c[1] + r*math.sin(2*math.pi*k/n)) for k in range(n)]

fx0, fy0, fx1, fy1 = I.flange()
FR = I.CORNER_R + I.SLOT + I.FLANGE
flange = rrect_pts(fx0, fy0, fx1, fy1, FR)

def ears():
    E = []
    for s in I.SCREWS.values():
        h = I.BOSS_D / 2
        sq = [p for p in flange if abs(p[0]-s[0]) <= h and abs(p[1]-s[1]) <= h]
        sq += [(x, y) for x in (s[0]-h, s[0]+h) for y in (s[1]-h, s[1]+h) if inside(hull(flange), (x, y))]
        E.append(hull(circle(s, h) + sq))
    return E

def shapes(mode):
    if mode == 'hull':
        return [hull(flange + sum((circle(s, I.BOSS_D/2) for s in I.SCREWS.values()), []))]
    return [hull(flange)] + ears()

def in_cover(S, p):
    return any(inside(s, p) for s in S)

def dist_out(S, pts, step=0.05):
    """sample polygon edges and interior grid; return min distance from the polygon to the cover (0 = overlap)"""
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    samp = []
    if len(pts) == 1:
        samp = circle(pts[0], 0.9, 16) + pts       # pin tail + solder fillet, r 0.9
    else:
        for a, b in zip(pts, pts[1:] + pts[:1]):
            n = max(1, int(math.dist(a, b) / step))
            samp += [(a[0] + (b[0]-a[0])*k/n, a[1] + (b[1]-a[1])*k/n) for k in range(n)]
    if any(in_cover(S, q) for q in samp):
        return 0.0
    edge = [q for s in S for a, b in zip(s, s[1:] + s[:1]) for q in [a, ((a[0]+b[0])/2, (a[1]+b[1])/2)]]
    return min(math.dist(q, e) for q in samp for e in edge)

if __name__ == '__main__':
    data = json.load(open(sys.argv[1]))
    mode = sys.argv[2] if len(sys.argv) > 2 else 'ears'
    S = shapes(mode)
    ox0, oy0, ox1, oy1 = I.outer()
    worst = {}
    bad = 0
    c = I.POCKET_CLEAR
    pockets = [(x0 - c, y0 - c, x1 + c, y1 + c) for (x0, y0, x1, y1) in I.BOT_POCKETS]
    for ref, side, pts in data:
        if all(ox0 < x < ox1 and oy0 < y < oy1 for x, y in pts):
            if side == 'F':
                continue                                # on the island, under the lid
            # bottom side of the island: must sit inside a bottom-plate pocket (BOT_POCKET_D deep)
            m = max((min(min(x - q[0], q[2] - x, y - q[1], q[3] - y) for x, y in pts) for q in pockets), default=-1)
            print(f'{ref:4s} bottom in pocket: {"NOT COVERED - add it to island.BOT_POCKETS" if m < 0 else f"{m:.2f} mm inside, {I.BOT_POCKET_D} mm deep"}')
            bad += m < 0
            continue
        d = dist_out(S, pts)
        k = (ref, side)
        worst[k] = min(worst.get(k, 9e9), d)
    for (ref, side), d in sorted(worst.items(), key=lambda t: t[1]):
        if d < 1.0:
            print(f'{ref:4s} {"top" if side == "F" else "bottom":6s} {"CLASH" if d == 0 else f"{d:.2f} mm"}')
            bad += d < 0.3
    print(mode, 'parts closer than 0.3 mm:', bad)
