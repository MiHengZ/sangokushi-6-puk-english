"""Dump RTK VI PUK scenario files (SNDATAxx.S6) to a spreadsheet.

  python tools/scndump.py GAME_DIR OUT.xlsx [--names tr/officer_names.csv] [--dict tr/scenario_names.csv]

Field map (offsets inside each record). Confidence: C = confirmed against known officers/cities,
L = likely (pattern fits), ? = meaning unknown (dumped raw so it can be worked out).
"""
import os, sys, csv, struct, argparse
from openpyxl import Workbook
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from s6check import check_all
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

SIZE = 557124
OFF_TABLE, OFF_STRIDE, OFF_COUNT = 0x17d04, 650, 650
FORCE_TABLE, FORCE_STRIDE, FORCE_COUNT = 0x7ef68, 0xc0, 27
CITY_TABLE, CITY_STRIDE, CITY_COUNT = 0x803a8, 104, 51
ITEM_TABLE, ITEM_STRIDE, ITEM_COUNT = 0x838ca, 0x22, 80
RANK_TABLE, RANK_STRIDE, RANK_COUNT = 0x8274a, 0x50, 56

CITY_EN = ['Xiangping', 'Beiping', 'Ji', 'Nanpi', 'Ye', 'Pingyuan', 'Beihai', 'Jinyang', 'Xiapi', 'Xiaopei',
           'Puyang', 'Chenliu', 'Xuchang', 'Qiao', 'Runan', 'Henei', 'Luoyang', "Chang'an", 'Tianshui', 'Anding',
           'Xiliang', 'Wudu', 'Hanzhong', 'Zitong', 'Chengdu', 'Jiangzhou', "Yong'an", 'Jianning', 'Wan', 'Xinye',
           'Xiangyang', 'Jiangling', 'Changsha', 'Lingling', 'Wuling', 'Guiyang', 'Jiangxia', 'Jianye', 'Wu',
           'Kuaiji', 'Shouchun', 'Lujiang', 'Chaisang', 'Nanhai', 'Jiaozhi', 'Wuhuan', 'Xiongnu', 'Qiang',
           'Shanyue', 'Nanman', 'Di']

# file number -> (kind, list number, English title)
SCENARIOS = {
    1: ('Campaign', 1, 'Yellow Turban Rebellion'), 2: ('Campaign', 2, "Dong Zhuo's Ambition"),
    3: ('Campaign', 3, 'Rival Warlords'), 4: ('Campaign', 4, 'Strife in Hebei'),
    5: ('Campaign', 5, 'Sleeping Dragon and Young Phoenix'), 6: ('Campaign', 6, 'Liu Bei, King of Hanzhong'),
    7: ('Campaign', 7, 'A Star Falls at Wuzhang'),
    8: ('Tactical', 1, "The Volunteers' First Battle"), 9: ('Tactical', 2, 'The Campaign against Lu Bu'),
    10: ('Tactical', 3, 'Unification of Hebei'), 11: ('Tactical', 4, 'Emperor Yuan Shu'),
    12: ('Tactical', 5, 'Battle of Chibi'), 13: ('Tactical', 6, "Ma Chao's Revenge"),
    14: ('Tactical', 7, 'The Memorial on the Northern Campaign'), 15: ('Duel', 0, 'Duel'),
    16: ('Campaign', 8, 'The Slaying of Grand Tutor Dong'), 17: ('Campaign', 9, 'Into Shu'),
    18: ('Campaign', 10, 'Death of Emperor Zhaolie'),
    19: ('Tactical', 8, 'The White Horse Chief Clerk'), 20: ('Tactical', 9, 'The Little Conqueror Strikes'),
    21: ('Tactical', 10, 'Driving Out the Yuan'), 22: ('Tactical', 11, 'The Forced Northern Expedition'),
    23: ('Tactical', 12, "Zhuge Dan's Uprising"),
}

