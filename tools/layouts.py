"""Per-dialog English layouts. Each entry: dialog id -> function(d) applying the new layout."""
import dlglayout as L

def officer_info_262(d):
    """武将情報 (officer detail). Original 188 DLU wide.
    Top row gets room for full names (~14 chars) and courtesy names (~11 chars);
    the stat grid and the lower half are stretched proportionally to keep the original alignment."""
    W0, W = 188, 244
    top = {20192: (72, 4, 56, 8),     # full name      (was 72,4,31)  ~14 chars
           20209: (132, 4, 46, 8),    # reading        (was 104,4,46)
           10017: (182, 4, 9, 8),     # 字 label       (was 152,4,9)
           20210: (193, 4, 44, 8),    # courtesy name  (was 165,4,16) ~11 chars
           20191: (92, 16, 56, 8),    # ruler / affiliation name (was 92,16,31)
           20204: (152, 16, 85, 8)}   # rank / title   (was 150,16,31)
    k1 = (W - 7 - 72) / (W0 - 7 - 72)          # right panel 72..181 -> 72..281
    k2 = (W - 8 - 8) / (W0 - 8 - 8)            # lower half 8..180 -> 8..280
    def fn(c):
        if c['id'] in top: return top[c['id']]
        x, y, cx, cy = c['x'], c['y'], c['cx'], c['cy']
        if c['cls'] == 'VOCtrl': return None                  # portrait keeps its size
        if y < 88 and x >= 72: return (72 + (x - 72) * k1, y, cx * k1, cy)
        if y >= 88: return (8 + (x - 8) * k2, y, cx * k2, cy)
        return None
    return L.apply(d, 262, (W, 185), fn)

LAYOUTS = {}   # 262 layout parked until the English interface pass

# ---------------------------------------------------------------------------
# Pre-fit rules: run on the parsed dialog (after font rescaling, before autofit).
def _by_id(D):
    return {I['id'] & 0xFFFF: I for I in D['items']}

def pre_officer_info_262(D):
    """Remove the reading (pronunciation) field; move 'Style' label + value into its place."""
    c = _by_id(D)
    rd, lab, val = c[20209], c[10017], c[20210]
    x0 = rd['rect'][0]
    shift = lab['rect'][0] - x0
    rd['rect'] = [0, 0, 0, 0]
    lab['rect'][0] -= shift; val['rect'][0] -= shift

def _widen_city_panel(D, extra, right_ids, row_ids):
    """Widen an embedded city panel so Base / Strategist / header fit (the city window follows the panel size)."""
    c = _by_id(D)
    D['rect'][2] += extra
    half = extra // 2
    c[20170]['rect'][2] += half                     # Base value
    for i in (10002, 20113):                        # Strategist label + value
        c[i]['rect'][0] += half
    c[20113]['rect'][2] += half
    c[20110]['rect'][2] += extra                    # info group box
    for i in (10006, 10012, 20124, 20125) + right_ids + row_ids:   # Virtue/Info, icons, 全/将
        c[i]['rect'][0] += extra
    c[1367]['rect'][2] += extra                     # "City Prefect Name" header

def pre_city_panel_277(D):   # own cities
    _city_buttons_277(D)
    _widen_city_panel(D, 36, (5621, 5626, 5630, 5622, 1264), (5623, 5624, 5629, 5647, 5627, 1267))

def pre_city_panel_299(D):   # other rulers' cities
    _widen_city_panel(D, 36, (5604, 5600, 5602, 5599, 1408), (5591, 5589, 5596, 5595, 5592, 1407))

def pre_biography_305(D):
    """Officer Biography: hide the reading (pronunciation) line."""
    _by_id(D)[1436]['style'] &= ~0x10000000

CHRONO_LIST_W = 304   # DLU (Tahoma 8: 456 px) -> text column ~385 px: every chronology entry on one row
                      # (the game splits rows character by character at the column width, see 0x59A82D)

def pre_chronology_268(D):
    """Ruler Chronology: two side-by-side chronology lists widened to CHRONO_LIST_W."""
    c = _by_id(D)
    for i in (10001, 10002): c[i]['rect'][2] = max(c[i]['rect'][2], 56)
    l1, l2 = c[1003]['rect'], c[1211]['rect']
    gap = l2[0] - (l1[0] + l1[2])
    l1[2] = l2[2] = CHRONO_LIST_W
    l2[0] = l1[0] + CHRONO_LIST_W + gap
    c[10002]['rect'][0] = l2[0]
    w = l2[0] + CHRONO_LIST_W + l1[0]
    dx = w - D['rect'][2]; D['rect'][2] = w
    for i in (1, 1465): c[i]['rect'][0] += dx

def pre_memoirs_269(D):
    """Heroes' Memoirs: wider chronology list, reading (pronunciation) hidden, room for full and courtesy names."""
    c = _by_id(D)
    L = c[1209]['rect']
    dx = CHRONO_LIST_W - L[2]; L[2] = CHRONO_LIST_W; D['rect'][2] += dx
    for i in (1, 1237, 1240, 1464): c[i]['rect'][0] += dx
    rd = c[1221]; rd['style'] &= ~0x10000000                 # reading: hidden
    x0, y1, y2 = L[0], rd['rect'][1], c[1218]['rect'][1]
    c[1218]['rect'] = [x0, y1, 140, c[1218]['rect'][3]]      # full name on the first row
    lab, val = c[10001]['rect'], c[1224]['rect']            # Style + courtesy name on the second row
    lab[0], lab[1], lab[2] = x0, y2, 22
    val[0], val[1], val[2] = x0 + 24, y2, 90
    right = L[0] + L[2]                                     # birth - death years: right-aligned under nothing, same row
    yr2, tl, yr1 = c[1234]['rect'], c[10002]['rect'], c[1230]['rect']
    yr2[0], yr2[2] = right - 20, 20
    tl[0], tl[2] = right - 30, 8
    yr1[0], yr1[2] = right - 52, 20
    c[1230]['style'] = (c[1230]['style'] & ~0x1F) | 0x2         # SS_RIGHT for the birth year

