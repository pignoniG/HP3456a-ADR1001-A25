"""acloop.py raw nsteps -> loop gain T=-V(eao_raw)/V(ea_out): crossover, PM, GM per step"""
import sys, os; sys.path.insert(0, os.path.dirname(__file__)); import rawread, numpy as np
n, v = rawread.read(sys.argv[1]); f = v['frequency'].real; ns = int(sys.argv[2]); L = len(f)//ns
lab = sys.argv[3].split(',') if len(sys.argv) > 3 else [str(i) for i in range(ns)]
for s in range(ns):
    sl = slice(s*L, (s+1)*L); T = -v['V(eao_raw)'][sl]/v['V(ea_out)'][sl]; ff = f[sl]
    m = np.abs(T); ph = np.unwrap(np.angle(T))*180/np.pi
    i = np.where((m[:-1] >= 1) & (m[1:] < 1))[0]
    if len(i): k = i[0]; fc = ff[k]; pm = 180 + ph[k] % 360 - 360 if False else (ph[k] + 180) % 360
    else: fc, pm = float('nan'), float('nan')
    j = np.where(np.diff(np.sign(((ph + 180) % 360) - 180)) != 0)[0]
    print('%-8s |T| at 10Hz %.3g  fc %.4g Hz  PM %.1f deg  |T|(1kHz) %.3g' % (lab[s], m[0], fc, pm, m[np.searchsorted(ff, 1e3)]))
