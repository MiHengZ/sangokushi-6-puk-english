"""Full PE resource rebuilder: parse the resource tree, edit dialogs / menus / string tables
with text of any length, and write a new resource section at the end of the EXE."""
import struct

# ---------------------------------------------------------------- PE helpers
def pe_headers(d):
    p = struct.unpack_from('<I', d, 0x3C)[0]; opt = p + 24
    nsec = struct.unpack_from('<H', d, p + 6)[0]
    sec0 = opt + struct.unpack_from('<H', d, p + 20)[0]
    return p, opt, nsec, sec0

def sections(d):
    p, opt, nsec, sec0 = pe_headers(d); out = []
    for i in range(nsec):
        s = sec0 + 40 * i
        n = d[s:s + 8].rstrip(b'\0').decode(); vs, va, rs, ra = struct.unpack_from('<IIII', d, s + 8)
        out.append(dict(name=n, vsize=vs, rva=va, rsize=rs, raw=ra, hdr=s))
    return out

def add_section(d, name, data, chars=0x40000040):
    """append a section (file & section alignment 0x1000); returns its RVA"""
    p, opt, nsec, sec0 = pe_headers(d)
    secs = sections(d); last = max(secs, key=lambda s: s['rva'])
    rva = (last['rva'] + max(last['vsize'], last['rsize']) + 0xFFF) & ~0xFFF
    # drop certificate if present (it sits at end of file and would be invalid anyway)
    cva, csz = struct.unpack_from('<II', d, opt + 96 + 8 * 4)
    if cva:
        del d[cva:]; struct.pack_into('<II', d, opt + 96 + 8 * 4, 0, 0)
    raw = (len(d) + 0xFFF) & ~0xFFF
    d += b'\0' * (raw - len(d))
    size = (len(data) + 0xFFF) & ~0xFFF
    hdr = sec0 + 40 * nsec
    assert hdr + 40 <= struct.unpack_from('<I', d, opt + 60)[0] and d[hdr:hdr + 40] == b'\0' * 40
    d[hdr:hdr + 40] = struct.pack('<8sIIIIIIHHI', name.encode()[:8], len(data), rva, size, raw, 0, 0, 0, 0, chars)
    struct.pack_into('<H', d, p + 6, nsec + 1)
    struct.pack_into('<I', d, opt + 56, rva + size)
    d += data + b'\0' * (size - len(data))
    return rva

# ---------------------------------------------------------------- tree
def parse_tree(d):
    p, opt, _, _ = pe_headers(d)
    rva0, size = struct.unpack_from('<II', d, opt + 96 + 8 * 2)
    sec = [s for s in sections(d) if s['rva'] <= rva0 < s['rva'] + max(s['vsize'], s['rsize'])][0]
    base = sec['raw'] + (rva0 - sec['rva'])
    def off(rva):
        s = [x for x in sections(d) if x['rva'] <= rva < x['rva'] + max(x['vsize'], x['rsize'])][0]
        return s['raw'] + rva - s['rva']
    def name(o):
        n = struct.unpack_from('<H', d, base + o)[0]
        return d[base + o + 2: base + o + 2 + 2 * n].decode('utf-16le')
    def entries(o):
        nn, ni = struct.unpack_from('<HH', d, base + o + 12)
        for i in range(nn + ni):
            k, v = struct.unpack_from('<II', d, base + o + 16 + 8 * i)
            yield (name(k & 0x7FFFFFFF) if k & 0x80000000 else k), v
    res = []
    for t, v1 in entries(0):
        for n, v2 in entries(v1 & 0x7FFFFFFF):
            for l, v3 in entries(v2 & 0x7FFFFFFF):
                drva, dsz, cp, _ = struct.unpack_from('<IIII', d, base + v3)
                fo = off(drva)
                res.append(dict(type=t, name=n, lang=l, cp=cp, data=bytes(d[fo:fo + dsz])))
    return res

def _key(k):  # named entries first (sorted case-insensitive), then ids ascending
    return (0, k.upper()) if isinstance(k, str) else (1, k)

