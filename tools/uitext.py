"""Dump / apply translatable UI text in EXE resources (dialogs, menus, string tables).

Keys are positional, so they stay unique even where controls share an ID:
  DLG-<dialog>-T          dialog title
  DLG-<dialog>-<index>    control text (index = position in template)
  MENU-<menu>-<path>      e.g. MENU-123-0.3  (top item 0, sub item 3)
  STR-<id>                string table entry
"""
import csv, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rsrcbuild as RB

def has_text(s): return isinstance(s, str) and s.strip() != ''

def dump(d):
    rows = []
    for r in RB.parse_tree(d):
        t, n, b = r['type'], r['name'], r['data']
        if t == 5:
            D = RB.parse_dialog(b)
            rows.append(dict(key=f'DLG-{n}-T', type='dialog', res=n, ctrl='title', cls='', rect=tuple(D['rect']), japanese=D['title']))
            for i, I in enumerate(D['items']):
                if has_text(I['text']):
                    rows.append(dict(key=f'DLG-{n}-{i:02d}', type='dialog', res=n, ctrl=I['id'] if I['id'] < 0xFFFF else -1,
                                     cls=I['cls'], rect=tuple(I['rect']), japanese=I['text']))
        elif t == 4:
            M = RB.parse_menu(b)
            for path, it in RB.menu_walk(M['items']):
                if has_text(it['text']):
                    rows.append(dict(key=f'MENU-{n}-' + '.'.join(map(str, path)), type='menu', res=n, ctrl=it.get('id', ''),
                                     cls='popup' if 'sub' in it else 'item', rect='', japanese=it['text']))
        elif t == 6:
            s, _ = RB.parse_strtab(b)
            for i, x in enumerate(s):
                if x: rows.append(dict(key=f'STR-{(n - 1) * 16 + i}', type='stringtable', res=n, ctrl=(n - 1) * 16 + i,
                                       cls='', rect='', japanese=x))
    return rows

def to_ex(D):
    """convert a DIALOG template to DIALOGEX (needed to request a Western charset for the font)"""
    if D['ex']: return
    D['ex'] = True; D['help'] = 0
    if D['font']: D['font'].update(weight=400, italic=0, charset=1)
    for I in D['items']:
        I['help'] = 0
        if I['id'] == 0xFFFF: I['id'] = 0xFFFFFFFF          # -1 static ids sign-extend
        if I['extra']:                                        # DIALOG counts include the size word
            pass

def apply(d, tr, font=None, scale=None, fitfont=None, report=None, samples=None):
    """tr: dict key -> new text. font: (face, pt) to set on every dialog.
    scale: (sx, sy) multiplies all dialog coordinates (keeps pixel size when the font changes).
    Returns the new resource list (not yet installed)."""
    res = RB.parse_tree(d); used = set()
    for r in res:
        t, n = r['type'], r['name']
        if t == 5:
            D = RB.parse_dialog(r['data'])
            k = f'DLG-{n}-T'
            if k in tr: D['title'] = tr[k]; used.add(k)
            for i, I in enumerate(D['items']):
                k = f'DLG-{n}-{i:02d}'
                if k in tr: I['text'] = tr[k]; used.add(k)
            if callable(scale): sc = scale(D)            # per-dialog scale from its original font
            else: sc = scale
            if font and D['font']:
                to_ex(D)
                D['font'].update(face=font[0], pt=font[1], charset=0)   # ANSI_CHARSET
            if sc:
                sx, sy = sc
                x, y, cx, cy = D['rect']; D['rect'] = [round(x * sx), round(y * sy), round(cx * sx), round(cy * sy)]
                for I in D['items']:
                    x, y, cx, cy = I['rect']
                    # text rows (<=10 DLU tall) keep their height so the taller font isn't clipped;
                    # positions are scaled so pixel placement matches the original
                    ncy = cy if cy <= 10 else round(cy * sy)
                    I['rect'] = [round(x * sx), round(y * sy), round(cx * sx), ncy]
            import layouts
            if n in getattr(layouts, 'PRE_FIT', {}): layouts.PRE_FIT[n](D)
            if fitfont is not None:
                import autofit
                before = {i: list(I['rect']) for i, I in enumerate(D['items'])}; before['__dialog_w'] = D['rect'][2]
                g, st = autofit.fit(D, fitfont, samples=(samples or {}).get(n))
                if n in getattr(layouts, 'POST_FIT', {}): layouts.POST_FIT[n](D, before)
                if report is not None and (g or st != 'ok'): report.append((n, D['title'], g, st))
            r['data'] = RB.build_dialog(D)
        elif t == 4:
            M = RB.parse_menu(r['data'])
            for path, it in RB.menu_walk(M['items']):
                k = f'MENU-{n}-' + '.'.join(map(str, path))
                if k in tr: it['text'] = tr[k]; used.add(k)
            r['data'] = RB.build_menu(M)
        elif t == 6:
            s, tail = RB.parse_strtab(r['data'])
            for i in range(16):
                k = f'STR-{(n - 1) * 16 + i}'
                if k in tr: s[i] = tr[k]; used.add(k)
            r['data'] = RB.build_strtab(s, tail)
    missing = set(tr) - used
    if missing: raise KeyError(f'{len(missing)} unknown keys, e.g. {sorted(missing)[:5]}')
    return res

def load_translations(path, col='english'):
    tr = {}
    for row in csv.DictReader(open(path, encoding='utf-8-sig')):
        if row.get(col, '').strip():
            tr[row['key']] = row[col].replace('\\n', '\n').replace('\\t', '\t')
    return tr

if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    rows = dump(d)
    with open(sys.argv[2], 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.DictWriter(fh, fieldnames=['key', 'type', 'res', 'ctrl', 'cls', 'rect', 'japanese', 'english'])
        w.writeheader()
        for r in rows: w.writerow({**r, 'english': ''})
    print(len(rows), 'rows')
