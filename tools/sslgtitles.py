"""Battle titles of the Tactical Simulation Mode: one picture per word (art/battle_titles/<word>.png) -> SSLG.EN,
and the two EXE tables that place them.

Pictures: 92 px high, width a multiple of 4, palette indices of the game (index 0 = transparent, magenta).
Look: Bitter Black, black letters, cream inner line, tan/green band, black edge. To add a word, draw a PNG in that
style with the palette of an existing one, name it after the word and use it in TITLES."""
import glob, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import s6img
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'art', 'battle_titles')
FIRST_ID = 0x153D                   # image id of the first SSLG picture; the EXE accepts ids up to the original count
TITLES = {                          # battle id (the ids have gaps) -> words
    0: 'Battle of Dingtao',
    1: 'Battle of Baima',
    2: 'Battle of Guandu',
    3: 'Battle of Tong Pass',
    4: 'Battle for Jing Province',
    6: 'Battle for Niuzhu',
    7: 'Battle of Jiangxia',
    8: 'Battle of Chibi',
    9: 'Battle of Ruxu',
    10: 'Battle of Yiling',
    12: 'Battle of Bowang',
    13: 'Battle for Luo Castle',
    14: 'Battle of Mount Dingjun',
    15: 'Southern Campaign',
    16: 'Battle of Qishan',
    18: 'Battle of Jieting',
    19: 'Battle of Wuzhang Plains',
    20: 'Siege of Xiangping',
    21: 'Siege of Shouchun',
    22: 'Conquest of Wu',
}
TITLE_TABLE, EXIT_TABLE = 0x760F40, 0x7620C8     # records of 11 ints: battle, count, index, image, x, y, x2, y2, ?, time, ?
REC, CENTRE, GAP, TOP, HEIGHT = 0x2C, 504, 7, 314, 92

def words():
    return sorted({w for t in TITLES.values() for w in t.split()})

def write(outdir):
    pics = []
    for w in words():
        im = Image.open(os.path.join(ART, w + '.png')); assert im.mode == 'P' and im.height == HEIGHT and im.width % 4 == 0, w
        pics.append((im.width, im.height, im.tobytes()))
    open(os.path.join(outdir, 'SSLG.EN'), 'wb').write(s6img.pack(pics))
    return {w: (FIRST_ID + i, p[0]) for i, (w, p) in enumerate(zip(words(), pics))}

def patch_code(d, ids):
    from patches import fo, put
    for table, leaving in ((TITLE_TABLE, False), (EXIT_TABLE, True)):
        o = fo(d, table); end = fo(d, EXIT_TABLE) if not leaving else fo(d, EXIT_TABLE) + (EXIT_TABLE - TITLE_TABLE)
        for a in range(o, end, REC):
            r = list(struct.unpack_from('<11i', d, a)); text = TITLES[r[0]].split(); old = r[1]
            r[1] = len(text); assert len(text) <= old, TITLES[r[0]]
            if r[2] < len(text):
                total = sum(ids[w][1] for w in text) + GAP * (len(text) - 1)
                r[3] = ids[text[r[2]]][0]
                r[4] = CENTRE - total // 2 + sum(ids[w][1] + GAP for w in text[:r[2]]); r[5] = TOP
                if leaving: r[7] = TOP; r[9] -= old - len(text)      # slides out to x2; words leave one after another
                else: r[6], r[7] = r[4], r[5]
            struct.pack_into('<11i', d, a, *r)
    put(d, 0x47AD3C, b'\x68' + struct.pack('<I', max(i for i, _ in ids.values())), expect=b'\x68' + struct.pack('<I', 0x156E))   # last id
    return len(TITLES)