def build_tree(res, base_rva):
    """serialize resources into a section image placed at base_rva"""
    tree = {}
    for r in res: tree.setdefault(r['type'], {}).setdefault(r['name'], {})[r['lang']] = r
    dirs = bytearray(); fixups = []      # directory area built first; strings & data appended later
    names = []; datas = []
    def dir_block(children):
        ks = sorted(children, key=_key)
        nn = sum(isinstance(k, str) for k in ks)
        blk_off = len(dirs)
        dirs.extend(struct.pack('<IIHHHH', 0, 0, 4, 0, nn, len(ks) - nn))
        slots = []
        for k in ks:
            slots.append((len(dirs), k)); dirs.extend(b'\0' * 8)
        return blk_off, slots
    # breadth: root -> types -> names -> langs, then data entries
    root, rslots = dir_block(tree)
    level2 = []
    for slot, t in rslots:
        o, s = dir_block(tree[t]); level2.append((slot, t, o, s))
    level3 = []
    for slot, t, o, s in level2:
        fixups.append(('dir', slot, t, o))
        for slot2, n in s:
            o2, s2 = dir_block(tree[t][n]); level3.append((slot2, n, o2, s2, t))
    leaves = []
    for slot2, n, o2, s2, t in level3:
        fixups.append(('dir', slot2, n, o2))
        for slot3, l in s2:
            leaves.append((slot3, l, tree[t][n][l]))
    # data entries
    for slot3, l, r in leaves:
        de = len(dirs); dirs.extend(b'\0' * 16)
        fixups.append(('leaf', slot3, l, de)); datas.append((de, r))
    # name strings
    strings = bytearray(); name_off = {}
    for kind, slot, k, tgt in fixups:
        if isinstance(k, str) and k not in name_off:
            name_off[k] = len(strings)
            strings.extend(struct.pack('<H', len(k)) + k.encode('utf-16le'))
    str_base = len(dirs)
    while (str_base + len(strings)) % 8: strings.append(0)
    out = bytearray(dirs) + strings
    # resource data
    for de, r in datas:
        while len(out) % 8: out.append(0)
        struct.pack_into('<IIII', out, de, base_rva + len(out), len(r['data']), r['cp'], 0)
        out.extend(r['data'])
    for kind, slot, k, tgt in fixups:
        kv = (0x80000000 | (str_base + name_off[k])) if isinstance(k, str) else k
        tv = (0x80000000 | tgt) if kind == 'dir' else tgt
        struct.pack_into('<II', out, slot, kv, tv)
    # root has no fixup entry of its own; its slots were filled by level2 fixups
    return bytes(out)

# ---------------------------------------------------------------- dialogs
def _wstr(b, o):
    e = o
    while b[e:e + 2] != b'\0\0': e += 2
    return b[o:e].decode('utf-16le'), e + 2

def _sz_or_ord(b, o):
    if b[o:o + 2] == b'\xff\xff': return struct.unpack_from('<H', b, o + 2)[0], o + 4
    return _wstr(b, o)

def _put_sz_or_ord(v):
    return struct.pack('<HH', 0xFFFF, v) if isinstance(v, int) else v.encode('utf-16le') + b'\0\0'

def _a4(o): return (o + 3) & ~3

def parse_dialog(b):
    ex = struct.unpack_from('<HH', b, 0) == (1, 0xFFFF)
    D = dict(ex=ex)
    if ex:
        _, _, D['help'], D['exstyle'], D['style'], n, *rect = struct.unpack_from('<HHIIIHhhhh', b, 0); o = 26
    else:
        D['style'], D['exstyle'], n, *rect = struct.unpack_from('<IIHhhhh', b, 0); o = 18
    D['rect'] = rect
    D['menu'], o = _sz_or_ord(b, o); D['cls'], o = _sz_or_ord(b, o); D['title'], o = _wstr(b, o)
    D['font'] = None
    if D['style'] & 0x40:
        if ex:
            pt, wt, it, cs = struct.unpack_from('<HHBB', b, o); o += 6
        else:
            pt, = struct.unpack_from('<H', b, o); o += 2; wt = it = cs = None
        face, o = _wstr(b, o); D['font'] = dict(pt=pt, weight=wt, italic=it, charset=cs, face=face)
    items = []
    for _ in range(n):
        o = _a4(o); I = {}
        if ex:
            I['help'], I['exstyle'], I['style'], *r, I['id'] = struct.unpack_from('<IIIhhhhI', b, o); o += 24
        else:
            I['style'], I['exstyle'], *r, I['id'] = struct.unpack_from('<IIhhhhH', b, o); o += 18
        I['rect'] = r
        I['cls'], o = _sz_or_ord(b, o); I['text'], o = _sz_or_ord(b, o)
        cnt = struct.unpack_from('<H', b, o)[0]; o += 2
        I['extra'] = b[o:o + cnt]; o += cnt
        items.append(I)
    D['items'] = items
    return D

