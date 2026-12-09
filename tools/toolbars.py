"""Redraw the EXE toolbar bitmaps (RT_BITMAP + RT_TOOLBAR) with English labels on wider buttons.

Each bar's buttons are rebuilt from the original 32x32 art: left/right frame columns are kept, the face is
stretched, the kanji are removed and an English label (one or two lines, Tahoma 8pt, no anti-aliasing) is drawn
in the original's text style. MFC's LoadToolBar takes the button size from the RT_TOOLBAR header, so the bars
resize themselves.
"""
import struct, io, os, sys
from collections import Counter
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
FONT = os.path.join(ROOT, 'fonts', 'tahoma.ttf')

# bar id -> (button width, labels in toolbar order; '|' splits two lines)
BARS = {
    125: (56, ['Sortie', 'Reinforce', 'Draft', 'Plunder', 'Traps']),
    146: (56, ['Troops', 'Officers']),
    147: (56, ['Search', 'Recruit', 'Items']),
    151: (56, ['Strategist', 'Prefect', 'General', 'Espionage', 'Dismiss']),
    170: (56, ['Sow|Discord', 'Revolt', 'Incite', 'Rumor', 'Infiltrate']),
    175: (56, ['Alliance', 'Joint|Attack', 'Gift', 'Demand|Surrender', 'Captives', 'Break|Alliance']),
    215: (56, ['Trade', 'Meeting', 'Title', 'Audience', 'Relocate|Base']),
    291: (56, ['Fire', 'Provoke']),
    293: (56, ['Defect', 'Incite', 'False|Orders', 'Search|Traps', 'Assist']),
    375: (56, ['Normal', 'Charge', 'Duel', 'Hold']),
    148: (48, ['Save', 'Load', 'Annals', 'Memoirs', 'Base', 'Domain', 'Map', 'Help', 'Rest',
               'Retreat', 'Proceed', 'Units', 'Terrain', 'Unit List', 'Help']),
}
LIGHT_TEXT = {148: range(0, 10)}     # main-toolbar strategy buttons: white text, black shadow

def bmp_decode(b):
    hs = struct.unpack('<I', b[:4])[0]; bpp = struct.unpack('<H', b[14:16])[0]
    nc = struct.unpack('<I', b[32:36])[0] or (1 << bpp)
    pal = [tuple(b[hs + 4 * i + 2 - k] for k in range(3)) for i in range(nc)]
    im = Image.open(io.BytesIO(b'BM' + struct.pack('<IHHI', 14 + len(b), 0, 0, 14 + hs + nc * 4) + b))
    return im, pal, bpp

def bmp_encode_4bpp(idx_img, pal):
    w, h = idx_img.size; stride = ((w * 4 + 31) // 32) * 4
    px = idx_img.load(); rows = []
    for y in range(h - 1, -1, -1):
        r = bytearray(stride)
        for x in range(w):
            v = px[x, y]; r[x // 2] |= (v << 4) if x % 2 == 0 else v
        rows.append(bytes(r))
    hdr = struct.pack('<IiiHHIIiiII', 40, w, h, 1, 4, 0, stride * h, 0, 0, 16, 0)
    pb = b''.join(bytes((c[2], c[1], c[0], 0)) for c in (pal + [(0, 0, 0)] * 16)[:16])
    return hdr + pb + b''.join(rows)

def nearest(pal, c):
    return min(range(len(pal)), key=lambda i: sum((a - b) ** 2 for a, b in zip(pal[i], c)))

def make_button(src, W, label, light, pal):
    """src: 32x32 'P' image of one original button (palette indices)."""
    h = src.size[1]; px = src.load()
    out = Image.new('P', (W, h)); o = out.load()
    edge = 3
    def periodic(y):
        row = [px[x, y] for x in range(2, 30)]
        return all(row[i] == row[i % 2] for i in range(len(row)))
    clean = [periodic(y) for y in range(h)]
    solid = [y for y in range(h) if clean[y] and px[2, y] == px[3, y]]
    for y in range(h):
        sy = y if clean[y] else min(solid, key=lambda s: abs(s - y))
        for x in range(W):
            if x < 2: v = px[x, sy]
            elif x >= W - 2: v = px[x - (W - 32), sy]
            else: v = px[2 + (x % 2), sy]
            o[x, y] = v
    out.putpalette([c for p in pal for c in p] + [0] * (768 - 3 * len(pal)))
    rgb = out.convert('RGB'); g = ImageDraw.Draw(rgb); g.fontmode = '1'
    F = ImageFont.truetype(FONT, 11)
    lines = label.split('|'); lh = 11
    top = (h - lh * len(lines)) // 2 - 1
    fg, sh = ((255, 255, 255), (0, 0, 0)) if light else ((0, 0, 0), (128, 128, 128))
    for i, t in enumerate(lines):
        tw = F.getlength(t); x = (W - tw) / 2; y = top + i * lh
        assert tw <= W - 5, (label, tw)
        g.text((x + 1, y + 1), t, font=F, fill=sh)
        g.text((x, y), t, font=F, fill=fg)
    # back to palette indices
    cache = {}; q = Image.new('P', (W, h)); qp = q.load(); rp = rgb.load()
    for y in range(h):
        for x in range(W):
            c = rp[x, y]
            if c not in cache: cache[c] = nearest(pal, c)
            qp[x, y] = cache[c]
    return q

def build_bar(bmp_data, tb_data, W, labels, light_idx=()):
    im, pal, bpp = bmp_decode(bmp_data)
    assert bpp == 4 and im.mode == 'P'
    v, w0, h0, n = struct.unpack('<4H', tb_data[:8])
    nb = im.size[0] // w0; assert nb == len(labels), (nb, labels)
    out = Image.new('P', (W * nb, h0))
    for i, lab in enumerate(labels):
        out.paste(make_button(im.crop((i * w0, 0, (i + 1) * w0, h0)), W, lab, i in light_idx, pal), (i * W, 0))
    return bmp_encode_4bpp(out, pal), struct.pack('<4H', v, W, h0, n) + tb_data[8:], out, pal

def apply(res, preview=None):
    bm = {r['name']: r for r in res if r['type'] == 2}
    tb = {r['name']: r for r in res if r['type'] == 241}
    sheets = []
    for bid, (W, labels) in BARS.items():
        nb, nt, img, pal = build_bar(bm[bid]['data'], tb[bid]['data'], W, labels, LIGHT_TEXT.get(bid, ()))
        bm[bid]['data'] = nb; tb[bid]['data'] = nt
        im = img.copy(); im.putpalette([c for p in pal for c in p] + [0] * (768 - 3 * len(pal))); sheets.append(im.convert('RGB'))
    if preview:
        Wm = max(s.size[0] for s in sheets); S = Image.new('RGB', (Wm, sum(s.size[1] + 4 for s in sheets)), (60, 60, 60)); y = 0
        for s in sheets: S.paste(s, (0, y)); y += s.size[1] + 4
        S.resize((S.size[0] * 2, S.size[1] * 2), Image.NEAREST).save(preview)
    return len(BARS)

if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import rsrcbuild as RB
    res = RB.parse_tree(open(os.path.join(ROOT, 'work', 'San6WPK_unpacked.exe'), 'rb').read())
    print(apply(res, preview=sys.argv[1] if len(sys.argv) > 1 else '/tmp/toolbars.png'))
