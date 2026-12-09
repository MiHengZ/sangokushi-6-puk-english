"""message.s6 block parser / renderer / rebuilder (lossless).

Block layout (little-endian u16 offsets, relative to block start):
  [main table: n u16]  [optional pad bytes]  [entries...]
  Entry 0 is sometimes a nested pointer table addressing a second run of
  entries placed after the main entries.

Entry script grammar (as far as needed for text):
  01 22 <text>   start a text run; text = Shift-JIS / ASCII / half-width kana,
                 ends at the first byte < 0x20
  0A 01 22       line break inside a message (rendered as a real newline)
  anything else  control bytes, rendered as {xx xx ...}
"""
import struct

def u16(b, o): return struct.unpack_from('<H', b, o)[0]

def parse_block(b):
    n = u16(b, 0) // 2
    top = [u16(b, 2 * i) for i in range(n)]
    nested = None
    if n > 1:
        s, e = top[0], top[1]
        if (e - s) % 2 == 0 and e > s:
            vals = [u16(b, s + 2 * j) for j in range((e - s) // 2)]
            if (all(max(top) <= v <= len(b) for v in vals)
                    and all(vals[i] <= vals[i + 1] for i in range(len(vals) - 1))):
                nested = vals
    targets = sorted(set(top[1:] if nested else top) | set(nested or []))
    ends = {t: (targets[i + 1] if i + 1 < len(targets) else len(b)) for i, t in enumerate(targets)}
    first = min(top) if not nested else top[0]
    blk = {'n': n, 'top': top, 'nested': nested, 'pad': b[2 * n:first],
           'entries': {t: b[t:ends[t]] for t in targets}}
    return blk

def entry_list(blk):
    """Ordered (key, bytes) list. key = ('m', i) main or ('s', j) nested."""
    out = []
    for i, t in enumerate(blk['top']):
        if blk['nested'] and i == 0: continue
        out.append((('m', i), t))
    for j, t in enumerate(blk['nested'] or []):
        out.append((('s', j), t))
    return out

def rebuild_block(blk, new_entries):
    """new_entries: dict original_offset -> bytes. Order preserved by original offset."""
    n = blk['n']
    order = sorted(blk['entries'])
    head = 2 * n + len(blk['pad'])
    nested_len = 2 * len(blk['nested']) if blk['nested'] else 0
    pos = head + nested_len
    newoff = {}
    body = bytearray()
    for t in order:
        newoff[t] = pos + len(body)
        body += new_entries.get(t, blk['entries'][t])
    total = pos + len(body)
    if total > 0xFFFF: raise ValueError('block exceeds 64 KiB (%d)' % total)
    top = [newoff.get(t, 0) for t in blk['top']]
    nested = b''
    if blk['nested']:
        top[0] = head
        nested = struct.pack('<%dH' % len(blk['nested']), *[newoff[t] for t in blk['nested']])
    return struct.pack('<%dH' % n, *top) + blk['pad'] + nested + bytes(body)

# ---------- script <-> editable text ----------
def _is_lead(c): return 0x81 <= c <= 0x9F or 0xE0 <= c <= 0xFC

def _dec(t):
    """decode a text run; bytes that are not valid cp932 become {xx} tags"""
    res = []; k = 0
    while k < len(t):
        w = 2 if (_is_lead(t[k]) and k + 1 < len(t)) else 1
        try:
            ch = t[k:k + w].decode('cp932')
            if ch in '{}': raise ValueError
            res.append('{G:%04X}' % ord(ch) if 0xE000 <= ord(ch) <= 0xF8FF else ch)
        except (UnicodeDecodeError, ValueError):
            res.append('{' + ' '.join('%02X' % x for x in t[k:k + w]) + '}')
        k += w
    return ''.join(res)

def _scan_text(e, i):
    j = i; n = len(e)
    while j < n and e[j] >= 0x20:
        j += 2 if (_is_lead(e[j]) and j + 1 < n) else 1
    return j

def render(e):
    """{T}=01 22 run start, \\n=0A 01 22, {n}=0A followed directly by text,
    {K}/{H}=1B 4B / 1B 48 (katakana / hiragana mode, text follows directly)."""
    out = []; i = 0; n = len(e); ctrl = []
    def flush():
        if ctrl: out.append('{' + ' '.join('%02X' % x for x in ctrl) + '}'); ctrl.clear()
    start = True
    while i < n:
        c = e[i]
        if c == 0x01 and i + 1 < n and e[i + 1] == 0x22:
            prev_nl = i > 0 and e[i - 1] == 0x0A and ctrl and ctrl[-1] == 0x0A
            if prev_nl:
                ctrl.pop(); flush(); out.append('\n')
            elif start and not out and not ctrl:
                pass
            else:
                flush(); out.append('{T}')
            i += 2; j = _scan_text(e, i); out.append(_dec(e[i:j])); i = j
        elif c == 0x1B and i + 1 < n and e[i + 1] in (0x4B, 0x48):
            flush(); out.append('{K}' if e[i + 1] == 0x4B else '{H}')
            i += 2; j = _scan_text(e, i); out.append(_dec(e[i:j])); i = j
        elif c == 0x0A and i + 1 < n and e[i + 1] >= 0x20 and _textish(e, i + 1):
            flush(); out.append('{n}')
            i += 1; j = _scan_text(e, i); out.append(_dec(e[i:j])); i = j
        else:
            ctrl.append(c); i += 1
        start = False
    flush()
    s = ''.join(out)
    if not e.startswith(b'\x01"'): s = '{NT}' + s
    return s

def _textish(e, i):
    """text directly after 0A: require a Shift-JIS lead byte or half-width kana"""
    c = e[i]
    return _is_lead(c) or 0xA1 <= c <= 0xDF

def parse(s):
    out = bytearray(); i = 0
    if s.startswith('{NT}'): s = s[4:]
    else: out += b'\x01"'
    while i < len(s):
        c = s[i]
        if c == '\n': out += b'\x0a\x01"'; i += 1
        elif c == '{':
            j = s.index('}', i); tok = s[i + 1:j]
            if tok == 'T': out += b'\x01"'
            elif tok == 'K': out += b'\x1bK'
            elif tok == 'H': out += b'\x1bH'
            elif tok == 'n': out += b'\n'
            elif tok.startswith('G:'): out += chr(int(tok[2:], 16)).encode('cp932')
            else: out += bytes(int(x, 16) for x in tok.split())
            i = j + 1
        else:
            j = i
            while j < len(s) and s[j] not in '{\n': j += 1
            out += s[i:j].encode('cp932'); i = j
    return bytes(out)