ITEM_DESC_PX = 255     # wrap width of the item descriptions (block 40, 1-37) - see msgbuild WIDTH_RANGES

def pre_item_info_260(D):
    """Item Info: wider window, description box under the picture big enough for ~6 English lines."""
    c = _by_id(D)
    W = 200
    D['rect'][2] = W
    for i in (32244, 32241, 32242): c[i]['rect'][2] = W - 6 - c[i]['rect'][0]    # type / item name / owner values
    box, txt, ok = c[32240]['rect'], c[1444]['rect'], c[1]['rect']
    box[0], box[2], box[3] = 6, W - 12, 64
    txt[0], txt[1], txt[2], txt[3] = 12, box[1] + 8, W - 24, 52
    ok[0], ok[1] = W - 6 - ok[2], box[1] + box[3] + 5
    D['rect'][3] = ok[1] + ok[3] + 6

def _city_buttons_277(D):
    """City panel: the 8 command buttons are 56 px wide now (toshibtn.py) -> placeholder 1122 needs 8*56+64 px."""
    c = _by_id(D)
    c[1122]['rect'][2] = 342
    D['rect'][2] = max(D['rect'][2], 306)      # +36 from _widen_city_panel -> 342

def pre_battle_unit_panel_410(D):
    """Battle unit panel: 8 command buttons of 56 px in placeholder 1122."""
    c = _by_id(D)
    c[1122]['rect'][2] = 300
    D['rect'][2] = max(D['rect'][2], 316)

PRE_FIT = {410: pre_battle_unit_panel_410, 260: pre_item_info_260, 305: pre_biography_305, 268: pre_chronology_268, 269: pre_memoirs_269, 262: pre_officer_info_262, 277: pre_city_panel_277, 299: pre_city_panel_299}

# Post-fit rules: fn(D, before) where `before` maps item index -> rect after pre-fit/before autofit.
def stretch_band(D, before, y_min, y_max, margin=8, W0=None):
    """Re-lay controls with y in [y_min, y_max) proportionally across the final dialog width."""
    W0 = W0 or before['__dialog_w']
    k = (D['rect'][2] - 2 * margin) / (W0 - 2 * margin)
    for i, I in enumerate(D['items']):
        x, y, cx, cy = before[i]
        if y_min <= y < y_max and cx > 0:
            if I['cls'] in (0x80, 0x82) or (isinstance(I['cls'], str) and I['cls'].startswith('msctls')):
                I['rect'] = [round(margin + (x - margin) * k), y, round(cx * k), cy]
            else:
                I['rect'] = [round(margin + (x - margin) * k), y, cx, cy]

def post_officer_info_262(D, before):
    stretch_band(D, before, 80, 10000)   # y in scaled DLU: everything below the portrait

POST_FIT = {262: post_officer_info_262}

# ---------------------------------------------------------------------------
# Final layouts: exact positions/sizes (DLU) and styles, applied after everything above. One row per control in
# tr/dialog_layouts.tsv: dialog, index (T = the window itself), control id, x, y, w, h, style, text (for orientation only).
# To move something in the game, edit its row (or add one); rules above only matter for controls without a row.
import csv as _csv, json as _json, os as _os
_TR = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', 'tr')
PATCH_VERSION = '1.6.4'
PATCH_CREDIT = f'English Patch {PATCH_VERSION} by Motrini (made with Claude)'     # Help > About (dialog 121)

def apply_final(res):
    import rsrcbuild as RB
    rows = {}
    for r in _csv.DictReader(open(_os.path.join(_TR, 'dialog_layouts.tsv'), encoding='utf-8'), delimiter='\t'):
        rows.setdefault(int(r['dialog']), []).append(r)
    n = 0
    for x in res:
        if x['type'] != 5 or (x['name'] not in rows and x['name'] != 121): continue
        D = RB.parse_dialog(x['data'])
        if x['name'] == 121:
            D['items'].append(dict(D['items'][1], rect=[0, 0, 0, 0], text=PATCH_CREDIT))
        if x['name'] == 305:      # frame around the biography text (behind it, so the text gets a margin)
            D['items'].append(dict(D['items'][1], id=0xFFFF, text=''))
        for r in rows.get(x['name'], []):
            rect = [int(r[k]) for k in 'xywh']; n += 1
            if r['index'] == 'T': D['rect'] = rect; continue
            I = D['items'][int(r['index'])]; assert I['id'] & 0xFFFF == int(r['id']), (x['name'], r['index'])
            I['rect'] = rect; I['style'] = int(r['style'], 16)
        x['data'] = RB.build_dialog(D)
    return n

def apply_pixels(res):
    """Small icons / bitmaps whose kanji were redrawn as letters: only the changed bytes are stored."""
    P = _json.load(open(_os.path.join(_TR, 'icon_pixels.json')))
    for x in res:
        for off, hx in P.get(f"{x['type']}-{x['name']}", []):
            b = bytearray(x['data']); v = bytes.fromhex(hx); b[off:off + len(v)] = v; x['data'] = bytes(b)
    return len(P)
