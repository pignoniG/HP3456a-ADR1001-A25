import sys, subprocess, re, os, concurrent.futures as cf, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import rawread
tpl = open(sys.argv[1]).read(); base = os.path.splitext(sys.argv[1])[0]
def one(arg):
    name, kv = arg.split(':', 1); s = tpl
    for k, v in (x.split('=') for x in kv.split()):
        s, n = re.subn(r'(\.param[^\n]*\b%s=)\S+' % k, r'\g<1>%s' % v, s)
        if not n: s = s.replace('.include', '.param %s=%s\n.include' % (k, v), 1)
    if 'r11=' in kv and 'R11 EA_OUT Q501B' not in s: pass
    f = '%s_%s.cir' % (base, name); open(f, 'w').write(s)
    subprocess.run(['./run.sh', f], capture_output=True)
    n, v = rawread.read(f[:-4] + '.raw'); t = v['time']; y = v['V(m12va)'] - v['V(rg)']
    t0 = 0.30; i0 = np.searchsorted(t, t0 - 1e-5); x = y[i0:] - y[i0]; tt = t[i0:] - t0
    # peaks
    d = np.diff(np.sign(np.diff(x))); pk = np.where(d != 0)[0] + 1; pk = pk[(tt[pk] > 0) & (abs(x[pk]) > 1e-6)]
    a = abs(x[pk[:6]]) if len(pk) else [0]
    ratio = a[1] / a[0] if len(a) > 1 else 0
    f_ring = 1 / (2 * np.mean(np.diff(tt[pk[:6]]))) if len(pk) > 2 else 0
    ts = tt[np.where(abs(x) > 0.05 * abs(x).max())[0][-1]]
    return name, kv, abs(x).max() * 1e3, ratio, f_ring, ts * 1e6
with cf.ThreadPoolExecutor(6) as ex:
    for r in ex.map(one, sys.argv[2:]):
        print('%-4s %-28s pk %6.2f mV  2nd/1st %.2f  f_ring %6.0f Hz  settle(5%%) %6.0f us' % r)
