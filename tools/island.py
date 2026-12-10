"""Shared geometry of the ADR1001 island, its slots and the two-part cover (board coordinates, mm, top view).

Used by gen_pcb.py (KiCad Python), route.py and gen_cover.py (system Python).
The island carries U1 and all reference parts (R1..R7, C1..C4, C13, C14, D2; C5, C6 on the bottom side).  A milled slot surrounds it except
for ONE bridge in the middle of the lower side: every island net crosses there (single thermal and leakage
path).  The top cover's walls and the bottom plate's ribs meet inside the slot; both rest on the outer board
(flange) and are clamped by two M2 screws at opposite corners (H3 top left, H4 bottom right).
"""

BOARD_GROWTH = 16.0        # board extended at the top edge (side opposite the old LM399)
SLOT = 1.6                 # slot width
CORNER_R = 2.0             # island corner radius (outer slot corners CORNER_R + SLOT); slot ends at the bridge are semicircles
ISLAND = (104.0, 90.4, 124.6, 107.81)          # x0, y0, x1, y1 of the island copper area
BRIDGES = ((113.12, 116.97),)                   # x range of the single bridge on the lower side
FLANGE = 1.2               # cover flange width outside the slot
SCREWS = {'H3': (107.0, 86.9), 'H4': (123.21, 111.32)}   # M2 at opposite corners, clamp top cover + bottom plate

# cover (printed, PETG/ASA)
TOP_H = 6.0                # top cover height above the board (12 mm available; rev 0.5: 6 mm = 4.5 mm cavity, less air)
WALL = 1.0                 # wall / rib thickness (sits in the 1.6 mm slot, 0.3 mm play per side for SLS)
LID = 1.5
INTO_SLOT = 0.8            # wall/rib depth into the slot from each side (board 1.6 mm)
BOT_T = 3.1                # bottom plate thickness, flat underside (2026-12-10: was 1.2 mm plus a bump under C5/C6
                           # reaching 3.1 mm; 6.3 mm of room measured under the board). M2 countersunk head flush.
SCREW_L = 10               # M2 countersunk screw length (was 8 with the 1.2 mm plate)
BOSS_D = 6.0               # screw boss / ear diameter (room for an M2 hex nut pocket)
# Parts on the island's BOTTOM side (C5, C6 under U1 since the 2026-12-08 layout) sit in a local pocket of the bottom
# plate; the rest of the island keeps its 0.5 mm air gap to the plate.
BOT_POCKETS = ((114.625, 92.95, 117.015, 97.64),    # C6 courtyard, board coords (cover_clash.py checks them)
               (116.945, 94.715, 119.335, 99.405))  # C5 courtyard; staggered since 2026-12-10, the two pockets merge
POCKET_CLEAR = 0.3         # pocket outline beyond the courtyards
BOT_POCKET_D = 2.3         # pocket depth below the board: 1206 X7R up to 1.8 mm thick + solder + ~0.4 mm
BOT_FLOOR = 0.8            # pocket floor: BOT_POCKET_D + BOT_FLOOR = 3.1 mm = BOT_T, so no bump below the plate


def outer():
    x0, y0, x1, y1 = ISLAND
    return x0 - SLOT, y0 - SLOT, x1 + SLOT, y1 + SLOT


def flange():
    x0, y0, x1, y1 = outer()
    return x0 - FLANGE, y0 - FLANGE, x1 + FLANGE, y1 + FLANGE


