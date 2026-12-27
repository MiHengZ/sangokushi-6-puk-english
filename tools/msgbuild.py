"""Build a translated message file from message.s6 + tr/msg_*.tsv.

usage: msgbuild.py SRC_message.s6 OUT_file tr/msg_b12.tsv tr/msg_b61.tsv tr/msg/*.tsv
Translations use msgtool.render tags. Plain spaces in English text are turned
into line breaks (0A 01 22) so that no line is wider than the block's width.
"""
import sys, os, re
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tr'))
import struct
import ls11, msgtool, tsvload, msgexport
from fontmetrics import GdiFont

ROOT = os.path.join(os.path.dirname(__file__), '..')
FONT = GdiFont(os.path.join(ROOT, 'fonts', 'tahoma.ttf'), 8)
TEXT_FONT = FONT
# encyclopedias (blocks 61, 62): VO text drawn in Tahoma 13 px regular (patches.ENCYC_FONT), centred in a 324x116 box
ENCYC_FONT = GdiFont(os.path.join(ROOT, 'fonts', 'tahoma.ttf'), 9.75)
ENCYC_BLOCKS = (61, 62)

# usable line width in pixels per block (Japanese max line = chars * 12 px)
WIDTH = {7: 9999, 8: 9999, 9: 9999, 10: 9999, 11: 9999, 12: 300, 13: 168, 14: 180, 15: 192, 16: 180, 18: 192, 19: 192, 20: 180, 21: 168, 22: 180, 23: 192, 24: 192, 25: 192, 29: 192, 32: 192, 40: 180, 41: 180, 42: 180, 45: 180, 46: 9999, 48: 192, 50: 168, 51: 180, 54: 192, 56: 180, 61: 300, 62: 300}   # px per block; 9999 = never wrapped; other blocks 200

def normalize(en):
    """make the run structure valid: text after a control tag needs {T}; leading {NT} as needed"""
    toks = re.findall(r'\{[^}]*\}|\n|[^{\n]+', en)
    if toks and toks[0] == '{NT}': toks = toks[1:]
    out = []; prev = None
    for t in toks:
        is_text = not t.startswith('{') and t != '\n'
        if t.startswith('{G:'): is_text = True
        if is_text and prev is not None and prev.startswith('{') and not prev.startswith('{G:') \
                and prev not in ('{T}', '{K}', '{H}', '{n}'):
            out.append('{T}')
        out.append(t); prev = t
    s = ''.join(out)
    if toks and toks[0].startswith('{') and not toks[0].startswith('{G:') and toks[0] != '{T}':
        s = '{NT}' + s
    if s.startswith('{T}'): s = s[3:]
    return s
VAR_W = 70          # estimated width of a {02 ..} variable (names)
PCT_W = 24          # %d

TAG = re.compile(r'\{[^}]*\}|%d|%s|\n|.', re.S)

def tok_width(t):
    if t.startswith('{02'): return VAR_W
    if re.match(r'\{@[0-9A-F]{2}:(?!00)[0-9A-F]{2}\}', t): return VAR_W   # kept insert (name/term)
    if t in ('%d', '%s'): return PCT_W
    if t.startswith('{') or t == '\n': return 0
    return FONT.adv(t)

def line_widths(s):
    return [sum(tok_width(t) for t in TAG.findall(l)) for l in s.split('\n')]

def wrap(s, width):
    """Turn spaces into '\n' so every line fits in width px. Returns (s, lines, widest)."""
    out = []; line_w = 0; last_space = None
    for t in TAG.findall(s):
        if t == '\n' or re.match(r'\{05 05 0[45]', t) or t in ('{NL}', '{0A}'):
            out.append(t); line_w = 0; last_space = None; continue
        w = tok_width(t)
        if line_w + w > width and last_space is not None:
            seg = out[last_space + 1:]
            out[last_space] = '\n'; last_space = None
            line_w = sum(tok_width(x) for x in seg)
        if t == ' ': last_space = len(out)
        out.append(t); line_w += w
    r = ''.join(out); lw = line_widths(r)
    return r, len(lw), max(lw)

