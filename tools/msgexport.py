"""Export message blocks for translation.

Rendered text (msgtool tags) where every control tag longer than 14 chars is replaced
by {#n} (n = 1-based index among such tags in that entry).  Translations may reuse
{#n}; msgbuild expands them from the Japanese entry.
"""
import sys, os, re
sys.path.insert(0, os.path.dirname(__file__))
import ls11, msgtool

LONG = 14
TAG = re.compile(r'\{[^}]*\}')

def long_tags(r):
    return [t for t in TAG.findall(r) if len(t) > LONG and not t.startswith('{G:')]

def compact(r):
    lt = long_tags(r); k = [0]
    def sub(m):
        t = m.group(0)
        if len(t) > LONG and not t.startswith('{G:'):
            k[0] += 1
            return '{#%d%s}' % (k[0], '*' if re.search(r'02 [0-9A-F]{2} (6[0-9A-F]|BF)\}$', t) else '')
        return t
    return TAG.sub(sub, r)

def expand(en, jp_render):
    lt = long_tags(jp_render)
    return re.sub(r'\{#(\d+)\*?\}', lambda m: lt[int(m.group(1)) - 1], en)

def entries(blocks, bi):
    blk = msgtool.parse_block(blocks[bi])
    for k, t in msgtool.entry_list(blk):
        yield 'MSG-%03d-%03d' % (bi, k), msgtool.render(blk['entries'][t])

if __name__ == '__main__':
    src = sys.argv[1]; dic, blocks = ls11.unpack(src)
    for bi in map(int, sys.argv[2:]):
        for mid, r in entries(blocks, bi):
            print(mid + '\t' + compact(r).replace('\n', '\\n'))