def slot_outline():
    """The cut-out as one closed path of ('line', p0, p1) / ('arc', p0, mid, p1) items, board coordinates.
    Rounded island corners (CORNER_R), concentric outer corners, semicircular slot ends at the bridge."""
    import math
    ix0, iy0, ix1, iy1 = ISLAND
    ox0, oy0, ox1, oy1 = outer()
    (a0, a1), = BRIDGES
    r, R, h = CORNER_R, CORNER_R + SLOT, SLOT / 2
    ym = (iy1 + oy1) / 2
    k = 1 - 1 / math.sqrt(2)

    def corner(cx, cy, rad, p0, p1):          # quarter arc from p0 to p1 around (cx, cy)
        mx = cx + ((p0[0] - cx) + (p1[0] - cx)) / math.sqrt(2)
        my = cy + ((p0[1] - cy) + (p1[1] - cy)) / math.sqrt(2)
        return ('arc', p0, (mx, my), p1)
    P = []
    P.append(('line', (a0 - h, oy1), (ox0 + R, oy1)))
    P.append(corner(ox0 + R, oy1 - R, R, (ox0 + R, oy1), (ox0, oy1 - R)))
    P.append(('line', (ox0, oy1 - R), (ox0, oy0 + R)))
    P.append(corner(ox0 + R, oy0 + R, R, (ox0, oy0 + R), (ox0 + R, oy0)))
    P.append(('line', (ox0 + R, oy0), (ox1 - R, oy0)))
    P.append(corner(ox1 - R, oy0 + R, R, (ox1 - R, oy0), (ox1, oy0 + R)))
    P.append(('line', (ox1, oy0 + R), (ox1, oy1 - R)))
    P.append(corner(ox1 - R, oy1 - R, R, (ox1, oy1 - R), (ox1 - R, oy1)))
    P.append(('line', (ox1 - R, oy1), (a1 + h, oy1)))
    P.append(('arc', (a1 + h, oy1), (a1, ym), (a1 + h, iy1)))
    P.append(('line', (a1 + h, iy1), (ix1 - r, iy1)))
    P.append(corner(ix1 - r, iy1 - r, r, (ix1 - r, iy1), (ix1, iy1 - r)))
    P.append(('line', (ix1, iy1 - r), (ix1, iy0 + r)))
    P.append(corner(ix1 - r, iy0 + r, r, (ix1, iy0 + r), (ix1 - r, iy0)))
    P.append(('line', (ix1 - r, iy0), (ix0 + r, iy0)))
    P.append(corner(ix0 + r, iy0 + r, r, (ix0 + r, iy0), (ix0, iy0 + r)))
    P.append(('line', (ix0, iy0 + r), (ix0, iy1 - r)))
    P.append(corner(ix0 + r, iy1 - r, r, (ix0, iy1 - r), (ix0 + r, iy1)))
    P.append(('line', (ix0 + r, iy1), (a0 - h, iy1)))
    P.append(('arc', (a0 - h, iy1), (a0, ym), (a0 - h, oy1)))
    return P


def slot_polygons():
    """Closed outline of the cut-out as a polygon (arcs flattened), for plots."""
    import math
    pts = []
    for it in slot_outline():
        if it[0] == 'line':
            pts.append(it[1])
        else:
            (x0, y0), (xm, ym), (x1, y1) = it[1:]
            ax, ay = x0 - xm, y0 - ym
            bx, by = x1 - xm, y1 - ym
            d = 2 * (x0 * (ym - y1) + xm * (y1 - y0) + x1 * (y0 - ym))
            cx = ((x0**2 + y0**2) * (ym - y1) + (xm**2 + ym**2) * (y1 - y0) + (x1**2 + y1**2) * (y0 - ym)) / d
            cy = ((x0**2 + y0**2) * (x1 - xm) + (xm**2 + ym**2) * (x0 - x1) + (x1**2 + y1**2) * (xm - x0)) / d
            rr = math.hypot(x0 - cx, y0 - cy)
            t0, tm, t1 = (math.atan2(y - cy, x - cx) for x, y in ((x0, y0), (xm, ym), (x1, y1)))
            def norm(a):
                while a < t0: a += 2 * math.pi
                return a
            tm_, t1_ = norm(tm), norm(t1)
            if tm_ > t1_:
                t1_ -= 2 * math.pi
            for i in range(16):
                t = t0 + (t1_ - t0) * i / 16
                pts.append((cx + rr * math.cos(t), cy + rr * math.sin(t)))
    return [pts]


def slot_rects():
    """The same cut-out as axis-aligned rectangles (x0, y0, x1, y1), for the router and the cover."""
    ix0, iy0, ix1, iy1 = ISLAND
    ox0, oy0, ox1, oy1 = outer()
    (a0, a1), = BRIDGES
    return [(ox0, oy0, ox1, iy0),          # top
            (ox0, iy0, ix0, oy1),          # left
            (ix1, iy0, ox1, oy1),          # right
            (ix0, iy1, a0, oy1),           # bottom left of the bridge
            (a1, iy1, ix1, oy1)]           # bottom right of the bridge
