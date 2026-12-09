"""In-place dialog template layout editing (positions/sizes only; template size unchanged)."""
import struct, sys
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import rsrc as R

RSRC_RAW, RSRC_RVA = 0x37E000, 0x421000

def locate(d, dlg_id):
    for t, nm, lang, fo, sz in R.walk(d, RSRC_RAW, RSRC_RVA):
        if t == 5 and nm == dlg_id: return fo, sz
    raise KeyError(dlg_id)

def controls_with_offsets(d, fo):
    """yield dict(id, cls, text, x, y, cx, cy, off) where off = file offset of x field; plus dialog rect offset"""
    b = d[fo:]
    ex = struct.unpack_from('<HH', b, 0) == (1, 0xFFFF)
    if ex:
        style = struct.unpack_from('<I', b, 12)[0]; cdit = struct.unpack_from('<H', b, 16)[0]; rect_off = 18; o = 26
    else:
        style = struct.unpack_from('<I', b, 0)[0]; cdit = struct.unpack_from('<H', b, 8)[0]; rect_off = 10; o = 18
    _, o = R.sz_or_ord(b, o); _, o = R.sz_or_ord(b, o); _, o = R.wstr(b, o)
    if style & 0x40:
        o += 2 + (4 if ex else 0); _, o = R.wstr(b, o)
    out = []
    for _ in range(cdit):
        o = R.align4(o)
        xo = o + (12 if ex else 8)
        x, y, cx, cy = struct.unpack_from('<hhhh', b, xo)
        cid = struct.unpack_from('<I' if ex else '<H', b, xo + 8)[0]
        o = xo + 8 + (4 if ex else 2)
        cls, o = R.sz_or_ord(b, o); txt, o = R.sz_or_ord(b, o)
        extra = struct.unpack_from('<H', b, o)[0]; o += 2 + extra
        out.append(dict(id=cid, cls=cls, text=txt, x=x, y=y, cx=cx, cy=cy, off=fo + xo))
    return fo + rect_off, out

def apply(d, dlg_id, new_size, rect_fn):
    """rect_fn(ctrl dict) -> (x,y,cx,cy) or None to keep. new_size=(cx,cy) or None."""
    fo, _ = locate(d, dlg_id)
    roff, ctrls = controls_with_offsets(d, fo)
    if new_size:
        struct.pack_into('<hh', d, roff + 4, *new_size)
    n = 0
    for c in ctrls:
        r = rect_fn(c)
        if r and tuple(r) != (c['x'], c['y'], c['cx'], c['cy']):
            struct.pack_into('<hhhh', d, c['off'], *[int(round(v)) for v in r]); n += 1
    return n

def dump(d, dlg_id):
    fo, _ = locate(d, dlg_id)
    roff, ctrls = controls_with_offsets(d, fo)
    print('dialog', dlg_id, struct.unpack_from('<hhhh', d, roff))
    for c in ctrls: print(c['id'], c['cls'], repr(c['text']), (c['x'], c['y'], c['cx'], c['cy']))