POSITION = {0: 'Ruler', 1: 'Prefect', 2: 'Officer'}
STATUS = {0: 'Active', 1: 'Free', 2: 'Undiscovered', 3: 'Standby', 4: 'Captive', 5: 'Dead'}
TASK = {0: 'None', 1: 'Farming', 2: 'Commerce', 3: 'Order', 4: 'Espionage'}
DREAM = {0: 'Royal Aide', 1: 'Righteousness', 2: 'Talent', 3: 'Hegemony', 4: 'Conquest', 5: 'Advancement',
         6: 'Independence', 7: 'Preservation', 8: 'Safety', 9: 'Chivalry', 10: 'Seclusion'}
GROWTH = {0: 'Prodigy', 1: 'Qilin Child', 2: 'Normal', 3: 'Early Bloomer', 4: 'Late Bloomer'}
HEALTH = {0: 'Good', 1: 'Ill', 2: 'Critical'}
ABILITIES = ['Tactics', 'Administration', 'Negotiation', 'Espionage', 'Valor', 'Viceroy']
DUEL = ['Roar', 'Capture', 'Lure', 'Switch', 'Persuade', 'Bluff', 'Deathblow', 'Flank', 'Special', 'First Arrow',
        'Feint', 'Hidden']

# (column, offset, kind, confidence, note). kinds: u16, s16, off (officer slot), city, force, rank, hex,
# map:<dict>, bits:<shift>:<width>[:<dict>], flags:<list>:<mask>
OFFICER_FIELDS = [
    ('Portrait', 0x1e, 'u16', 'C', 'Index into Kaodata.s6'),
    ('Position', 0x20, 'map:POSITION', 'C', 'Ruler / Prefect / Officer'),
    ('Status', 0x22, 'map:STATUS', 'C', 'Active / Free / Undiscovered (needs searching) / Standby (not yet appeared) / Captive / Dead'),
    ('Debut', 0x24, 'u16', 'C', 'Year the officer appears'),
    ('Born', 0x26, 'u16', 'C', 'Birth year'),
    ('Svc since', 0x28, 'u16', 'C', 'Year service began (Svc = current year - this + 1)'),
    ('Infiltr. since', 0x2a, 'u16', 'L', 'Year an infiltration began (= scenario year in stock files)'),
    ('Force', 0x2c, 'force', 'C', 'Faction index, -1 = none'),
    ('Force (Infiltr.)', 0x2e, 'force', 'L', 'Faction an infiltrator really serves'),
    ('LDR', 0x30, 'u16', 'C', 'Leadership potential (0-110; screen shows less for young late bloomers)'),
    ('WAR', 0x32, 'u16', 'C', 'War potential'), ('INT', 0x34, 'u16', 'C', 'Intelligence potential'),
    ('POL', 0x36, 'u16', 'C', 'Politics potential'), ('CHR', 0x38, 'u16', 'C', 'Charisma potential'),
    ('LOY', 0x44, 'u16', 'C', 'Loyalty'),
    ('VIG', 0x46, 'u16', 'L', 'Vigour'),
    ('Dom. Exp.', 0x48, 'u16', 'C', 'Domestic experience (equal to Mil. Exp. in every stock record)'),
    ('Mil. Exp.', 0x4a, 'u16', 'C', 'Military experience'),
    ('Location', 0x4c, 'city', 'C', 'Current city'),
    ('Corps', 0x4e, 's16', 'L', 'Corps number, -1 = none'),
    ('Relatives', 0x50, 'off', 'C', 'Family id: one member slot shared by the whole family'),
    ('Parent', 0x52, 'off', 'C', 'Values above 649 = parent outside the officer table'),
    ('Compat.', 0x54, 'u16', 'C', 'Compatibility 1-149'),
    ('Discontent', 0x56, 'u16', 'L', '0 in stock files'),
    ('Dream', 0x58, 'map:DREAM', 'C', ''),
    ('Infiltr. Time', 0x5a, 'u16', 'L', '0 in stock files'),
    ('Captive Time', 0x5c, 'u16', 'L', '0 in stock files'),
    ('Force (Search)', 0x5e, 'force', 'L', ''),
    ('Search Time', 0x60, 'u16', 'L', '0 in stock files'),
    ('Task', 0x62, 'map:TASK', 'C', ''),
    ('0x64 city', 0x64, 'city', '?', 'A city; unused in stock files'),
    ('0x66', 0x66, 'u16', '?', 'Unused in stock files'),
    ('Devoted to', 0x68, 'off', 'L', 'Never leaves this lord (Guan Yu/Zhang Fei -> Liu Bei)'),
    ('Disliked', 0x6a, 'off', 'C', ''),
    ('Debut City', 0x6c, 'city', 'C', 'Where a free / future officer appears'),
    ('Debut Lord', 0x6e, 'off', 'L', 'Ruler a future officer starts serving'),
    ('Next Officer', 0x70, 'off', 'L', 'Unused in stock files'),
    ('Gen. Rank', 0x72, 'rank', 'C', 'Index into the rank table'),
    ('Liked', 0x74, 'off', 'L', 'Liu Bei -> Guan Yu, Guan Yu -> Zhang Fei'),
    ('Duty', 0x76, 'bits:0:4', 'C', '0-15 (Lu Bu 0, Guan Yu 15)'),
    ('Ambition', 0x76, 'bits:4:4', 'C', '0-15 (Cao Cao, Lu Bu 15)'),
    ('Composure', 0x76, 'bits:8:3', 'C', '0-7 (Zhuge Liang 7, Lu Bu 0)'),
    ('Bravery', 0x76, 'bits:11:3', 'C', '0-7'),
    ('Tribe', 0x76, 'bits:14:1', 'C', '1 = tribal officer'),
    ('Female', 0x76, 'bits:15:1', 'C', '1 = female (only Lady Zhurong)'),
    ('Hawkishness', 0x78, 'bits:0:3', 'C', '0-7'),
    ('Health', 0x78, 'bits:3:3:HEALTH', 'C', ''),
    ('Growth', 0x78, 'bits:6:3:GROWTH', 'C', 'Late bloomers start well below their potential'),
    ('Lifespan', 0x78, 'bits:9:3', 'L', '0-7'),
    ('Abilities', 0x7a, 'flags:ABILITIES:0', 'C', 'Tactics, Administration, Negotiation, Espionage, Valor, Viceroy'),
    ('Flag 0x7A.11', 0x7a, 'bits:11:1', '?', 'Set for Yuan Shao, Yuan Shu, He Jin, Hua Xiong ...'),
    ('Duel Tactics', 0x7e, 'flags:DUEL:0', 'C', 'Learned duel tactics (Liu Bei: Roar, Lure, Flank)'),
    ('Checksum', 0x288, 'hex', 'C', 'Recomputed by tools/s6check.py'),
]
CITY_FIELDS = [
    ('Owner', 0x0e, 'force', 'C', ''), ('Prefect', 0x10, 'off', 'C', 'Xuchang -> Cao Cao, Xinye -> Liu Bei'),
    ('Population', 0x12, 'u16', 'L', '0-30000'),
    ('Farming', 0x14, 'u16', 'L', ''), ('Farming lv', 0x16, 'u16', 'L', '0-10, sets max farming?'),
    ('Commerce', 0x18, 'u16', 'L', ''), ('Commerce lv', 0x1a, 'u16', 'L', '0-10'),
    ('Order', 0x1c, 'u16', 'L', '0-100'),
] + [(t, o, 'u16', 'L', 'Troop type stock') for t, o in zip(
    ['Infantry', 'Cavalry', 'Mountain', 'Navy', 'Tribal', 'Armored Cav.', 'Shanyue'], range(0x1e, 0x2c, 2))] + [
    ('Size', 0x2e, 'u16', 'C', '1-4'), ('Climate', 0x30, 'u16', 'C', '0-6'),
] + [('0x%02X' % o, o, 'u16', '?', '') for o in (0x32, 0x34, 0x36, 0x38, 0x3a, 0x3c, 0x3e, 0x40)] + [
    ('0x42', 0x42, 'hex', '?', ''), ('0x44', 0x44, 'hex', '?', 'Bit mask'), ('0x46', 0x46, 'hex', '?', ''),
    ('0x48', 0x48, 'u16', '?', '0-6'), ('0x4A', 0x4a, 'u16', '?', '0-3'), ('0x4C', 0x4c, 'u16', '?', '0-6'),
    ('0x4E', 0x4e, 'off', '?', 'Same as Prefect in stock files'), ('0x50', 0x50, 'off', '?', ''),
    ('Checksum', 0x66, 'hex', 'C', ''),
]
FORCE_FIELDS = [
    ('Ruler', 0x0a, 'off', 'C', ''), ('Gold', 0x0c, 'u32', 'C', '0-3,000,000'), ('Food', 0x10, 'u32', 'C', '0-3,000,000'),
    ('Capital', 0x8a, 'city', 'C', 'Cao Cao -> Xuchang, Liu Bei -> Xinye'),
    ('Advisor?', 0x96, 'off', '?', 'Sun Quan -> Zhang Zhao'),
    ('0x86', 0x86, 'u16', '?', '3-20'), ('0x88', 0x88, 'u16', '?', '0-100'), ('0x8C', 0x8c, 's16', '?', ''),
    ('0x8E', 0x8e, 's16', '?', ''), ('0xA6', 0xa6, 's16', '?', ''), ('0xA8', 0xa8, 'u16', '?', ''),
] + [('Rel %d' % k, 0x14 + 2 * k, 'u16', 'L', 'Relation with faction %d (0 on the diagonal)' % k) for k in range(27)] + [
    ('Checksum', 0xbe, 'hex', 'C', '')]
