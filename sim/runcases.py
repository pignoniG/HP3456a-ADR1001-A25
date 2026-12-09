"""runcases.py template.cir name:'k=v k=v' ... -> runs each in parallel (Windows LTspice via run.sh), prints .meas results"""
import sys, subprocess, re, concurrent.futures as cf, os
tpl = open(sys.argv[1]).read(); base = os.path.splitext(sys.argv[1])[0]
def one(arg):
    name, kv = arg.split(':', 1)
    p = dict(x.split('=') for x in kv.split())
    s = tpl
    for k, v in p.items():
        s, n = re.subn(r'(\.param[^\n]*\b%s=)\S+' % k, r'\g<1>%s' % v, s)
        if not n: s = s.replace('.include', '.param %s=%s\n.include' % (k, v), 1)
    f = '%s_%s.cir' % (base, name); open(f, 'w').write(s)
    out = subprocess.run(['./run.sh', f], capture_output=True, text=True).stdout
    m = re.findall(r'^(\w+): .*?=\s*([-0-9.e+]+)', out, re.M)
    err = [l for l in out.splitlines() if 'rror' in l or 'not found' in l or 'expected' in l]
    return name, kv, m, err
with cf.ThreadPoolExecutor(6) as ex:
    for name, kv, m, err in ex.map(one, sys.argv[2:]):
        print('%-3s %-40s %s %s' % (name, kv, '  '.join('%s=%.4g' % (k, float(v)) for k, v in m), err[:2] if err else ''))
