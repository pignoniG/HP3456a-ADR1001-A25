#!/usr/bin/env python3
"""System python: assembly drawing (top, bottom as seen from below, parts list) from tools/asmdump.py JSON and
the schematic netlist.   python3 tools/assembly.py asm.json netlist.net out.pdf"""
import json, math, os, re, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import Rectangle, Circle  # noqa: E402

d = json.load(open(sys.argv[1]))
net = open(sys.argv[2]).read()
spec = {}
for m in re.finditer(r'\(comp \(ref "([^"]+)"\)(.*?)\(sheetpath', net, re.S):
    s = re.search(r'\(field \(name "Spec"\) "([^"]*)"\)', m.group(2))
    spec[m.group(1)] = s.group(1) if s else ''


def arc_pts(x0, y0, xm, ym, x1, y1, n=24):
    dd = 2 * (x0 * (ym - y1) + xm * (y1 - y0) + x1 * (y0 - ym))
    cx = ((x0**2 + y0**2) * (ym - y1) + (xm**2 + ym**2) * (y1 - y0) + (x1**2 + y1**2) * (y0 - ym)) / dd
    cy = ((x0**2 + y0**2) * (x1 - xm) + (xm**2 + ym**2) * (x0 - x1) + (x1**2 + y1**2) * (xm - x0)) / dd
    r = math.hypot(x0 - cx, y0 - cy)
    a0, am, a1 = (math.atan2(y - cy, x - cx) for x, y in ((x0, y0), (xm, ym), (x1, y1)))
    def nrm(a):
        while a < a0: a += 2 * math.pi
        return a
    am, a1 = nrm(am), nrm(a1)
    if am > a1: a1 -= 2 * math.pi
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def view(pdf, bottom):
    fig, ax = plt.subplots(figsize=(8.27, 11.69))
    ax.set_aspect('equal'); ax.axis('off')
    sx = -1 if bottom else 1
    X = lambda x: sx * x
    for e in d['edges']:
        if e[0] == 'L':
            ax.plot([X(e[1]), X(e[3])], [e[2], e[4]], 'k-', lw=0.8)
        elif e[0] == 'A':
            p = arc_pts(*e[1:]); ax.plot([X(x) for x, y in p], [y for x, y in p], 'k-', lw=0.8)
        else:
            ax.add_patch(Circle((X(e[1]), e[2]), e[3], fill=False, lw=0.8))
    for f in d['fps']:
        mine = f['bot'] == bottom
        if f['ref'].startswith('COV'):
            continue
        if f['ref'].startswith('H'):
            for p in f['pads']:
                b = p['box']; ax.add_patch(Circle((X((b[0] + b[2]) / 2), (b[1] + b[3]) / 2), (b[2] - b[0]) / 2, fill=False, lw=0.5, ec='0.5'))
            continue
        for p in f['pads']:
            if not mine and not p['th']:
                continue
            b = p['box']
            col = '#c08000' if mine else '0.75'
            if p['circle']:
                ax.add_patch(Circle((X((b[0] + b[2]) / 2), (b[1] + b[3]) / 2), (b[2] - b[0]) / 2, fc=col, ec='none', alpha=0.6))
            else:
                x0, x1 = sorted((X(b[0]), X(b[2])))
                ax.add_patch(Rectangle((x0, b[1]), x1 - x0, b[3] - b[1], fc=col, ec='none', alpha=0.6))
            if mine and p['num'] == '1' and len(f['pads']) > 2 and not f['ref'].startswith('J'):
                ax.plot(X((b[0] + b[2]) / 2), (b[1] + b[3]) / 2, 'r.', ms=3)
        if not mine:
            continue
        c = f['crt']
        x0, x1 = sorted((X(c[0]), X(c[2])))
        ax.add_patch(Rectangle((x0, c[1]), x1 - x0, c[3] - c[1], fill=False, lw=0.6, ec='#1060c0'))
        w, h = c[2] - c[0], c[3] - c[1]
        rot = 90 if h > w * 1.3 else 0
        fs = 5.5 if min(w, h) < 3 else 7
        ax.text(X(f['x']), f['y'], f"{f['ref']}\n{f['value']}", ha='center', va='center', rotation=rot, fontsize=fs,
                color='#002060', fontweight='bold', linespacing=0.95)
    ax.invert_yaxis()
    ax.set_title(('BOTTOM side (seen from below, mirrored)' if bottom else 'TOP side') +
                 '  -  3456-ADR1001 rev 0.7 assembly\nred dot = pin 1;  grey = through-hole pads of the other side',
                 fontsize=9)
    pdf.savefig(fig)
    if os.environ.get('ASM_PNG'): fig.savefig(os.environ['ASM_PNG'] + ('_bot' if bottom else '_top') + '.png', dpi=110)
    plt.close(fig)


def bom(pdf):
    rows = []
    for f in sorted(d['fps'], key=lambda f: (f['ref'][0], int(re.sub(r'\D', '', f['ref']) or 0))):
        if f['ref'].startswith(('H', 'COV')):
            continue
        rows.append([f['ref'], f['value'], f['fp'][:26], 'bottom' if f['bot'] else 'top', spec.get(f['ref'], '')[:95]])
    fig, ax = plt.subplots(figsize=(11.69, 8.27)); ax.axis('off')
    t = ax.table(cellText=rows, colLabels=['Ref', 'Value', 'Footprint', 'Side', 'Note'], loc='upper center',
                 colWidths=[0.05, 0.07, 0.17, 0.05, 0.66], cellLoc='left')
    t.auto_set_font_size(False); t.set_fontsize(6.5); t.scale(1, 0.94)
    ax.set_title('Parts list and assembly notes - 3456-ADR1001 rev 0.7', fontsize=10)
    notes = ('Assembly: reflow the top side with U1 (ADR1001) in one go and only once (output shifts ~80 ppm per reflow), bottom side still bare. '
             'Then hand-solder the BOTTOM side: C5, C6 (island, under U1), C11, C12, R8, D3 (band to REFGND). U3 last: OUT is the square pad, IN is next to C15, flat side to the board edge, trim the leads to 2 mm.\n'
             'Not fitted: C3, C9, R3, R4.  Wash the island thoroughly (no flux residue between FB / BUF_INP / REF6P6 pads).  '
             'Vias in pads (not U1): use extra solder.')
    fig.text(0.05, 0.03, notes, fontsize=7, wrap=True)
    pdf.savefig(fig)
    if os.environ.get('ASM_PNG'): fig.savefig(os.environ['ASM_PNG'] + '_bom.png', dpi=90)
    plt.close(fig)


with PdfPages(sys.argv[3]) as pdf:
    view(pdf, False)
    view(pdf, True)
    bom(pdf)
print('wrote', sys.argv[3])
