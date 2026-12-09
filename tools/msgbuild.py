"""Build a translated message file from message.s6 + tr/msg_*.tsv.

usage: msgbuild.py SRC_message.s6 OUT_file [tsv ...]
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
WIDTH = {12: 300, 61: 300, 62: 300, 7: 9999, 8: 9999, 9: 9999, 10: 9999, 11: 9999}   # 7-11: one-line chronology rows, never wrap      # explicit overrides; other blocks: measured from the Japanese text
WIDTH_RANGES = [(52, 41, 105, 240), (58, 1, 100, 9999), (40, 1, 37, 255)]   # (block, first, last, px): ending narration lines

def jp_width(blk):
    """95th-percentile Japanese line length of a block, in px (12 px per character)"""
    L = []
    for _, t in msgtool.entry_list(blk):
        r = msgtool.render(blk['entries'][t])
        for line in re.split(r'\n|\{NL\}|\{0A\}|\{n\}|\{05 05 0[45][^}]*\}', r):
            n = len(re.sub(r'\{G:[^}]*\}', 'X', re.sub(r'\{(?!G:)[^}]*\}', '', line)))
            if n: L.append(n)
    L.sort()
    return 12 * L[int(len(L) * 0.95)] if L else DEFAULT_WIDTH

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
DEFAULT_WIDTH = 300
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

def ctrl_tags(s):
    return [t for t in re.findall(r'\{[^}]*\}', s)
            if t not in ('{T}', '{NT}', '{K}', '{H}', '{n}') and not t.startswith('{G:')]

def structure(s):
    b = ' '.join(t[1:-1] for t in re.findall(r'\{[^}]*\}', s))
    return (b.count('05 05 05'), b.count('05 05 04'), sorted(re.findall(r'\{02 [0-9A-F]{2} [0-9A-F]{2}\}', s)))

def ctrl_bytes(s):
    from collections import Counter
    return Counter(b for t in ctrl_tags(s) for b in t[1:-1].split())

def build(src, dst, tsvs, report=None):
    dic, blocks = ls11.unpack(src)
    tr = tsvload.load(*tsvs)
    tr = {k: v for k, v in tr.items() if k.startswith('MSG-')}
    byblock = {}
    for k, v in tr.items():
        _, b, e = k.split('-'); byblock.setdefault(int(b), {})[int(e)] = (k, v)
    rep = []; warn = []; widths = {}
    for bi, items in sorted(byblock.items()):
        blk = msgtool.parse_block(blocks[bi])
        keyoff = dict(msgtool.entry_list(blk))
        new = {}
        for key, (mid, en) in items.items():
            t = keyoff[key]
            jp = msgtool.render(blk['entries'][t])
            en = normalize(msgexport.expand(en, jp))
            sj, se = structure(jp), structure(en)
            if sj[:2] != se[:2]:
                raise ValueError('%s: branch structure differs %s vs %s\n EN %s' % (mid, sj[:2], se[:2], en))
            if re.findall(r'%[a-z]', jp) != re.findall(r'%[a-z]', en):
                raise ValueError('%s: printf args differ %s vs %s' % (mid, re.findall(r'%[a-z]', jp), re.findall(r'%[a-z]', en)))
            if set(sj[2]) - set(se[2]): warn.append('%s: variables dropped %s' % (mid, sorted(set(sj[2]) - set(se[2]))))
            width = WIDTH.get(bi) or min(200, widths.setdefault(bi, jp_width(blk)))
            for rb, r0, r1, rw in WIDTH_RANGES:
                if rb == bi and r0 <= key <= r1: width = rw
            global FONT
            FONT = ENCYC_FONT if bi in ENCYC_BLOCKS else TEXT_FONT
            if bi in ENCYC_BLOCKS:      # encyclopedias: name line stays as is, description wrapped
                head, _, body = en.partition('\n')
                body, lines, widest = wrap(body, width)
                en2 = head + '\n' + body
            else:
                en2, lines, widest = wrap(en, width)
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
