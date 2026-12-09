"""Duel graphics: IKBKGND.S6 round numbers (8-12) + tactic labels (13-23) and IKMODE.S6 tournament pieces
(19-21 participant mode icons, 22 優勝 banner, 23 'N人抜き' panel). Writes IKBKGND.EN / IKMODE.EN."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s6img
UP = '/mnt/user-data/uploads/San6WPK/'
FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts')
ROUNDS = {8: 'I', 9: 'II', 10: 'III', 11: 'IV', 12: 'V'}
TACTICS = {13: 'Roar', 14: 'Capture', 15: 'Lure', 16: 'Switch', 17: 'Persuade', 18: 'Bluff', 19: 'Deathblow',
           20: 'Flank', 21: 'Special', 22: 'First Arrow', 23: 'Feint', 24: 'Hidden'}
MODES = {19: 'Skip', 20: 'Play', 21: 'View'}      # 略 / 操 / 見 : how each tournament bout is run

def nearest(pal, c): return int(((pal - np.array(c)) ** 2).sum(1).argmin())

def draw(out, label, box, fg, ol, font='tahomabd.ttf', size=13, outline=True):
    h, w = out.shape; x0, y0, x1, y1 = box
    F = ImageFont.truetype(os.path.join(FD, font), size); asc, desc = F.getmetrics()
    m = Image.new('L', (w, h)); g = ImageDraw.Draw(m)
    g.text((round((x0 + x1 + 1 - F.getlength(label)) / 2), round((y0 + y1 + 1 - asc - desc) / 2) + 1), label, font=F, fill=255)
    mm = np.array(m) > 110
    if outline:
        ring = np.zeros_like(mm)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1): ring |= np.roll(np.roll(mm, dy, 0), dx, 1)
        out[ring & ~mm] = ol
    out[mm] = fg

def ikbkgnd(imgs, pal, lum):
    white, black = nearest(pal, (255, 255, 255)), nearest(pal, (0, 0, 0))
    for i, lab in TACTICS.items():
        w, h, px = imgs[i]; a = np.frombuffer(px, np.uint8).reshape(h, w)
        key = a[0, 0]; out = np.full_like(a, key)
        draw(out, lab, (0, 0, w - 1, h - 1), white, black)
        imgs[i] = (w, h, out.tobytes())
    for i, lab in ROUNDS.items():
        w, h, px = imgs[i]; a = np.frombuffer(px, np.uint8).reshape(h, w)
        key = a[0, 0]; out = a.copy()
        mid = out[:, 36:68]; sat = pal.max(1) - pal.min(1)
        sub = a[:, 36:68]; yel = sub[(sub != key) & (sat[sub] > 80) & (lum[sub] > 120)]
        fg = np.bincount(yel).argmax() if len(yel) else nearest(pal, (255, 230, 0))
        mid[:] = key
        draw(out, lab, (36, 0, 67, h - 1), fg, black, font='timesbd.ttf' if os.path.exists(os.path.join(FD, 'timesbd.ttf')) else 'tahomabd.ttf', size=16)
        imgs[i] = (w, h, out.tobytes())

def ikmode(imgs, pal, lum):
    white, black = nearest(pal, (255, 255, 255)), nearest(pal, (0, 0, 0))
    for i, lab in MODES.items():                       # 24x24 grey tiles with a dark kanji
        w, h, px = imgs[i]; a = np.frombuffer(px, np.uint8).reshape(h, w)
        inner = a[3:h - 3, 3:w - 3]; face = np.bincount(inner[lum[inner] > 90]).argmax()
        ink = np.bincount(inner[lum[inner] < 50]).argmax()
        out = a.copy(); out[3:h - 3, 3:w - 3] = face
        draw(out, lab, (1, 2, w - 2, h - 3), ink, face, font='tahoma.ttf', size=10, outline=False)
        imgs[i] = (w, h, out.tobytes())
    # 22: vertical 優勝 banner 68x134 on the transparent key -> 'Cham-/pion' stacked
    w, h, px = imgs[22]; a = np.frombuffer(px, np.uint8).reshape(h, w)
    key = a[0, 0]; yel = a[(a != key) & (lum[a] > 150)]; fg = np.bincount(yel).argmax()
    out = np.full_like(a, key)
    for k, ch in enumerate('WINNER'):                 # stacked vertically like the original banner
        draw(out, ch, (0, 4 + 21 * k, w - 1, 24 + 21 * k), fg, black, size=22)
    imgs[22] = (w, h, out.tobytes())
    # 23: 'N人抜き' (red on the stone panel, the number is drawn by the game to the left) -> 'wins'
    import cv2
    w, h, px = imgs[23]; a = np.frombuffer(px, np.uint8).reshape(h, w)
    sat = pal.max(1) - pal.min(1)
    reg = (slice(116, 145), slice(279, 352))
    sub = a[reg]; mask = np.zeros((h, w), np.uint8)
    mask[reg] = ((sat[sub] > 60) | (lum[sub] < 30)).astype(np.uint8)
    mask = cv2.dilate(mask, np.ones((3, 3), np.uint8))
    red = a[reg][sat[a[reg]] > 60]; fg = np.bincount(red).argmax()
    rgb = pal[a].astype(np.uint8); fill = cv2.inpaint(rgb, mask, 3, cv2.INPAINT_TELEA)
    out = a.copy(); ys, xs = np.where(mask > 0)
    for y, x in zip(ys, xs): out[y, x] = nearest(pal, tuple(int(v) for v in fill[y, x]))
    draw(out, 'wins', (282, 116, 340, 144), fg, black, size=16)
    imgs[23] = (w, h, out.tobytes())

def write(outdir):
    pal = np.array(s6img.palette()).reshape(256, 3); lum = pal.mean(1)
    a = s6img.unpack(UP + 'ikbkgnd.s6'); ikbkgnd(a, pal, lum)
    open(os.path.join(outdir, 'IKBKGND.EN'), 'wb').write(s6img.pack(a))
    b = s6img.unpack(UP + 'IKMODE.S6'); ikmode(b, pal, lum)
    open(os.path.join(outdir, 'IKMODE.EN'), 'wb').write(s6img.pack(b))
    return a, b

if __name__ == '__main__':
    a, b = write('/tmp'); pal = s6img.palette()
    S = Image.new('RGB', (900, 420), (60, 60, 60)); x = y = 0
    for src, ids in ((a, list(range(8, 25))), (b, [19, 20, 21, 22, 23])):
        for i in ids:
            w, h, px = src[i]; im = Image.frombytes('P', (w, h), px); im.putpalette(pal)
            if x + w > 900: x = 0; y += 30
            if h > 100: x = 0; y += 34 if y < 100 else 140
            S.paste(im.convert('RGB'), (x, y)); x += w + 4
    S.resize((1800, 840), Image.NEAREST).save('/tmp/duel.png')

# duel screen overlay (IKBKGND 7): red 武力 labels on the top bars -> WAR, blue 体力 on the stone plates -> Stamina
OVERLAY = [((153, 1, 197, 24), 'WAR', 'red'), ((153, 25, 197, 48), 'WAR', 'red'),
           ((12, 259, 60, 285), 'Stamina', 'blue'), ((684, 399, 732, 425), 'Stamina', 'blue')]

def overlay(imgs, pal, lum):
    import cv2
    w, h, px = imgs[7]; a = np.frombuffer(px, np.uint8).reshape(h, w).copy()
    black = nearest(pal, (0, 0, 0))
    for (x0, y0, x1, y1), lab, col in OVERLAY:
        sub = a[y0:y1, x0:x1]; P = pal[sub]
        m = (P[:, :, 0] > 150) & (P[:, :, 1] < 90) if col == 'red' else (P[:, :, 2] > 150) & (P[:, :, 0] < 90)
        fg = np.bincount(sub[m]).argmax()
        mask = np.zeros((h, w), np.uint8); mask[y0:y1, x0:x1] = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8))
        rgb = pal[a].astype(np.uint8)
        fill = cv2.inpaint(rgb[y0 - 1:y1 + 1, x0 - 1:x1 + 1].copy(), mask[y0 - 1:y1 + 1, x0 - 1:x1 + 1], 3, cv2.INPAINT_TELEA)
        ys, xs = np.where(mask > 0)
        for y, x in zip(ys, xs): a[y, x] = nearest(pal, tuple(int(v) for v in fill[y - y0 + 1, x - x0 + 1]))
        F = ImageFont.truetype(os.path.join(FD, 'tahomabd.ttf'), 13)
        size = 13
        while F.getlength(lab) > x1 - x0 - 2: size -= 1; F = ImageFont.truetype(os.path.join(FD, 'tahomabd.ttf'), size)
        draw(a, lab, (x0, y0, x1 - 1, y1 - 1), fg, black, size=size)
    imgs[7] = (w, h, a.tobytes())

_ikbk = ikbkgnd
def ikbkgnd(imgs, pal, lum):
    _ikbk(imgs, pal, lum); overlay(imgs, pal, lum)
