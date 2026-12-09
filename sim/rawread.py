"""Read LTspice binary .raw (uncompressed or as written; tolerates partial files). Usage as module: read(path)->(names, dict of arrays)"""
import numpy as np, sys
def read(path):
    d = open(path, 'rb').read()
    key = 'Binary:\n'.encode('utf-16le'); i = d.find(key)
    h = d[:i].decode('utf-16le'); body = d[i+len(key):]
    lines = h.split('\n'); nv = int([l for l in lines if l.startswith('No. Variables')][0].split(':')[1])
    vi = lines.index('Variables:'); names = [lines[vi+1+k].split('\t')[2] for k in range(nv)]
    flags = [l for l in lines if l.startswith('Flags')][0]
    if 'complex' in flags:
        rec = nv*16; n = len(body)//rec
        a = np.frombuffer(body[:n*rec], dtype='<c16').reshape(n, nv)
    elif 'double' in flags:
        rec = nv*8; n = len(body)//rec; a = np.frombuffer(body[:n*rec], dtype='<f8').reshape(n, nv)
    else:
        dt = np.dtype([('t', '<f8')] + [('v%d' % k, '<f4') for k in range(1, nv)])
        n = len(body)//dt.itemsize; r = np.frombuffer(body[:n*dt.itemsize], dtype=dt)
        a = np.column_stack([np.abs(r['t'])] + [r['v%d' % k].astype(float) for k in range(1, nv)])
    return names, {nm: a[:, k] for k, nm in enumerate(names)}
if __name__ == '__main__':
    names, v = read(sys.argv[1]); t = v[names[0]]
    print('points', len(t), 'last', t[-1])
    for nm in sys.argv[2:]: print(nm, v[nm][-1])
