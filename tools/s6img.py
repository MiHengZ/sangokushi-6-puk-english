"""Koei S6 image packs: u32 count, count*(u32 off,size,w,h), then pixel data (8bpp, offsets from data start)."""
import struct, sys, os
from PIL import Image
GAME = os.path.join(os.environ.get('RTK6_GAME', '/mnt/user-data/uploads/San6WPK'), '')    # folder with the original game files
def load(path):
    d = open(path, 'rb').read(); n = struct.unpack('<I', d[:4])[0]
    ents = [struct.unpack('<4I', d[4+16*i:20+16*i]) for i in range(n)]
    base = 4 + 16*n
    return d, base, ents
def palette(bmp=None):
    b = open(bmp or GAME + 'setup.S6', 'rb').read(); p = b[54:54+1024]
    return [c for i in range(256) for c in (p[4*i+2], p[4*i+1], p[4*i])]
def sheet(path, out, pal=None, maxw=1600, scale=1):
    d, base, ents = load(path); pal = pal or palette()
    ims = []
    for i, (o, s, w, h) in enumerate(ents):
        if w*h != s or w == 0: ims.append((i, None)); continue
        im = Image.frombytes('P', (w, h), d[base+o:base+o+s]); im.putpalette(pal)
        ims.append((i, im.convert('RGB')))
    from PIL import ImageDraw
    x = y = rowh = 0; pos = []
    for i, im in ims:
        if im is None: continue
        w, h = im.size
        if x + w > maxw: x = 0; y += rowh + 12; rowh = 0
        pos.append((i, im, x, y)); x += w + 4; rowh = max(rowh, h)
    S = Image.new('RGB', (maxw, y + rowh + 12), (40, 40, 40)); g = ImageDraw.Draw(S)
    for i, im, x, yy in pos: S.paste(im, (x, yy + 10)); g.text((x, yy), str(i), fill=(255, 80, 80))
    S.save(out); return len(ents), [e for e in ents[:3]]
if __name__ == '__main__':
    print(sheet(sys.argv[1], sys.argv[2]))

def pack(images):
    """images: list of (w, h, bytes) -> S6 pack bytes"""
    out = [struct.pack('<I', len(images))]; data = b''; tab = b''
    for w, h, px in images:
        assert len(px) == w * h
        tab += struct.pack('<4I', len(data), len(px), w, h); data += px
    return out[0] + tab + data

def unpack(path):
    d, base, ents = load(path)
    return [(w, h, d[base + o:base + o + s]) for o, s, w, h in ents]
