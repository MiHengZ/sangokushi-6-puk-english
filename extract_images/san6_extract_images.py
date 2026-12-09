#!/usr/bin/env python3
"""
San6WPK image extractor
=======================
Extracts every image asset of Sangokushi VI with Power Up Kit (Steam, San6WPK)
into PNG files, sorted by category.

Usage:
    python san6_extract_images.py "D:\\SteamLibrary\\steamapps\\common\\San6WPK" [output folder]

  - Only needs Python 3 (no extra packages).
  - The game files are only read, never changed.
  - Default output folder: "San6WPK_images" next to this script.
  - Options:
      --no-transparency   keep the magenta background of sprites instead of
                          making it transparent
      --include-en        also extract the English patch's .EN image files
                          (into "<name>_EN" folders next to the originals)

What it reads:
  - Image packs (*.S6): a table of 8-bit pictures using the game palette.
  - Full-screen pictures (*.S6 that are really 8-bit BMP files, 1008x720).
  - Bitmaps, icons and cursors inside San6WPK.exe.
"""
import os, re, struct, sys, zlib

# --------------------------------------------------------------------------------------------
# Where each file goes: (folder, file names or patterns, kind)
#   kind: 'photo'  = pack, saved without transparency
#         'sprite' = pack, palette index 0 (magenta) saved as transparent
#         'bmp'    = full-screen BMP picture
CATEGORIES = [
    ('portraits/officers',              ['Kaodata.s6'],                                  'photo'),
    ('events/scenes',                   ['SUTIRU.S6'],                                   'photo'),
    ('events/backgrounds',              ['BGCOLOR.S6', 'BGSENGA.S6'],                    'photo'),
    ('events/figures',                  ['KIHONDP.S6', r're:S\dKDP\.S6', r're:TDP\d\.S6'], 'sprite'),
    ('events/props',                    ['KOMONO.S6', 'SKOMONO.S6'],                     'sprite'),
    ('items',                           ['ITEMDATA.S6'],                                 'photo'),
    ('screens/title_and_seasons',       ['setup.S6', r're:main(spr|smr|aut|win)\.S6'],   'bmp'),
    ('screens/endings',                 [r're:win_hai\d\.s6', '1998end.s6'],             'bmp'),
    ('battle/field_maps',               [r're:senjou\d+\.s6'],                           'bmp'),
    ('battle/siege_maps',               [r're:shiro\d+\.s6'],                            'bmp'),
    ('battle/units_and_icons',          ['HEXUNIT.S6'],                                  'sprite'),
    ('battle/map_objects_and_effects',  ['MAPCHIP.S6'],                                  'sprite'),
    ('battle/tactical_sim_titles',      ['SSLG.S6'],                                     'sprite'),
    ('strategy/city_panel',             ['TOSHI.S6'],                                    'sprite'),
    ('strategy/minimap',                ['MIDLEMAP.S6'],                                 'photo'),
    ('interface/textures',              ['TILE.S6', 'TILE2.S6'],                         'photo'),
    ('duel/backgrounds',                ['ikbkgnd.s6'],                                  'photo'),
    ('duel/cut_ins',                    ['ikcutin.s6'],                                  'photo'),
    ('duel/effects',                    ['ikeffect.s6'],                                 'sprite'),
    ('duel/motions',                    ['ikmotion.s6'],                                 'sprite'),
    ('duel/interface',                  ['IKMODE.S6'],                                   'sprite'),
]
EXE_FOLDER = 'interface/exe_resources'
OTHER_FOLDER = 'other'          # image packs not listed above (if any)

# --------------------------------------------------------------------------------------------
# PNG writer (8-bit palette, optional transparent index 0)

def write_png(path, w, h, pixels, palette, transparent0=False):
    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    raw = b''.join(b'\0' + pixels[y * w:(y + 1) * w] for y in range(h))
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 3, 0, 0, 0))
    png += chunk(b'PLTE', bytes(palette))
    if transparent0:
        png += chunk(b'tRNS', b'\0')
    png += chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')
    with open(path, 'wb') as f:
        f.write(png)

# --------------------------------------------------------------------------------------------
# Game formats