ITEM_FIELDS = [
    ('Owner', 0x10, 'off', 'L', 'Green Dragon Blade -> Guan Yu'), ('Type', 0x12, 'u16', '?', '8 = empty slot'),
    ('0x14', 0x14, 'u16', '?', 'Bonus?'), ('0x16', 0x16, 'u16', '?', 'Bonus?'), ('0x18', 0x18, 'u16', '?', 'Bonus?'),
    ('0x1A', 0x1a, 'u16', '?', ''), ('0x1C', 0x1c, 's16', '?', ''), ('Checksum', 0x20, 'hex', 'C', ''),
]


def cstr(b):
    z = b.find(b'\0')
    return b[:z if z >= 0 else len(b)].decode('cp932', 'replace').strip()


class Names:
    def __init__(s, names_csv, dict_csv):
        s.off = {}
        if names_csv and os.path.exists(names_csv):
            for r in csv.DictReader(open(names_csv, encoding='utf-8-sig')):
                s.off[int(r['slot'])] = ' '.join(x for x in (r['family'], r['given']) if x)
        s.dic = {}
        if dict_csv and os.path.exists(dict_csv):
            for r in csv.DictReader(open(dict_csv, encoding='utf-8-sig')):
                s.dic[(r['table'], r['japanese'])] = r['english']


