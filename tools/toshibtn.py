"""TOSHI.S6 command buttons (city panel 0xd2-0xe4, battle unit panel 0xe8-0xff): 32x32 kanji -> 56x32 English.

The stone face behind the kanji is rebuilt from the clean rows above/below the text band, the button is widened
by repeating the clean middle columns, and the label is drawn in the original's colours (text + dark outline).
The panels that place the buttons are patched to step by W instead of 32 (see CODE).
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s6img
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts', 'tahoma.ttf')
W = 56
CITY = [('Domestic', (0xd2, 0xd3, 0xd4)), ('Military', (0xd5, 0xd6, 0xd7)), ('Move', (0xd8, 0xd9, 0xda)),
        ('Diplomacy', (0xdb, 0xdc)), ('Personnel', (0xdd, 0xde)), ('Appoint', (0xdf, 0xe0)),
        ('Schemes', (0xe1, 0xe2)), ('Special', (0xe3, 0xe4))]
BATTLE = [('Move', (0xe8, 0xe9, 0xea)), ('Pursue', (0xeb, 0xec, 0xed)), ('Schemes', (0xee, 0xef, 0xf0)),
          ('Gate', (0xf1, 0xf2, 0xf3)), ('Wait', (0xf4, 0xf5, 0xf6)), ('Retreat', (0xf7, 0xf8, 0xf9)),
          ('Staff', (0xfa, 0xfb, 0xfc)), ('Policy', (0xfd, 0xfe, 0xff))]

def nearest(pal, c):
    return int(((pal - np.array(c)) ** 2).sum(1).argmin())

def band(a, lum, thr):
    rows = [y for y in range(5, a.shape[0] - 5) if lum[a[y, 6:26]].max() >= thr]
    return rows[0] - 1, rows[-1] + 1                       # text band incl. outline

def redraw(a, label, pal, lum, rng):
    h, w = a.shape
    b0, b1 = band(a, lum, 190) if lum[a[5:-5, 6:26]].max() >= 190 else band(a, lum, 150)
    sat = pal.max(1) - pal.min(1)
    inner = a[b0:b1 + 1, 6:26]
    textpx = inner[(lum[inner] >= 140) & (sat[inner] < 40)]
    fg = np.bincount(textpx).argmax() if len(textpx) else nearest(pal, (255, 255, 255))
    ol = nearest(pal, (0, 0, 0))
    src = [y for y in list(range(b0 - 4, b0)) + list(range(b1 + 1, b1 + 5)) if 0 <= y < h]
    c = a.copy()
    for k, y in enumerate(range(b0, b1 + 1)):      # frame columns: vertical lines, copy from a clean row
        c[y] = a[src[k % len(src)]]
    clean = np.stack([a[y, 4:28] for y in src])     # stone texture sample (rows x 24)
    out = np.zeros((h, W), np.uint8)
    out[:, :12] = c[:, :12]; out[:, W - 12:] = c[:, 20:]
    for x in range(12, W - 12):
        out[:, x] = c[:, 8 + (x - 12) % 16]
    # re-texture the text band with random 4x4 stone blocks (no repeated rows / columns)
    fx0, fx1 = 4, W - 4
    for y in range(b0, b1 + 1, 4):
        for x in range(fx0, fx1, 4):
            sy = rng.integers(0, clean.shape[0] - 3); sx = rng.integers(0, clean.shape[1] - 3)
            blk = clean[sy:sy + 4, sx:sx + 4]
            hh = min(4, b1 + 1 - y); ww = min(4, fx1 - x)
            out[y:y + hh, x:x + ww] = blk[:hh, :ww]
    F = ImageFont.truetype(FONT, 11)
    m = Image.new('L', (W, h)); g = ImageDraw.Draw(m)
    tw = F.getlength(label); asc, desc = F.getmetrics()
    cy = (b0 + b1) / 2
    g.text((round((W - tw) / 2), round(cy - (asc + desc) / 2 + 1)), label, font=F, fill=255)
    mm = np.array(m) > 110
    ring = np.zeros_like(mm)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ring |= np.roll(np.roll(mm, dy, 0), dx, 1)
    out[ring & ~mm] = ol; out[mm] = fg
    return out

def apply(imgs):
    pal = np.array(s6img.palette()).reshape(256, 3); lum = pal.mean(1); rng = np.random.default_rng(6)
    for label, ids in CITY + BATTLE:
        for i in ids:
            w, h, px = imgs[i]
            a = np.frombuffer(px, np.uint8).reshape(h, w)
            imgs[i] = (W, h, redraw(a, label, pal, lum, rng).tobytes())
    return imgs

# panel layout: 8 buttons laid out from the centre of placeholder 0x462, 32 px apart (and 32 wide)
CODE = [  # battle unit panel (0x4a0664)
    (0x4a06bd, '2d00010000', '2d%08x' % 0), (0x4a06dc, '83c220', '83c2%02x' % W),
    (0x4a07ba, '83c120', '83c1%02x' % W), (0x4a07c3, '83c220', '83c2%02x' % W),
    # city panel (0x50ec..): buttons, then the two page arrows either side
    (0x50ed7a, '2d00010000', None), (0x50ed9c, '83c120', '83c1%02x' % W),
    (0x50ee75, '83c020', '83c0%02x' % W), (0x50ee7e, '83c120', '83c1%02x' % W),
    (0x50f1a4, '2d00010000', None), (0x50f1ec, '2d00010000', None), (0x50f1f6, '0508010000', None)]

def _le(v): return v.to_bytes(4, 'little').hex()

def patch_code(d):
    import rsrcbuild as RB
    secs = RB.sections(d); n = 0
    for va, old, new in CODE:
        if new is None or new == '2d00000000':
            new = old[:2] + _le(8 * W + (8 if old.startswith('05') else 0))
        if va == 0x4a06bd: new = '2d' + _le(8 * W)
        s = [s for s in secs if s['rva'] <= va - 0x400000 < s['rva'] + s['rsize']][0]
        o = va - 0x400000 - s['rva'] + s['raw']
        assert d[o:o + len(old) // 2].hex() == old, (hex(va), d[o:o + len(old) // 2].hex())
        d[o:o + len(new) // 2] = bytes.fromhex(new); n += 1
    return n

if __name__ == '__main__':
    imgs = apply(s6img.unpack('/mnt/user-data/uploads/San6WPK/TOSHI.S6'))
    pal = s6img.palette(); tiles = []
    for label, ids in CITY + BATTLE:
        for i in ids:
            w, h, px = imgs[i]; im = Image.frombytes('P', (w, h), px); im.putpalette(pal); tiles.append(im.convert('RGB'))
    S = Image.new('RGB', (6 * (W + 4), ((len(tiles) + 5) // 6) * 36), (60, 60, 60))
    for k, t in enumerate(tiles): S.paste(t, ((k % 6) * (W + 4), (k // 6) * 36))
    S.resize((S.size[0] * 2, S.size[1] * 2), Image.NEAREST).save('/tmp/toshibtn.png')

# 24x24 one-kanji buttons: 選 Sel / 将 Offs / 全 All / 消 Clr (same words as the dialogs' tooltips/glossary)
SMALL = [('Sel', (0x100, 0x101, 0x102)), ('Offs', (0x103, 0x104, 0x105)), ('All', (0x10c, 0x10d, 0x10e)),
         ('Clr', (0xe5, 0xe6, 0xe7))]

def redraw_small(a, label, pal, lum):
    h, w = a.shape
    inner = a[3:h - 3, 3:w - 3]
    bright = inner[lum[inner] > 110]
    face = np.bincount(bright).argmax()
    dark = inner[lum[inner] < lum[face] - 40]
    ink = np.bincount(dark).argmax() if len(dark) else nearest(pal, (0, 0, 0))
    lit = nearest(pal, (244, 244, 244)) if lum[face] < 230 else face
    out = a.copy()
    # interior = everything inside the bevel: find it as the face-coloured bounding box
    ys, xs = np.where(a[2:h - 2, 2:w - 2] == face)
    y0, y1, x0, x1 = ys.min() + 2, ys.max() + 2, xs.min() + 2, xs.max() + 2
    out[y0:y1 + 1, x0:x1 + 1] = face
    F = ImageFont.truetype(FONT.replace('tahoma.ttf', 'tahomabd.ttf') if len(label) < 4 else FONT, 11)
    m = Image.new('L', (w, h)); g = ImageDraw.Draw(m)
    tw = F.getlength(label); asc, desc = F.getmetrics()
    g.text((round((x0 + x1 + 1 - tw) / 2), round((y0 + y1 + 1 - asc - desc) / 2) + 1), label, font=F, fill=255)
    mm = np.array(m) > 110
    out[np.roll(np.roll(mm, 1, 0), 1, 1) & ~mm] = lit
    out[mm] = ink
    return out

_apply_big = apply
def apply(imgs):
    _apply_big(imgs)
    pal = np.array(s6img.palette()).reshape(256, 3); lum = pal.mean(1)
    for label, ids in SMALL:
        for i in ids:
            w, h, px = imgs[i]
            imgs[i] = (w, h, redraw_small(np.frombuffer(px, np.uint8).reshape(h, w), label, pal, lum).tobytes())
    return imgs

# phase banners (64x32), seasons (48x32), status-bar date (年/月): the kanji fill the whole tile, so they are
# inpainted away (mask = their white face + black outline) and the English drawn in the same colours.
PHASES = [(356, 'War|Council'), (357, 'Government'), (358, 'War'), (359, 'Battle')]
SEASONS = [(361, 'Spring'), (362, 'Summer'), (363, 'Autumn'), (364, 'Winter')]

def _inpaint(a, pal, mask):
    import cv2
    rgb = pal[a].astype(np.uint8)
    fill = cv2.inpaint(rgb, mask.astype(np.uint8), 3, cv2.INPAINT_TELEA)
    out = a.copy(); ys, xs = np.where(mask)
    for y, x in zip(ys, xs): out[y, x] = nearest(pal, tuple(int(v) for v in fill[y, x]))
    return out

def _text(out, label, x0, y0, x1, y1, fg, ol, bold=False, size=11):
    h, w = out.shape
    F = ImageFont.truetype(FONT.replace('tahoma.ttf', 'tahomabd.ttf') if bold else FONT, size)
    lines = label.split('|'); asc, desc = F.getmetrics(); lh = asc + desc - 1
    m = Image.new('L', (w, h)); g = ImageDraw.Draw(m)
    top = (y0 + y1 + 1 - lh * len(lines)) / 2
    for k, t in enumerate(lines):
        g.text((round((x0 + x1 + 1 - F.getlength(t)) / 2), round(top + k * lh)), t, font=F, fill=255)
    mm = np.array(m) > 110
    ring = np.zeros_like(mm)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1): ring |= np.roll(np.roll(mm, dy, 0), dx, 1)
    out[ring & ~mm] = ol; out[mm] = fg

def apply_misc(imgs):
    import cv2
    pal = np.array(s6img.palette()).reshape(256, 3); lum = pal.mean(1)
    white, black = nearest(pal, (255, 255, 255)), nearest(pal, (0, 0, 0))
    for i, label in PHASES:
        w, h, px = imgs[i]; a = np.frombuffer(px, np.uint8).reshape(h, w)
        mask = np.zeros((h, w), bool); mask[3:28, 2:w - 2] = (lum[a[3:28, 2:w - 2]] >= 240) | (lum[a[3:28, 2:w - 2]] <= 20)
        mask = cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool); mask[:2] = mask[-3:] = False
        out = _inpaint(a, pal, mask)
        _text(out, label, 1, 1, w - 2, h - 3, white, black, bold=('|' not in label and len(label) < 8))
        imgs[i] = (w, h, out.tobytes())
    for i, label in SEASONS:
        w, h, px = imgs[i]; a = np.frombuffer(px, np.uint8).reshape(h, w)
        light = i == 364                                   # 冬 is white on blue, the others dark ink
        sel = (lambda v: v >= 240) if light else (lambda v: v <= 40)
        inner = a[4:28, 4:w - 4]; ink = np.bincount(inner[sel(lum[inner])]).argmax()
        mask = np.zeros((h, w), bool); mask[3:29, 3:w - 3] = sel(lum[a[3:29, 3:w - 3]])
        mask = cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        mask[:2] = mask[-2:] = False; mask[:, :2] = mask[:, -2:] = False
        out = _inpaint(a, pal, mask)
        _text(out, label, 2, 2, w - 3, h - 3, ink, black if light else white)
        imgs[i] = (w, h, out.tobytes())
    # status bar: [year]年[month]月 -> [year] / [month]
    w, h, px = imgs[360]; a = np.frombuffer(px, np.uint8).reshape(h, w)
    mask = np.zeros((h, w), bool)
    for x0, x1, lo in ((32, 50, 20), (68, 83, 90)):
        sub = a[9:31, x0:x1 + 1]; mask[9:31, x0:x1 + 1] = (lum[sub] >= 200) | (lum[sub] <= lo)
    mask = cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    out = _inpaint(a, pal, mask)
    _text(out, '/', 33, 10, 49, 29, white, black, bold=True, size=16)
    imgs[360] = (w, h, out.tobytes())
    return imgs

_apply_btn = apply
def apply(imgs):
    _apply_btn(imgs); apply_misc(imgs); return imgs
