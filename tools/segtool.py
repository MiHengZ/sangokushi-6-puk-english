"""Segment helper for translating message entries with branch structure.

  dump  BLOCK LO HI            print entries as  n|seg0|seg1...  (Japanese, cleaned) with structure shown
  build BLOCK FILE [FILE...]   read  n|en0|en1...  lines and (re)write tr/msg/bNNN.tsv, keeping the original
                               structure tags ({#n}, {#n*}, {05 05 05}) and trailing {NL} of each segment.

Text segments are the pieces between structure tags. English drops block-0 speech inserts ({@xx}),
katakana mode codes ({K}{H}), run markers ({T}{NT}) and line breaks (\\n {n} {0A}); msgbuild re-wraps.
Kept inserts ({@lo:hi}) and name variables ({02 xx 65}) are written in the English where wanted.
"""
import re, sys, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
STRUCT = r'(\{#\d+\*?\}|\{05 05 05\})'

def load_jp(b):
    out = {}
    for l in open(os.path.join(ROOT, 'work', 'exp', 'b%d.tsv' % b), encoding='utf-8'):
        if l.startswith('MSG'):
            k, v = l.rstrip('\n').split('\t'); out[int(k[-3:])] = (k, v)
    return out

def parts(v):
    v = re.sub(r'\{05 05 05\}$', '', v).replace('{NT}', '')
    return re.split(STRUCT, v)

def clean(t):
    t = re.sub(r'\{(T|NL|0A|n|K|H)\}', '', t)
    t = re.sub(r'\{@[0-9A-F]{2}\}', '', t)
    return t.replace('\\n', '')

def dump(b, lo, hi):
    for n, (k, v) in sorted(load_jp(b).items()):
        if lo <= n <= hi:
            p = parts(v)
            print(n, ' '.join(x if i % 2 else '«' + clean(x) + '»' for i, x in enumerate(p)))

def build(b, files):
    jp = load_jp(b)
    path = os.path.join(ROOT, 'tr', 'msg', 'b%03d.tsv' % b)
    have = {}
    if os.path.exists(path):
        for l in open(path, encoding='utf-8'):
            if l.startswith('MSG'):
                k, v = l.rstrip('\n').split('\t'); have[int(k[-3:])] = v
    err = 0
    for f in files:
        for l in open(f, encoding='utf-8'):
            l = l.rstrip('\n')
            if not l or l.startswith('#'): continue
            p = l.split('|'); n = int(p[0]); en = p[1:]
            k, v = jp[n]; jp_parts = parts(v); texts = jp_parts[0::2]
            if len(en) == 1 and len(texts) > 1 and not en[0]: en = [''] * len(texts)
            if len(texts) != len(en):
                print('segment count', n, len(texts), len(en)); err += 1; continue
            s = ''
            for i, x in enumerate(jp_parts):
                if i % 2: s += x
                else:
                    e = en[i // 2]
                    if x.endswith('{NL}') and not e.endswith('{NL}'): e += '{NL}'
                    s += e
            have[n] = s + '{05 05 05}'
    with open(path, 'w', encoding='utf-8') as o:
        o.write('# block %d\n' % b)
        for n in sorted(have): o.write('MSG-%03d-%03d\t%s\n' % (b, n, have[n]))
    missing = [n for n in jp if n not in have]
    print('block %d: %d/%d entries, %d errors, missing %s' % (b, len(have), len(jp), err,
          (missing[:20], len(missing)) if missing else 0))

if __name__ == '__main__':
    if sys.argv[1] == 'dump': dump(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
    else: build(int(sys.argv[2]), sys.argv[3:])