def decode(rec, off, kind, ctx):
    if kind == 'u32': return struct.unpack_from('<I', rec, off)[0]
    v = struct.unpack_from('<H', rec, off)[0]
    if kind.startswith('bits:'):
        p = kind.split(':'); x = (v >> int(p[1])) & ((1 << int(p[2])) - 1)
        return '%d %s' % (x, globals()[p[3]].get(x, '')) if len(p) > 3 else x
    if kind.startswith('flags:'):
        p = kind.split(':'); names = globals()[p[1]]
        return ', '.join(n for k, n in enumerate(names) if v >> (int(p[2]) + k) & 1)
    if kind == 'u16': return v
    if kind == 's16': return v - 0x10000 if v >= 0x8000 else v
    if kind == 'hex': return '%04X' % v
    if v == 0xffff: return ''
    if kind == 'off': return '%d %s' % (v, ctx['names'].off.get(v, '')) if v < OFF_COUNT else v
    if kind == 'city': return CITY_EN[v] if v < len(CITY_EN) else v
    if kind == 'force': return '%d %s' % (v, ctx['forces'].get(v, '')) if v < FORCE_COUNT else v
    if kind == 'rank': return ctx['ranks'][v] if v < len(ctx['ranks']) else v
    if kind.startswith('map:'): return '%d %s' % (v, globals()[kind[4:]].get(v, ''))
    raise ValueError(kind)