BIO_BLOCKS = range(1, 7)        # officer biographies: shown only in the Officer Biography panel (dialog 305)
BIO_WIDTH, BIO_LINES = 354, 4   # px, lines: just enough for the longest one (MSG-003-001). Text box: dialog 305 in tr/dialog_layouts.tsv

def wrap_even(s, width):
    """Fewest lines possible, then the most even ones; a very short last line is avoided. Returns (s, lines, widest)."""
    text, tail = re.match(r'(.*?)((?:\{[^}]*\})*)$', s.replace('\n', ' '), re.S).groups()
    words = text.split(' '); W = [sum(tok_width(t) for t in TAG.findall(w)) for w in words]; sp = tok_width(' ')
    n = len(words); best = [(0, 0, 0)] + [None] * n         # (lines, raggedness, start of the last line)
    for j in range(1, n + 1):
        w = -sp
        for i in range(j - 1, -1, -1):
            w += W[i] + sp
            if w > width and i < j - 1: break
            lines, cost, _ = best[i]
            slack = max(0, width * 0.4 - w) * 2 if j == n else width - w
            c = (lines + 1, cost + slack ** 2, i)
            if best[j] is None or c < best[j]: best[j] = c
    out = []; j = n
    while j: i = best[j][2]; out.insert(0, ' '.join(words[i:j])); j = i
    r = '\n'.join(out) + tail
    return r, len(out), max(line_widths('\n'.join(out)))

def ctrl_tags(s):
    return [t for t in re.findall(r'\{[^}]*\}', s)
            if t not in ('{T}', '{NT}', '{K}', '{H}', '{n}') and not t.startswith('{G:')]

def structure(s):
    b = ' '.join(t[1:-1] for t in re.findall(r'\{[^}]*\}', s))
    return (b.count('05 05 05'), b.count('05 05 04'), sorted(re.findall(r'\{02 [0-9A-F]{2} [0-9A-F]{2}\}', s)))

def ctrl_bytes(s):
    from collections import Counter
    return Counter(b for t in ctrl_tags(s) for b in t[1:-1].split())

def load(tsvs):
    """rows: MSG-bbb-nnn (block, entry number from 1) <tab> text <tab> width. Width: empty = the block's default, a number = px,
    'fixed' = the line breaks in the text are final. \\n is a line break, {..} are msgtool control tags."""
    out = {}
    for fn in tsvs:
        for l in open(fn, encoding='utf-8'):
            p = l.rstrip('\n').split('\t')
            if len(p) < 2 or not p[0].startswith('MSG-'): continue
            _, b, e = p[0].split('-'); e = int(e)
            assert e not in out.setdefault(int(b), {}), 'duplicate ' + p[0]
            out[int(b)][e] = (p[0], tsvload.unesc(p[1]), p[2] if len(p) > 2 else '')
    return out

def layout(bi, en, width, blockdefault):
    """final text of an entry (normalised and wrapped)"""
    global FONT
    FONT = ENCYC_FONT if bi in ENCYC_BLOCKS else TEXT_FONT
    if width == 'fixed': return en, en.count('\n') + 1, max(line_widths(en))
    en = normalize(en); w = int(width) if width else blockdefault
    if bi in BIO_BLOCKS:
        r = wrap_even(en, int(width) if width else BIO_WIDTH)
        if r[1] > BIO_LINES: raise ValueError('biography too long (%d lines): %s' % (r[1], en))
        return r
    if bi in ENCYC_BLOCKS:      # encyclopedias: name line stays as is, description wrapped
        head, _, body = en.partition('\n')
        body, lines, widest = wrap(body, w)
        return head + '\n' + body, lines, widest
    return wrap(en, w)

