#!/usr/bin/env python3
"""System python: plot pcbdump.py JSON (pads, courtyards, tracks, ratsnest, slots) to PNG for layout review.
   python3 tools/pcbplot.py dump.json out.png [x0 y0 x1 y1]"""
import json
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle, Circle  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import island  # noqa: E402

d = json.load(open(sys.argv[1]))


def unrouted(d):
    """Geometric connectivity per net -> MST edges between unconnected clusters (my own ratsnest)."""
    import math
    items = []   # (net, kind, data)
    for p in d['pads']:
        if p['net'] and not p['npth'] and not p['net'].startswith('unconnected'):
            items.append((p['net'], 'pad', p))
    for t in d['tracks']:
        items.append((t['net'], 'trk', t))
    for v in d['vias']:
        items.append((v['net'], 'via', v))
    par = list(range(len(items)))

    def f(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i

    def segd(px, py, t):
        ax, ay, bx, by = t['x1'], t['y1'], t['x2'], t['y2']
        dx, dy = bx - ax, by - ay
        L = dx * dx + dy * dy
        u = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
        return math.hypot(ax + u * dx - px, ay + u * dy - py)

    def inpad(x, y, p, lay):
        if (lay == 0 and not p['top']) or (lay == 1 and not p['bot']):
            return False
        x0, y0, x1, y1 = p['box']
        return x0 - 0.01 <= x <= x1 + 0.01 and y0 - 0.01 <= y <= y1 + 0.01

    def touch(a, b):
        ka, A = a[1], a[2]; kb, B = b[1], b[2]
        if ka == 'pad' and kb == 'pad':
            return False
        if ka != 'trk' and kb == 'trk':
            a, b = b, a; ka, A, kb, B = kb, B, ka, A
        if ka == 'trk' and kb == 'trk':
            if A['layer'] != B['layer']:
                return False
            return min(segd(A['x1'], A['y1'], B), segd(A['x2'], A['y2'], B), segd(B['x1'], B['y1'], A),
                       segd(B['x2'], B['y2'], A)) < 0.02
        if ka == 'trk' and kb == 'pad':
            return inpad(A['x1'], A['y1'], B, A['layer']) or inpad(A['x2'], A['y2'], B, A['layer'])
        if ka == 'trk' and kb == 'via':
            return min(math.hypot(A['x1'] - B['x'], A['y1'] - B['y']), math.hypot(A['x2'] - B['x'], A['y2'] - B['y'])) < 0.02
        if ka == 'via' and kb == 'pad' or ka == 'pad' and kb == 'via':
            V, P = (A, B) if ka == 'via' else (B, A)
            return inpad(V['x'], V['y'], P, 0) or inpad(V['x'], V['y'], P, 1)
        return False
    bynet = {}
    for i, it in enumerate(items):
        bynet.setdefault(it[0], []).append(i)
    edges = []
    for net, idx in bynet.items():
        for i in idx:
            for j in idx:
                if i < j and f(i) != f(j) and touch(items[i], items[j]):
                    par[f(i)] = f(j)
        cl = {}
        for i in idx:
            if items[i][1] == 'pad':
                cl.setdefault(f(i), []).append(items[i][2])
        groups = list(cl.values())
        done = [groups[0]] if groups else []
        rest = groups[1:]
        while rest:
            best = None
            for g in done:
                for k, h in enumerate(rest):
                    for p in g:
                        for q in h:
                            dd = math.hypot(p['x'] - q['x'], p['y'] - q['y'])
                            if best is None or dd < best[0]:
                                best = (dd, k, p, q)
            _, k, p, q = best
            edges.append(dict(net=net, x1=p['x'], y1=p['y'], x2=q['x'], y2=q['y']))
            done.append(rest.pop(k))
    return edges


d['rats'] = unrouted(d)
print('unrouted connections:', len(d['rats']), sorted({r['net'] for r in d['rats']}))
win = [float(v) for v in sys.argv[3:7]] if len(sys.argv) > 6 else [99.5, 83.5, 139.8, 143.9]
fig, ax = plt.subplots(figsize=((win[2] - win[0]) * 0.33, (win[3] - win[1]) * 0.33), dpi=90)
ax.set_xlim(win[0], win[2]); ax.set_ylim(win[3], win[1]); ax.set_aspect('equal')
ax.add_patch(Rectangle((100, 84), 39.24, 59.42, fill=False, ec='k', lw=1))
for (x0, y0, x1, y1) in island.slot_rects():
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, color='#bbb'))
for f in d['fps']:
    x0, y0, x1, y1 = f['crt']
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec='#e0a0e0', lw=0.5))
    ax.text(f['x'], f['y'], f['ref'], fontsize=6, color='purple', ha='center', va='center', alpha=0.7)
nets = sorted({p['net'] for p in d['pads'] if p['net']})
cmap = plt.get_cmap('tab20')
col = {n: cmap(i % 20) for i, n in enumerate(nets)}
for t in d['tracks']:
    ax.plot([t['x1'], t['x2']], [t['y1'], t['y2']], color=col.get(t['net'], 'k'), lw=t['w'] * 20 * 0.55,
            solid_capstyle='round', alpha=0.9 if t['layer'] == 0 else 0.45, ls='-' if t['layer'] == 0 else (0, (2, 1)))
for p in d['pads']:
    c = 'w' if p['npth'] else col.get(p['net'], '#888')
    if p['circle'] or p['npth']:
        r = (p['box'][2] - p['box'][0]) / 2
        ax.add_patch(Circle((p['x'], p['y']), r, fc=c, ec='k', lw=0.4))
    else:
        x0, y0, x1, y1 = p['box']
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=c, ec='k', lw=0.4))
    if p['num'] and not p['npth']:
        ax.text(p['x'], p['y'], f"{p['num']}\n{p['net'][:7]}", fontsize=3.2, ha='center', va='center')
for v in d['vias']:
    ax.add_patch(Circle((v['x'], v['y']), v['d'] / 2, fc=col.get(v['net'], 'k'), ec='k', lw=0.6))
for r in d['rats']:
    ax.plot([r['x1'], r['x2']], [r['y1'], r['y2']], color='r', lw=0.4, ls=':')
ax.grid(True, lw=0.2); ax.set_xticks(range(int(win[0]), int(win[2]) + 1)); ax.set_yticks(range(int(win[1]), int(win[3]) + 1))
ax.tick_params(labelsize=5)
plt.savefig(sys.argv[2], bbox_inches='tight')