def game_palette(game):
    """256 RGB colours: Palette.S6 (3 Windows LOGPALETTEs, all equal) or, failing that, setup.S6"""
    p = find(game, 'Palette.S6')
    if p:
        d = open(p, 'rb').read()
        if len(d) >= 1028 and d[:2] == b'\x00\x03':
            return [c for i in range(256) for c in d[4 + 4 * i:7 + 4 * i]]
    p = find(game, 'setup.S6')
    d = open(p, 'rb').read()
    return [c for i in range(256) for c in (d[56 + 4 * i], d[55 + 4 * i], d[54 + 4 * i])]

def read_pack(data):
    """-> list of (w, h, pixels) or None if this is not an image pack"""
    if len(data) < 4:
        return None
    n = struct.unpack_from('<I', data)[0]
    base = 4 + 16 * n
    if n == 0 or n > 20000 or base > len(data):
        return None
    out = []
    for i in range(n):
        o, s, w, h = struct.unpack_from('<4I', data, 4 + 16 * i)
        if base + o + s > len(data) or w * h != s:
            return None
        out.append((w, h, data[base + o:base + o + s]))
    return out

def read_bmp8(data):
    """8-bit BMP -> (w, h, top-down pixels, palette)"""
    if data[:2] != b'BM':
        return None
    off = struct.unpack_from('<I', data, 10)[0]
    hsz, w, h, _, bpp = struct.unpack_from('<IiiHH', data, 14)
    if bpp != 8:
        return None
    ncol = struct.unpack_from('<I', data, 46)[0] or 256
    pal = [0] * 768
    for i in range(ncol):
        b, g, r = data[14 + hsz + 4 * i:17 + hsz + 4 * i]
        pal[3 * i:3 * i + 3] = (r, g, b)
    stride = (w + 3) & ~3
    rows = [data[off + y * stride:off + y * stride + w] for y in range(abs(h))]
    if h > 0:
        rows.reverse()
    return w, abs(h), b''.join(rows), pal

# --------------------------------------------------------------------------------------------
# Exe resources (bitmaps -> .bmp, icons -> .ico, cursors -> .cur)

def exe_resources(exe):
    d = open(exe, 'rb').read()
    pe = struct.unpack_from('<I', d, 0x3c)[0]
    opt = pe + 24
    magic = struct.unpack_from('<H', d, opt)[0]
    rsrc_rva = struct.unpack_from('<I', d, opt + (112 if magic == 0x10b else 128))[0]
    nsec = struct.unpack_from('<H', d, pe + 6)[0]
    so = opt + struct.unpack_from('<H', d, pe + 20)[0]
    secs = [struct.unpack_from('<8sIIII', d, so + 40 * i) for i in range(nsec)]
    def off(rva):
        for _, vs, va, rs, ra in secs:
            if va <= rva < va + max(vs, rs):
                return rva - va + ra
    root = off(rsrc_rva)
    def entries(o):
        nn, ni = struct.unpack_from('<HH', d, root + o + 12)
        for i in range(nn + ni):
            idn, sub = struct.unpack_from('<II', d, root + o + 16 + 8 * i)
            if idn & 0x80000000:
                p = root + (idn & 0x7fffffff); ln = struct.unpack_from('<H', d, p)[0]
                idn = d[p + 2:p + 2 + 2 * ln].decode('utf-16le')
            yield idn, sub
    res = {}
    for t, o1 in entries(0):
        for name, o2 in entries(o1 & 0x7fffffff):
            for lang, o3 in entries(o2 & 0x7fffffff):
                rva, size = struct.unpack_from('<II', d, root + o3)
                res.setdefault(t, {})[name] = d[off(rva):off(rva) + size]
    return res