def scenario_files(game):
    out = {}
    for f in os.listdir(game):
        l = f.lower()
        if l.startswith('sndata') and l.endswith('.s6') and l[6:8].isdigit():
            out[int(l[6:8])] = os.path.join(game, f)
    return dict(sorted(out.items()))


def build(game, out, names):
    wb = Workbook(); hdr = Font(name='Arial', bold=True, color='FFFFFF'); body = Font(name='Arial', size=10)
    fill = PatternFill('solid', start_color='44546A'); unk = PatternFill('solid', start_color='F2F2F2')

    def sheet(title, cols, rows, conf=None):
        ws = wb.create_sheet(title); ws.append(cols)
        for c in ws[1]: c.font = hdr; c.fill = fill; c.alignment = Alignment(vertical='center')
        for r in rows: ws.append(r)
        for row in ws.iter_rows(min_row=2):
            for c in row: c.font = body
        if conf:
            for i, k in enumerate(conf):
                if k == '?':
                    for c in ws.iter_cols(min_col=i + 1, max_col=i + 1, min_row=1, max_row=1): c[0].fill = PatternFill('solid', start_color='808080')
        for i, col in enumerate(cols, 1):
            w = max([len(str(col))] + [len(str(ws.cell(r, i).value or '')) for r in range(2, min(ws.max_row, 300) + 1)])
            ws.column_dimensions[get_column_letter(i)].width = min(max(w + 2, 6), 40)
        ws.freeze_panes = 'C2'; ws.auto_filter.ref = ws.dimensions
        return ws

    files = scenario_files(game)
    srows, orows, crows, frows, irows = [], [], [], [], []
    for n, path in files.items():
        B = open(path, 'rb').read()
        if len(B) != SIZE: print('skip', path, len(B)); continue
        kind, num, title = SCENARIOS.get(n, ('?', 0, ''))
        year, month, sid = struct.unpack_from('<3H', B, 0)
        bad = check_all(B)
        srows.append([n, os.path.basename(path), kind, num, title, year, month, sid, 'OK' if not bad else '%d bad' % len(bad)])
        tag = '%02d %s' % (n, title)
        ranks = []
        for i in range(RANK_COUNT):
            jp = cstr(B[RANK_TABLE + i * RANK_STRIDE:][:6]); ranks.append(names.dic.get(('RANK', jp), jp))
        forces = {}
        for i in range(FORCE_COUNT):
            r = B[FORCE_TABLE + i * FORCE_STRIDE:][:FORCE_STRIDE]; ru = struct.unpack_from('<H', r, 0x0a)[0]
            forces[i] = names.off.get(ru, '') if ru < OFF_COUNT else ''
        ctx = {'names': names, 'forces': forces, 'ranks': ranks}
        for i in range(OFF_COUNT):
            r = B[OFF_TABLE + i * OFF_STRIDE:][:OFF_STRIDE]
            jp = cstr(r[0:6]) + cstr(r[6:12])
            orows.append([tag, i, names.off.get(i, ''), jp, cstr(r[12:18])] + [decode(r, o, k, ctx) for _, o, k, _, _ in OFFICER_FIELDS])
        for i in range(CITY_COUNT):
            r = B[CITY_TABLE + i * CITY_STRIDE:][:CITY_STRIDE]
            crows.append([tag, i, CITY_EN[i], cstr(r[0:6])] + [decode(r, o, k, ctx) for _, o, k, _, _ in CITY_FIELDS])
        for i in range(FORCE_COUNT):
            r = B[FORCE_TABLE + i * FORCE_STRIDE:][:FORCE_STRIDE]
            if struct.unpack_from('<H', r, 0x0a)[0] == 0xffff: continue
            frows.append([tag, i] + [decode(r, o, k, ctx) for _, o, k, _, _ in FORCE_FIELDS])
        for i in range(ITEM_COUNT):
            r = B[ITEM_TABLE + i * ITEM_STRIDE:][:ITEM_STRIDE]; jp = cstr(r[:15])
            irows.append([tag, i, names.dic.get(('ITEM', jp), ''), jp] + [decode(r, o, k, ctx) for _, o, k, _, _ in ITEM_FIELDS])

    wb.remove(wb.active)
    ws = wb.create_sheet('Legend')
    ws.append(['RTK VI PUK scenario dump (tools/scndump.py). Read-only view of the stock SNDATA files.'])
    ws.append(['Confidence: C = confirmed against known officers/cities, L = likely, ? = unknown (grey header, dumped raw).'])
    ws.append(['Every table carries per-record checksums (tools/s6check.py); edited files must be re-checksummed or the game refuses them.'])
    ws.append(['Officer slots 550-649 are empty editor slots. Relation fields show "slot name"; blank = none (FFFF).'])
    ws.append([])
    ws.append(['Table', 'Column', 'Offset', 'Confidence', 'Note'])
    for tname, fields, base in (('Officers', OFFICER_FIELDS, OFF_TABLE), ('Cities', CITY_FIELDS, CITY_TABLE),
                                ('Factions', FORCE_FIELDS, FORCE_TABLE), ('Items', ITEM_FIELDS, ITEM_TABLE)):
        for col, o, k, c, note in fields: ws.append([tname, col, '+0x%02X' % o, c, note])
    ws.append([]); ws.append(['Layout', 'Header (year, month, id)', '0x00000', 'C', 'Rest of 0x0-0x17D03 not mapped yet'])
    for t, o, d in (('Officers', OFF_TABLE, '650 x 650 bytes'), ('Factions', FORCE_TABLE, '27 x 0xC0'),
                    ('Cities', CITY_TABLE, '51 x 104 (45 cities + 6 tribes)'), ('Provinces', 0x81860, '14 x 22'),
                    ('Battle locations', 0x81994, '117 x 30'), ('Ranks', RANK_TABLE, '56 x 0x50'),
                    ('Items', ITEM_TABLE, '80 x 0x22')):
        ws.append(['Layout', t, '0x%05X' % o, 'C', d])
    for row in ws.iter_rows():
        for c in row: c.font = Font(name='Arial', size=10, bold=(c.row == 6))
    for col, w in zip('ABCDE', (12, 26, 10, 11, 80)): ws.column_dimensions[col].width = w

    sheet('Scenarios', ['File no.', 'File', 'Kind', 'List no.', 'Title', 'Year', 'Month', 'Header id', 'Checksums'], srows)
    sheet('Officers', ['Scenario', 'Slot', 'Name', 'Japanese', 'Courtesy (jp)'] + [f[0] for f in OFFICER_FIELDS], orows,
          ['', '', '', '', ''] + [f[3] for f in OFFICER_FIELDS])
    sheet('Cities', ['Scenario', 'Index', 'City', 'Japanese'] + [f[0] for f in CITY_FIELDS], crows,
          ['', '', '', ''] + [f[3] for f in CITY_FIELDS])
    sheet('Factions', ['Scenario', 'Index'] + [f[0] for f in FORCE_FIELDS], frows, ['', ''] + [f[3] for f in FORCE_FIELDS])
    sheet('Items', ['Scenario', 'Slot', 'Name', 'Japanese'] + [f[0] for f in ITEM_FIELDS], irows,
          ['', '', '', ''] + [f[3] for f in ITEM_FIELDS])
    wb.save(out)
    print('scenarios %d, officer rows %d, cities %d, factions %d, items %d -> %s' % (len(srows), len(orows), len(crows), len(frows), len(irows), out))


if __name__ == '__main__':
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    ap = argparse.ArgumentParser()
    ap.add_argument('game'); ap.add_argument('out')
    ap.add_argument('--names', default=os.path.join(root, 'tr', 'officer_names.csv'))
    ap.add_argument('--dict', default=os.path.join(root, 'tr', 'scenario_names.csv'))
    a = ap.parse_args()
    build(a.game, a.out, Names(a.names, a.dict))
