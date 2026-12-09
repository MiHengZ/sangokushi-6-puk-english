"""City labels: locate the TOSHI.S6 label sprites (0-50) on the season maps, paint them out, draw English."""
import sys, os, struct
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s6img
UP = '/mnt/user-data/uploads/San6WPK/'
NAMES = ['Xiangping','Beiping','Ji','Nanpi','Ye','Pingyuan','Beihai','Jinyang','Xiapi','Xiaopei','Puyang','Chenliu',
 'Xuchang','Qiao','Runan','Henei','Luoyang',"Chang'an",'Tianshui','Anding','Xiliang','Wudu','Hanzhong','Zitong',
 'Chengdu','Jiangzhou',"Yong'an",'Jianning','Wan','Xinye','Xiangyang','Jiangling','Changsha','Lingling','Wuling',
 'Guiyang','Jiangxia','Jianye','Wu','Kuaiji','Shouchun','Lujiang','Chaisang','Nanhai','Jiaozhi','Wuhuan','Xiongnu',
 'Qiang','Shanyue','Nanman','Di']
def labels():
    d, b, e = s6img.load(UP + 'TOSHI.S6'); out = []
    for i in range(51):
        o, s, w, h = e[i]; out.append(np.frombuffer(d[b+o:b+o+s], np.uint8).reshape(h, w))
    return out
def locate(mapfile):
    m = np.array(Image.open(UP + mapfile)); L = labels(); pos = []
    for i, lab in enumerate(L):
        mask = (lab != lab[0, 0])          # corner = transparent key
        best = None
        H, W = m.shape; h, w = lab.shape
        # compare label glyph pixels: count matches of exact palette index over mask, brute force via cv2 on equality maps
        for v in np.unique(lab[mask])[:1]: pass
        ref = lab.astype(np.float32); msk = mask.astype(np.uint8)
        res = cv2.matchTemplate(m.astype(np.float32), ref, cv2.TM_SQDIFF, mask=msk.astype(np.float32))
        mn, _, loc, _ = cv2.minMaxLoc(res)
        pos.append((loc[0], loc[1], mn / max(1, msk.sum())))
    return pos
if __name__ == '__main__':
    for i, p in enumerate(locate(sys.argv[1])): print(i, NAMES[i], p)

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts')
POS_VA = 0x727150      # int32 (x, y) top-left of each 32x16 city label (51 entries), read by 0x6724b6

def text_mask(name, font):
    F = ImageFont.truetype(os.path.join(FONTS, font[0]), font[1])
    w = int(np.ceil(F.getlength(name))) + 2; h = 16
    im = Image.new('L', (w, h)); g = ImageDraw.Draw(im); g.fontmode = '1'
    asc, desc = F.getmetrics(); g.text((1, (h - asc - desc) // 2 + 1), name, font=F, fill=255)
    a = np.array(im) > 0
    cols = np.where(a.any(0))[0]; a = a[:, cols[0]:cols[-1] + 1]
    return np.pad(a, ((0, 0), (1, 1)))            # 1 px margin each side for the outline

def nearest_index(pal, rgb):
    d = ((pal[None, :, :].astype(np.int32) - rgb[:, None, :].astype(np.int32)) ** 2).sum(2)
    return d.argmin(1).astype(np.uint8)

def new_label_layout(font=('tahomabd.ttf', 11)):
    """per city: (mask, new top-left x, y). Width made even so it centres on the old 32-px label."""
    import struct as _s
    out = []
    for i, nm in enumerate(NAMES):
        m = text_mask(nm, font)
        out.append(m)
    # every label gets the same width (widest name, rounded up to a multiple of 4): the game reuses one
    # sprite and its saved-background buffer when the highlight moves between cities, so sizes must match
    W = -(-max(m.shape[1] for m in out) // 4) * 4
    return [np.pad(m, ((0, 0), ((W - m.shape[1]) // 2, W - m.shape[1] - (W - m.shape[1]) // 2))) for m in out]

def repaint_map(mapfile, positions, masks, out):
    im = Image.open(UP + mapfile); idx = np.array(im)
    pal = np.array(im.getpalette()[:768], np.uint8).reshape(256, 3)
    rgb = pal[idx]; L = labels()
    hole = np.zeros(idx.shape, np.uint8)
    for (x, y), lab in zip(positions, L):
        g = (lab != 0).astype(np.uint8)
        hole[y:y + 16, x:x + 32] |= cv2.dilate(g, np.ones((5, 5), np.uint8))
    fill = cv2.inpaint(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), hole, 3, cv2.INPAINT_TELEA)
    fill = cv2.cvtColor(fill, cv2.COLOR_BGR2RGB)
    ys, xs = np.where(hole > 0)
    idx[ys, xs] = nearest_index(pal, fill[ys, xs])
    white = nearest_index(pal, np.array([[255, 255, 255]]))[0]; black = nearest_index(pal, np.array([[0, 0, 0]]))[0]
    for (x, y), m in zip(positions, masks):
        w = m.shape[1]; nx = x + 16 - w // 2
        ring = cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~m
        sub = idx[y:y + 16, nx:nx + w]
        sub[ring[:sub.shape[0], :sub.shape[1]]] = black; sub[m[:sub.shape[0], :sub.shape[1]]] = white
    raw = open(UP + mapfile, 'rb').read(); off = int.from_bytes(raw[10:14], 'little')
    body = np.ascontiguousarray(idx[::-1]).tobytes()          # 1008 px rows: already 4-byte aligned
    open(out, 'wb').write(raw[:off] + body + raw[off + len(body):])
    return out

def build_all(exe, outdir, font=('tahomabd.ttf', 11)):
    """Writes MAINxxx.EN maps and TOSHI.EN into outdir; patches label positions in exe (bytearray, unpacked image)."""
    import struct as _s
    P = [_s.unpack_from('<ii', exe, 0x327150 + 8 * i) for i in range(51)]
    M = new_label_layout(font)
    for f in ('MAINSPR', 'MAINSMR', 'MAINAUT', 'MAINWIN'):
        src = [x for x in os.listdir(UP) if x.upper() == f + '.S6'][0]
        repaint_map(src, P, M, os.path.join(outdir, f + '.EN'))
    imgs = s6img.unpack(UP + 'TOSHI.S6')
    for i, m in enumerate(M):
        h, w = m.shape; imgs[i] = (w, h, (m.astype(np.uint8) * 22).tobytes())
    import toshibtn; toshibtn.apply(imgs)
    open(os.path.join(outdir, 'TOSHI.EN'), 'wb').write(s6img.pack(imgs))
    for i, ((x, y), m) in enumerate(zip(P, M)):
        _s.pack_into('<i', exe, 0x327150 + 8 * i, x + 16 - m.shape[1] // 2)
    return len(M)
