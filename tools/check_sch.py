#!/usr/bin/env python3
"""ERC + netlist comparison of 3456-ADR1001.kicad_sch against tools/netlist_rev01.txt.
Usage: python3 tools/check_sch.py"""
import os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse, find, find1  # noqa: E402

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
RENAME = {}
sch = os.path.join(PROJ, '3456-ADR1001.kicad_sch')
tmp = tempfile.mkdtemp()
q = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
subprocess.run([K, 'sch', 'export', 'netlist', '-o', f'{tmp}/n.net', sch], check=True, **q)
subprocess.run([K, 'sch', 'erc', '--severity-all', '-o', f'{tmp}/erc.rpt', sch], **q)
print(''.join(l for l in open(f'{tmp}/erc.rpt') if l.startswith('[') or l.startswith('    @') or 'violations' in l.lower()))
tree = parse(open(f'{tmp}/n.net').read())
got = {}
for net in find(find1(tree, 'nets'), 'net'):
    name = find1(net, 'name')[1].lstrip('/')
    nodes = {f"{find1(n, 'ref')[1]}.{find1(n, 'pin')[1]}" for n in find(net, 'node')}
    nodes = {n for n in nodes if not n.startswith('#')}
    if name.startswith('unconnected-') or name.startswith('Net-(') and len(nodes) < 2:
        if len(nodes) == 1:
            continue
    got[frozenset(nodes)] = name
want = {}
for line in open(os.path.join(PROJ, 'tools', 'netlist_rev01.txt')):
    name, *nodes = line.split()
    nodes = {n for n in nodes if not n.startswith('#')}
    if len(nodes) < 2:
        continue
    want[frozenset(nodes)] = RENAME.get(name, name)
ok = True
for nodes, name in want.items():
    if nodes not in got:
        ok = False
        print('MISSING', name, sorted(nodes))
        for g, gn in got.items():
            if g & nodes:
                print('   found in', gn, sorted(g))
for nodes, name in got.items():
    if len(nodes) > 1 and nodes not in want:
        ok = False
        print('EXTRA  ', name, sorted(nodes))
print('NETLIST MATCH' if ok else 'NETLIST DIFFERS')