def save_exe_resources(exe, outdir):
    res = exe_resources(exe)
    n = 0
    os.makedirs(outdir, exist_ok=True)
    for name, b in res.get(2, {}).items():                         # RT_BITMAP
        hsz, w, h, _, bpp = struct.unpack_from('<IiiHH', b, 0)
        ncol = struct.unpack_from('<I', b, 32)[0] or (1 << bpp if bpp <= 8 else 0)
        pix_off = 14 + hsz + 4 * ncol
        hdr = b'BM' + struct.pack('<IHHI', 14 + len(b), 0, 0, pix_off)
        open(os.path.join(outdir, 'bitmap_%s.bmp' % name), 'wb').write(hdr + b)
        n += 1
    for kind, group_t, item_t, ext in (('icon', 14, 3, 'ico'), ('cursor', 12, 1, 'cur')):
        for name, g in res.get(group_t, {}).items():
            _, typ, cnt = struct.unpack_from('<HHH', g, 0)
            items = []
            for i in range(cnt):
                e = g[6 + 14 * i:20 + 14 * i]
                rid = struct.unpack_from('<H', e, 12)[0]
                data = res.get(item_t, {}).get(rid)
                if data is None:
                    continue
                if kind == 'cursor':        # cursor resource starts with its hotspot (2 x u16)
                    hx, hy = struct.unpack_from('<HH', data, 0); data = data[4:]
                    w, h2 = struct.unpack_from('<HH', e, 0)
                    dirent = struct.pack('<BBBBHHI', w & 0xff, (h2 // 2) & 0xff, 0, 0, hx, hy, len(data))
                else:
                    dirent = e[:8] + struct.pack('<I', len(data))
                items.append((dirent, data))
            if not items:
                continue
            o = 6 + 16 * len(items)
            out = struct.pack('<HHH', 0, typ, len(items))
            for dirent, data in items:
                out += dirent + struct.pack('<I', o); o += len(data)
            out += b''.join(data for _, data in items)
            open(os.path.join(outdir, '%s_%s.%s' % (kind, name, ext)), 'wb').write(out)
            n += 1
    return n

# --------------------------------------------------------------------------------------------

def find(game, name):
    for f in os.listdir(game):
        if f.lower() == name.lower():
            return os.path.join(game, f)

def matches(fname, pattern):
    if pattern.startswith('re:'):
        return re.fullmatch(pattern[3:], fname, re.I) is not None
    return fname.lower() == pattern.lower()

def natural(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)', s)]

def main(argv):
    args = [a for a in argv if not a.startswith('--')]
    transparency = '--no-transparency' not in argv
    include_en = '--include-en' in argv
    if not args:
        print(__doc__)
        return 1
    game = args[0]
    out = args[1] if len(args) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'San6WPK_images')
    if not os.path.isdir(game) or not find(game, 'setup.S6'):
        print('Not the San6WPK game folder: %s' % game)
        return 1
    pal = game_palette(game)
    files = sorted((f for f in os.listdir(game) if os.path.isfile(os.path.join(game, f))), key=natural)
    used = set(); total = 0

    def extract(fname, folder, kind, label):
        nonlocal total
        data = open(os.path.join(game, fname), 'rb').read()
        if kind == 'bmp':
            r = read_bmp8(data)
            if not r:
                return 0
            w, h, px, p = r
            os.makedirs(os.path.join(out, folder), exist_ok=True)
            write_png(os.path.join(out, folder, label + '.png'), w, h, px, p)
            total += 1
            return 1
        imgs = read_pack(data)
        if imgs is None:
            return 0
        sub = os.path.join(out, folder, label)
        os.makedirs(sub, exist_ok=True)
        digits = max(3, len(str(len(imgs) - 1)))
        for i, (w, h, px) in enumerate(imgs):
            if w and h:
                write_png(os.path.join(sub, '%s_%0*d.png' % (label, digits, i)), w, h, px, pal,
                          transparent0=(transparency and kind == 'sprite'))
        total += len(imgs)
        return len(imgs)

    for folder, patterns, kind in CATEGORIES:
        for f in files:
            if not any(matches(f, p) for p in patterns):
                continue
            used.add(f.lower())
            label = os.path.splitext(f)[0]
            n = extract(f, folder, kind, label)
            print('%-34s %-14s %5d image(s)' % (folder, f, n))
            if include_en:
                en = find(game, label + '.EN')
                if en:
                    n = extract(os.path.basename(en), folder, kind, label + '_EN')
                    print('%-34s %-14s %5d image(s)' % (folder, os.path.basename(en), n))

    # any other image pack we don't know about yet
    for f in files:
        if f.lower() in used or not f.lower().endswith('.s6'):
            continue
        data = open(os.path.join(game, f), 'rb').read()
        if data[:2] == b'BM' and read_bmp8(data):
            n = extract(f, OTHER_FOLDER, 'bmp', os.path.splitext(f)[0])
        elif read_pack(data):
            n = extract(f, OTHER_FOLDER, 'photo', os.path.splitext(f)[0])
        else:
            continue
        print('%-34s %-14s %5d image(s)' % (OTHER_FOLDER, f, n))

    exe = find(game, 'San6WPK.exe')
    if exe:
        n = save_exe_resources(exe, os.path.join(out, EXE_FOLDER))
        total += n
        print('%-34s %-14s %5d file(s)' % (EXE_FOLDER, 'San6WPK.exe', n))

    print('\nDone: %d images in %s' % (total, out))
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