def build_dialog(D):
    out = bytearray()
    if D['ex']:
        out += struct.pack('<HHIIIHhhhh', 1, 0xFFFF, D['help'], D['exstyle'], D['style'], len(D['items']), *D['rect'])
    else:
        out += struct.pack('<IIHhhhh', D['style'], D['exstyle'], len(D['items']), *D['rect'])
    out += _put_sz_or_ord(D['menu']) + _put_sz_or_ord(D['cls']) + D['title'].encode('utf-16le') + b'\0\0'
    if D['style'] & 0x40:
        F = D['font']
        out += struct.pack('<H', F['pt'])
        if D['ex']: out += struct.pack('<HBB', F['weight'], F['italic'], F['charset'])
        out += F['face'].encode('utf-16le') + b'\0\0'
    for I in D['items']:
        while len(out) % 4: out.append(0)
        if D['ex']:
            out += struct.pack('<IIIhhhhI', I['help'], I['exstyle'], I['style'], *I['rect'], I['id'])
        else:
            out += struct.pack('<IIhhhhH', I['style'], I['exstyle'], *I['rect'], I['id'])
        out += _put_sz_or_ord(I['cls']) + _put_sz_or_ord(I['text'])
        out += struct.pack('<H', len(I['extra'])) + I['extra']
    return bytes(out)

# ---------------------------------------------------------------- menus
def parse_menu(b):
    ver, hoff = struct.unpack_from('<HH', b, 0)
    assert ver == 0, 'MENUEX not supported'
    o = 4 + hoff
    def items(o):
        out = []
        while True:
            fl = struct.unpack_from('<H', b, o)[0]; o += 2
            it = dict(flags=fl)
            if not fl & 0x10: it['id'] = struct.unpack_from('<H', b, o)[0]; o += 2
            it['text'], o = _wstr(b, o)
            if fl & 0x10: it['sub'], o = items(o)
            out.append(it)
            if fl & 0x80: return out, o
    tree, o = items(o)
    return dict(header=b[:4 + hoff], items=tree, tail=b[o:])

def build_menu(M):
    out = bytearray(M['header'])
    def emit(items):
        for it in items:
            out.extend(struct.pack('<H', it['flags']))
            if 'id' in it: out.extend(struct.pack('<H', it['id']))
            out.extend(it['text'].encode('utf-16le') + b'\0\0')
            if 'sub' in it: emit(it['sub'])
    emit(M['items'])
    return bytes(out) + M['tail']

def menu_walk(items, path=()):
    for k, it in enumerate(items):
        yield path + (k,), it
        if 'sub' in it: yield from menu_walk(it['sub'], path + (k,))

# ---------------------------------------------------------------- string tables
def parse_strtab(b):
    o = 0; out = []
    for _ in range(16):
        n = struct.unpack_from('<H', b, o)[0]; o += 2
        out.append(b[o:o + 2 * n].decode('utf-16le')); o += 2 * n
    return out, b[o:]

def build_strtab(strings, tail=b''):
    out = bytearray()
    for s in strings: out += struct.pack('<H', len(s)) + s.encode('utf-16le')
    return bytes(out) + tail

# ---------------------------------------------------------------- install
def install(d, res, name='.rsrcE'):
    """write resources into a new section and repoint the resource directory"""
    p, opt, _, _ = pe_headers(d)
    secs = sections(d); last = max(secs, key=lambda s: s['rva'])
    rva = (last['rva'] + max(last['vsize'], last['rsize']) + 0xFFF) & ~0xFFF
    blob = build_tree(res, rva)
    got = add_section(d, name, blob, 0x40000040)
    assert got == rva
    struct.pack_into('<II', d, opt + 96 + 8 * 2, rva, len(blob))
    return rva, len(blob)
