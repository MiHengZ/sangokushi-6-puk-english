import re
def unesc(s):
    s = s.replace('\\n', '\n')
    return re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), s)
def load(*fns):
    m = {}
    for fn in fns:
        for l in open(fn, encoding='utf-8'):
            p = l.rstrip('\n').split('\t')
            if len(p) >= 2: m[unesc(p[0])] = unesc(p[1])
    return m
