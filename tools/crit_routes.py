#!/usr/bin/env python3
"""Hand-placed critical routes (top layer) for the island; everything else is routed by hand in KiCad.
Writes JSON for pcbio.py apply (replaces all tracks/vias, refills the island planes)."""
import json, sys
T = 0.25
R = {  # net: [(width, [points...]), ...]
    'Net-(U1-BUF_S)': [(T, [(105.9, 91.69), (109.6, 91.69), (109.6, 93.76), (111.4, 93.76)]),
                       (T, [(109.6, 93.76), (109.6, 94.83), (108.88, 95.55)])],
    'REFGND': [(T, [(105.9, 93.51), (105.92, 95.55)])],
    'Net-(U1-BUF_INP)': [(T, [(107.91, 98.0), (108.88, 98.97), (108.88, 100.5)])],
    'REF6P6': [(T, [(115.6, 92.1), (118.14, 92.1), (118.14, 91.6), (122.6, 91.6)])],
    'Net-(U1-TSET)': [(T, [(119.8, 93.76), (122.6, 93.76)]), (T, [(122.6, 93.51), (122.6, 95.14)])],
    'Net-(U1-ISET)': [(T, [(119.8, 96.3), (121.3, 96.3), (121.3, 97.9), (122.0, 98.6)])],
    'ZGND': [(T, [(113.06, 99.6), (113.7, 99.0), (114.33, 99.6)]),        # REF_GND pins 14/15 + star via
             (0.4, [(113.08, 101.4), (113.08, 102.5)])],                     # C2 to pin 14
    '-15V': [(0.4, [(115.6, 100.5), (115.6, 103.2), (115.4, 103.4), (115.4, 108.0)])],
    'Net-(U1-HTR_ILIM)': [(T, [(116.87, 100.5), (116.87, 102.5), (116.4, 102.97), (116.4, 108.0)])],
    '+15V': [(0.4, [(118.14, 100.5), (118.14, 102.5), (117.4, 103.24), (117.4, 108.0)])],
}
tracks = [dict(x1=a[0], y1=a[1], x2=b[0], y2=b[1], w=w, layer=0, net=n)
          for n, runs in R.items() for w, pts in runs for a, b in zip(pts, pts[1:])]
vias = [dict(x=113.70, y=99.00, d=0.7, drill=0.35, net='ZGND')]   # only tie of the In1/In2 island planes
json.dump(dict(tracks=tracks, vias=vias), open(sys.argv[1], 'w'))