def build(src, dst, tsvs, report=None):
    dic, blocks = ls11.unpack(src)
    byblock = load(tsvs)
    rep = []; warn = []
    for bi, items in sorted(byblock.items()):
        blk = msgtool.parse_block(blocks[bi])
        keyoff = dict(msgtool.entry_list(blk))
        new = {}
        for key, (mid, en, width) in items.items():
            t = keyoff[key]
            jp = msgtool.render(blk['entries'][t])
            en = msgexport.expand(en, jp)
            sj, se = structure(jp), structure(en)
            if sj[:2] != se[:2]:
                raise ValueError('%s: branch structure differs %s vs %s\n EN %s' % (mid, sj[:2], se[:2], en))
            if re.findall(r'%[a-z]', jp) != re.findall(r'%[a-z]', en):
                raise ValueError('%s: printf args differ %s vs %s' % (mid, re.findall(r'%[a-z]', jp), re.findall(r'%[a-z]', en)))
            if set(sj[2]) - set(se[2]): warn.append('%s: variables dropped %s' % (mid, sorted(set(sj[2]) - set(se[2]))))
            en2, lines, widest = layout(bi, en, width, WIDTH.get(bi, 200))
            try:
                raw = en2.encode('cp932')
            except UnicodeEncodeError as ex:
                raise ValueError('%s: non-cp932 char %r' % (mid, en2[ex.start]))
            new[t] = msgtool.parse(en2)
            rep.append((mid, lines, widest, en2))
        blocks[bi] = msgtool.rebuild_block(blk, new)
    # engine limits (0x57CBE0): block 0 is kept at buffer+0 and its size 0x359D is hardcoded;
    # the current block is decompressed to buffer+0x359D without a bounds check (buffer size: patches.MSG_BUFFER)
    import patches
    assert len(blocks[0]) == 0x359D, 'block 0 size changed'
    for bi, b in enumerate(blocks):
        assert len(b) <= patches.MSG_BUFFER - 0x359D, 'block %d too large (%d bytes)' % (bi, len(b))
    for mid, _, _, s in rep:               # inserts may only come from block 0 or the same block
        b = int(mid.split('-')[1])
        for lo, hi in re.findall(r'\{@([0-9A-F]{2}):([0-9A-F]{2})\}', s):
            i = int(hi, 16) * 256 + int(lo, 16)
            assert i < 1000 or i // 1000 == b, '%s: insert from another block (%d)' % (mid, i)
    # untranslated blocks keep the original compressed bytes
    orig = open(src, 'rb').read(); _, ents = ls11.parse(orig)
    enc = [orig[o:o + c] if bi not in byblock else ls11.encode_block(blocks[bi], dic)
           for bi, (c, u, o) in enumerate(ents)]
    head = 16 + 256 + 12 * len(blocks) + 4
    data = bytearray(orig[:16 + 256]); off = head; tab = bytearray()
    for e, b in zip(enc, blocks):
        tab += struct.pack('>III', len(e), len(b), off); off += len(e)
    data += tab + b'\0' * 4 + b''.join(enc); data = bytes(data)
    open(dst, 'wb').write(data)
    # verify
    open('/tmp/_msgcheck', 'wb').write(data)
    d2, b2 = ls11.unpack('/tmp/_msgcheck')
    assert b2 == blocks, 'LS11 round trip failed'
    for w in warn: print('  warning:', w)
    if report:
        with open(report, 'w', encoding='utf-8') as f:
            f.write('id\tlines\twidest_px\ttext\n')
            for mid, l, w, s in rep:
                f.write('%s\t%d\t%d\t%s\n' % (mid, l, w, s.replace('\n', '\\n')))
    return rep

if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    rep = build(src, dst, sys.argv[3:], report=os.path.join(ROOT, 'out', 'msg_wrap_report.tsv'))
    print('translated %d entries -> %s (%d bytes)' % (len(rep), dst, os.path.getsize(dst)))
