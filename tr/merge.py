"""Merge translation TSVs into ui_en.csv (key, japanese, english) for build.py --ui"""
import csv, re, codecs, sys
rows = list(csv.DictReader(open('out/ui_text.csv', encoding='utf-8-sig')))
jp = lambda s: re.search(r'[　-鿿＀-￯]', s)
def unesc(s):
    s = s.replace('\\n', '\n')
    return codecs.decode(s, 'unicode_escape').encode('latin-1').decode('utf-8') if '\\u' in s else s
def load(fn):
    m = {}
    for l in open(fn, encoding='utf-8'):
        p = l.rstrip('\n').split('\t')
        if len(p) >= 2: m[unesc(p[0])] = unesc(p[-1])
    return m
bytext = {**load('tr/batch1_menus.tsv'), **load('tr/batch1_dialogs.tsv')}
bykey = {**load('tr/batch1_strings.tsv'), **load('tr/batch1_overrides.tsv')}
strj = {r['japanese']: bykey[r['key']] for r in rows if r['key'] in bykey and r['key'].startswith('STR-')}
out, miss = [], []
for r in rows:
    if not jp(r['japanese']): continue
    e = bykey.get(r['key']) or bytext.get(r['japanese']) or strj.get(r['japanese'])
    if e is not None:
        m = re.search(r'[(（](&?)([A-Za-z0-9])[)）]', r['japanese'])
        if m and 'Copyright' in e: m = None
        if m:   # keep the original visible hotkey: "Text (&X)" (or "Text (X)" where the original had no mnemonic)
            tab = ''
            if '\t' in e: e, tab = e.split('\t', 1); tab = '\t' + tab
            base = re.sub(r'\s*\(&?.\)', '', e).replace('&', '')
            base = re.sub(r'^%s ' % m.group(2).upper(), '', base)     # lettered lists ("A Yiling") -> "Yiling (&A)"
            amp = '&' if m.group(1) or r['key'].startswith('MENU') else ''
            dots = '...' if base.endswith('...') else ''
            base = base[:-3] if dots else base
            e = f'{base} ({amp}{m.group(2).upper()}){dots}{tab}'
    (out if e is not None else miss).append((r['key'], r['japanese'], e))
with open('out/ui_en.csv', 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh); w.writerow(['key', 'japanese', 'english'])
    for k, j, e in out: w.writerow([k, j.replace('\n', '\\n'), e.replace('\n', '\\n')])
print('translated', len(out), 'missing', len(miss), [m[0] for m in miss])
bad = [(k, e) for k, j, e in out if any(ord(c) > 127 for c in e)]
print('non-ASCII in English:', bad[:10])
