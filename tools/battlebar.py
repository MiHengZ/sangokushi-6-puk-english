"""Battle info bar (HEXUNIT.S6 image 601, 560x40): English labels, wider name field. Writes HEXUNIT.EN.

Columns (both rows): 0-87 date box | 88-153 force name (black) | 154-171 gold 軍 | 172-209 部隊 | 210-227 units
| 228-267 兵士 | 268-317 troops | 318-357 士気 | 358-383 morale | 384-423 兵糧 | 424-481 food | 482-499 plain.
軍 is painted over with the black name field, so names get 84 px instead of 66.
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s6img
UP = '/mnt/user-data/uploads/San6WPK/'
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts', 'tahomabd.ttf')
BOXES = [(172, 209, 'Units'), (228, 267, 'Troops'), (318, 357, 'Morale'), (384, 423, 'Food')]
BANDS = [(0, 20), (20, 40)]
DATE = [(28, 38, '/'), (64, 76, '')]     # 月 -> '/', 日 -> blank (month/day)

def nearest(pal, c):
    return int(((pal - np.array(c)) ** 2).sum(1).argmin())

def build():
    imgs = s6img.unpack(UP + 'HEXUNIT.S6')
    pal = np.array(s6img.palette()).reshape(256, 3)
    w, h, px = imgs[601]
    a = np.frombuffer(px, np.uint8).reshape(h, w).copy()
    a[:, 154:172] = a[:, 100:101]                         # extend the black name field over 軍
    tile = a[:, 482:498]                                  # text-free stretch of the red/blue texture
    cream, shadow = nearest(pal, (239, 222, 181)), nearest(pal, (0, 0, 0))
    F = ImageFont.truetype(FONT.replace('tahomabd', 'tahoma'), 11)
    for x0, x1, label in BOXES:
        for y0, y1 in BANDS:
            for x in range(x0 + 1, x1 + 1):
                a[y0 + 2:y1 - 2, x] = tile[y0 + 2:y1 - 2, (x - x0) % 16]
            m = Image.new('L', (x1 - x0, 16)); g = ImageDraw.Draw(m); g.fontmode = '1'
            tw = F.getlength(label); g.text((x1 - x0 - 3 - tw, 1), label, font=F, fill=255)
            mm = np.array(m) > 0; ys, xs = np.where(mm)
            yy = y0 + (y1 - y0 - 16) // 2 + ys; xx = x0 + xs
            a[np.clip(yy + 1, 0, h - 1), np.clip(xx + 1, 0, w - 1)] = shadow
            a[yy, xx] = cream
    for x0, x1, label in DATE:                            # stone background: copy a clean column from the left edge
        for y0, y1 in BANDS[:1] + [(0, 40)]:
            pass
    return a, pal, imgs

def date_box(a, pal):
    """Date box [mm]月[dd]日 -> [mm] / [dd] : inpaint the two kanji on the stone, draw a dark '/' with a light edge."""
    import cv2
    rgb = pal[a[:, :88]].astype(np.uint8)
    hole = np.zeros(rgb.shape[:2], np.uint8); hole[10:30, 27:42] = 1; hole[10:30, 63:78] = 1
    fill = cv2.inpaint(rgb, hole, 4, cv2.INPAINT_TELEA)
    ys, xs = np.where(hole > 0)
    a[ys, xs] = [nearest(pal, tuple(int(v) for v in fill[y, x])) for y, x in zip(ys, xs)]
    F = ImageFont.truetype(FONT, 16)
    m = Image.new('L', (16, 22)); g = ImageDraw.Draw(m); g.fontmode = '1'; g.text((4, 0), '/', font=F, fill=255)
    ys, xs = np.where(np.array(m) > 0)
    a[9 + ys, 27 + xs + 1] = nearest(pal, (239, 222, 181)); a[9 + ys, 27 + xs] = nearest(pal, (16, 16, 16))

def write(outdir):
    a, pal, imgs = build()
    date_box(a, pal)
    imgs[601] = (a.shape[1], a.shape[0], a.tobytes())
    open(os.path.join(outdir, 'HEXUNIT.EN'), 'wb').write(s6img.pack(imgs))
    return a, pal

if __name__ == '__main__':
    a, pal = write('/tmp')
    im = Image.fromarray(a, 'P'); im.putpalette([int(c) for c in pal.ravel()])
    im.convert('RGB').resize((a.shape[1] * 2, a.shape[0] * 2), Image.NEAREST).save('/tmp/bar_en.png')

# Force-name text in the bar (0x4887d3): LOGFONT height 16 / width 8 (half-width MS Gothic cell) and a 64x16 box.
# English: natural-width 13-px font, 84-px box (the name field now runs over the old 軍 mark).
CODE = [(0x4888f8, 'c745a010000000', 'c745a00d000000'),
        (0x4888ff, 'c745a408000000', 'c745a400000000'),
        (0x4889a0, '6a106a40', '6a106a54')]

def patch_code(d):
    import rsrcbuild as RB
    secs = RB.sections(d)
    for va, old, new in CODE:
        s = [s for s in secs if s['rva'] <= va - 0x400000 < s['rva'] + s['rsize']][0]
        o = va - 0x400000 - s['rva'] + s['raw']
        assert d[o:o + len(old) // 2].hex() == old, hex(va)
        d[o:o + len(new) // 2] = bytes.fromhex(new)
    return len(CODE)
