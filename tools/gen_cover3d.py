#!/usr/bin/env python3
# SUPERSEDED: the KiCad cover models now come from the STLs (SCAD PART 3/4 -> tools/stl2wrl.py). Running this overwrites them with an approximate hand mesh.
"""Display models (VRML) of the ADR1001 island cover for the KiCad 3D viewer, from tools/island.py.

Writes 3dmodels/ADR1001_cover_top.wrl and 3dmodels/ADR1001_cover_bottom.wrl.  Same geometry as
mech/adr1001_cover.scad (tools/gen_cover.py), built directly as meshes (no CAD kernel needed): rounded
wall ring (in the slot below the board, open at the bridge), lid, flange with the screw bosses, bottom
plate with ribs.  Screw holes in the flange and plate and the 0.5 mm pocket under the island are not
modelled (display only; print from the .scad).

Model frame = footprint 3456-ADR1001:ADR1001_Cover placed at the island centre:
x right, y up (board y flipped), z = 0 on the board top.  KiCad VRML units are 0.1 inch (2.54 mm).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import island as I  # noqa: E402

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ix0, iy0, ix1, iy1 = I.ISLAND
CX, CY = (ix0 + ix1) / 2, (iy0 + iy1) / 2
BOARD = 1.6
FLANGE_T = 1.2
BOSS_H = 4.5
TOP_R = 2.0                 # cap top edge radius, as in gen_cover.py
PILOT = 2.4                 # M2 clearance (hex nut pocket at the boss top, not modelled)
BRIDGE_GAP = 0.3
N = 720                       # angular resolution of the loops
GAP = (I.SLOT - I.WALL) / 2
R = I.CORNER_R
(A0, A1), = I.BRIDGES


def rrect(x0, y0, x1, y1, rad, n=64):
    pts = []
    for (cx, cy, a) in ((x1 - rad, y0 + rad, -90), (x1 - rad, y1 - rad, 0), (x0 + rad, y1 - rad, 90), (x0 + rad, y0 + rad, 180)):
        for k in range(n + 1):
            t = math.radians(a + 90 * k / n)
            pts.append((cx + rad * math.cos(t), cy + rad * math.sin(t)))
    return pts


def hull(pts):
    pts = sorted(set(pts))
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def polar(loop):
    """Resample a star-shaped loop (board coordinates) at N equal angles about the island centre."""
    out = []
    edges = list(zip(loop, loop[1:] + loop[:1]))
    for k in range(N):
        t = 2 * math.pi * k / N
        dx, dy = math.cos(t), math.sin(t)
        best = 0
        for (x1, y1), (x2, y2) in edges:
            ex, ey = x2 - x1, y2 - y1
            den = dx * ey - dy * ex
            if abs(den) < 1e-12:
                continue
            s = ((x1 - CX) * ey - (y1 - CY) * ex) / den      # along the ray
            u = ((x1 - CX) * dy - (y1 - CY) * dx) / den      # along the edge
            if s > 0 and -1e-9 <= u <= 1 + 1e-9:
                best = max(best, s)
        out.append((CX + best * dx, CY + best * dy))
    return out


class Mesh:
    def __init__(self):
        self.v, self.f = [], []

    def vert(self, x, y, z):            # board coordinates -> model frame (mm)
        self.v.append((x - CX, CY - y, z))
        return len(self.v) - 1

    def quad(self, a, b, c, d):
        self.f.append((a, b, c, d))

    def band(self, outer, inner, z0, z1, skip=lambda p: False, z0_alt=None, alt=lambda p: False):
        """Ring between two polar loops, as one closed segment per angle step (skipped segments leave a gap)."""
        for k in range(N):
            o0, o1, i0, i1 = outer[k], outer[(k + 1) % N], inner[k], inner[(k + 1) % N]
            if any(skip(p) for p in (o0, o1, i0, i1)):
                continue
            zb = z0_alt if (z0_alt is not None and any(alt(p) for p in (o0, o1, i0, i1))) else z0
            ids = [self.vert(x, y, z) for z in (zb, z1) for (x, y) in (o0, o1, i1, i0)]
            b0, b1, b2, b3, t0, t1, t2, t3 = ids
            self.quad(t0, t1, t2, t3); self.quad(b3, b2, b1, b0)      # top, bottom
            self.quad(b0, b1, t1, t0); self.quad(b2, b3, t3, t2)      # outer, inner side
            self.quad(b3, b0, t0, t3); self.quad(b1, b2, t2, t1)      # segment ends

    def dome(self, loops, zs):
        """Solid stacked from polar loops at heights zs (lofted sides, flat bottom and top)."""
        rings = [[self.vert(x, y, z) for x, y in lp] for lp, z in zip(loops, zs)]
        c0, c1 = self.vert(CX, CY, zs[0]), self.vert(CX, CY, zs[-1])
        n = len(loops[0])
        for k in range(n):
            j = (k + 1) % n
            self.f.append((c0, rings[0][j], rings[0][k])); self.f.append((c1, rings[-1][k], rings[-1][j]))
            for a, b in zip(rings, rings[1:]):
                self.quad(a[k], a[j], b[j], b[k])

    def plate(self, loop, z0, z1):
        """Solid prism over a convex (polar) loop."""
        c0, c1 = self.vert(CX, CY, z0), self.vert(CX, CY, z1)
        lo = [self.vert(x, y, z0) for x, y in loop]
        hi = [self.vert(x, y, z1) for x, y in loop]
        n = len(loop)
        for k in range(n):
            j = (k + 1) % n
            self.f.append((c1, hi[k], hi[j])); self.f.append((c0, lo[j], lo[k]))
            self.quad(lo[k], lo[j], hi[j], hi[k])

    def tube(self, x, y, ro, ri, z0, z1, n=48):
        for k in range(n):
            a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            o0, o1 = (x + ro * math.cos(a), y + ro * math.sin(a)), (x + ro * math.cos(b), y + ro * math.sin(b))
            i0, i1 = (x + ri * math.cos(a), y + ri * math.sin(a)), (x + ri * math.cos(b), y + ri * math.sin(b))
            ids = [self.vert(px, py, z) for z in (z0, z1) for (px, py) in (o0, o1, i1, i0)]
            b0, b1, b2, b3, t0, t1, t2, t3 = ids
            self.quad(t0, t1, t2, t3); self.quad(b3, b2, b1, b0)
            self.quad(b0, b1, t1, t0); self.quad(b2, b3, t3, t2)

    def wrl(self, path, rgb, transparency):
        s = 2.54
        with open(path, 'w') as fh:
            fh.write('#VRML V2.0 utf8\n# GENERATED by tools/gen_cover3d.py from tools/island.py\n')
            fh.write('Shape {\n appearance Appearance { material Material { diffuseColor %.3f %.3f %.3f '
                     'specularColor 0.2 0.2 0.2 shininess 0.2 transparency %.2f } }\n' % (rgb + (transparency,)))
            fh.write(' geometry IndexedFaceSet {\n  solid FALSE\n  creaseAngle 0.5\n  coord Coordinate { point [\n')
            fh.write(',\n'.join('%.4f %.4f %.4f' % (x / s, y / s, z / s) for x, y, z in self.v))
            fh.write(' ] }\n  coordIndex [\n')
            fh.write(',\n'.join(' '.join(str(i) for i in f) + ' -1' for f in self.f))
            fh.write(' ]\n }\n}\n')
        print('wrote', path, len(self.v), 'vertices', len(self.f), 'faces')


ox0, oy0, ox1, oy1 = I.outer()
fx0, fy0, fx1, fy1 = I.flange()
wall_out = polar(rrect(ox0 + GAP, oy0 + GAP, ox1 - GAP, oy1 - GAP, R + I.SLOT - GAP))
wall_in = polar(rrect(ix0 - GAP, iy0 - GAP, ix1 + GAP, iy1 + GAP, R + GAP))
fl = rrect(fx0, fy0, fx1, fy1, R + I.SLOT + I.FLANGE)
import cover_clash  # noqa: E402  (same flange + screw-ear footprint as the clash check)
_loops = [polar(sh) for sh in cover_clash.shapes('ears')]
outline = [max(pts, key=lambda q: math.dist(q, (CX, CY))) for pts in zip(*_loops)]
outline = [(x, max(y, 84.2)) for x, y in outline]          # H3 ear trimmed at the board edge


def at_bridge(p):            # the wall leaves the slot open at the bridge (and its round ends)
    return A0 - 1.0 < p[0] < A1 + 1.0 and p[1] > iy1 - 0.5


top = Mesh()
top.band(wall_out, wall_in, -I.INTO_SLOT, I.TOP_H - TOP_R, skip=lambda p: False, z0_alt=BRIDGE_GAP, alt=at_bridge)
_d = [TOP_R * (1 - math.cos(math.pi / 2 * k / 10)) for k in range(11)]
top.dome([polar(rrect(ox0 + GAP + d, oy0 + GAP + d, ox1 - GAP - d, oy1 - GAP - d, R + I.SLOT - GAP - d)) for d in _d],
         [I.TOP_H - TOP_R + TOP_R * math.sin(math.pi / 2 * k / 10) for k in range(11)])   # lid, rounded top edge
top.band(outline, wall_out, 0.0, FLANGE_T)                        # flange
for sx, sy in I.SCREWS.values():
    top.tube(sx, sy, I.BOSS_D / 2, PILOT / 2, 0.0, BOSS_H)        # screw bosses
bot = Mesh()
bot.plate(outline, -BOARD - I.BOT_T, -BOARD)                      # plate
bot.band(wall_out, wall_in, -BOARD, -I.INTO_SLOT - 0.05, skip=at_bridge)   # ribs up into the slot

os.makedirs(os.path.join(PROJ, '3dmodels'), exist_ok=True)
top.wrl(os.path.join(PROJ, '3dmodels', 'ADR1001_cover_top.wrl'), (0.10, 0.55, 0.55), 0.45)
bot.wrl(os.path.join(PROJ, '3dmodels', 'ADR1001_cover_bottom.wrl'), (0.90, 0.50, 0.10), 0.30)
print('footprint origin (island centre): %.3f %.3f' % (CX, CY))
