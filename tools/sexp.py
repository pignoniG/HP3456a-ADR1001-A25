"""Minimal S-expression reader/writer for KiCad files."""
import re

_tok = re.compile(r'\s*(\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+)', re.S)


class Sym(str):
    """Bare (unquoted) atom."""


class Raw(str):
    """Quoted string kept exactly as read (escapes untouched)."""


def parse(text):
    stack, cur = [], []
    for m in _tok.finditer(text):
        t = m.group(1)
        if t == '(':
            stack.append(cur)
            cur = []
        elif t == ')':
            done = cur
            cur = stack.pop()
            cur.append(done)
        elif t.startswith('"'):
            cur.append(Raw(t[1:-1]))
        else:
            cur.append(Sym(t))
    return cur[0]


def q(s):
    if isinstance(s, Raw):
        return '"' + s + '"'
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'


def dump(e, ind=0):
    if isinstance(e, list):
        if not e:
            return '()'
        flat = all(not isinstance(x, list) for x in e)
        if flat and len(e) < 12:
            return '(' + ' '.join(dump(x) for x in e) + ')'
        pad = '\t' * (ind + 1)
        head = dump(e[0])
        rest = []
        for x in e[1:]:
            if isinstance(x, list):
                rest.append('\n' + pad + dump(x, ind + 1))
            else:
                rest.append(' ' + dump(x))
        return '(' + head + ''.join(rest) + '\n' + '\t' * ind + ')'
    if isinstance(e, Sym):
        return str(e)
    if isinstance(e, bool):
        return 'yes' if e else 'no'
    if isinstance(e, (int, float)):
        v = round(float(e), 4)
        return str(int(v)) if v == int(v) else repr(v)
    return q(e)


def find(e, key):
    return [x for x in e if isinstance(x, list) and x and x[0] == key]


def find1(e, key):
    r = find(e, key)
    return r[0] if r else None
