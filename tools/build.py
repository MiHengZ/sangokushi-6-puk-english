"""Build a patched EXE.
usage: build.py OUT.exe [--names names.csv] [--ui ui_translations.csv] [--font Tahoma 8]
Input is always work/San6WPK_unpacked.exe (DRM-free copy of the user's EXE)."""
import sys, os, argparse, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rsrcbuild as RB, uitext as U
from fontmetrics import GdiFont

ROOT = os.path.dirname(HERE)
FONTS = os.path.join(ROOT, 'fonts')
ORIG_FONTS = {('ＭＳ Ｐ明朝', 9): ('msmincho.ttc', 1), ('ＭＳ 明朝', 9): ('msmincho.ttc', 0)}

def base_units(face_file, idx, pt): return GdiFont(os.path.join(FONTS, face_file), pt, index=idx).base_units()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--src', default=os.path.join(ROOT, 'work', 'San6WPK_unpacked.exe'))
    ap.add_argument('--names'); ap.add_argument('--namedict'); ap.add_argument('--ui'); ap.add_argument('--strings'); ap.add_argument('--reloc-all', action='store_true'); ap.add_argument('--font', nargs=2, default=['Tahoma', '8'])
    ap.add_argument('--toolbars', action='store_true', help='English toolbar bitmaps (tools/toolbars.py)')
    ap.add_argument('--citymaps', help='write English season maps + TOSHI.EN to this folder and load them (tools/citymap.py)')
    ap.add_argument('--msgfile', help='load this file instead of MESSAGE.S6 (10 chars, e.g. MESSAGE.EN)')
    a = ap.parse_args()
    src = a.src
    if a.names:                                   # officer-name patch (adds .rtk6 section)
        import build_names_patch as N
        tmp = tempfile.mktemp(suffix='.exe'); N.main(src, tmp, a.names, a.namedict); src = tmp
    d = bytearray(open(src, 'rb').read())
    if a.msgfile:
        nm = a.msgfile.upper().encode('ascii'); assert len(nm) == 10
        k = d.find(b'\0MESSAGE.S6\0'); assert k > 0 and d.find(b'\0MESSAGE.S6\0', k + 1) < 0
        d[k + 1:k + 11] = nm; print('  message file ->', a.msgfile)
    if a.citymaps:
        import citymap; os.makedirs(a.citymaps, exist_ok=True)
        print('  city labels:', citymap.build_all(d, a.citymaps))
        import battlebar; battlebar.write(a.citymaps); print('  battle bar: HEXUNIT.EN, code', battlebar.patch_code(d))
        import toshibtn; print('  command buttons: code', toshibtn.patch_code(d))
        import duelgfx; duelgfx.write(a.citymaps); print('  duel graphics: IKBKGND.EN, IKMODE.EN')
        import sslgtitles; print('  battle titles: SSLG.EN,', sslgtitles.patch_code(d, sslgtitles.write(a.citymaps)), 'battles')
        for n in (b'MAINSPR', b'MAINSMR', b'MAINAUT', b'MAINWIN', b'TOSHI', b'HEXUNIT', b'IKBKGND', b'IKMODE', b'SSLG'):
            k = d.find(b'\0' + n + b'.S6\0'); assert k > 0 and d.find(b'\0' + n + b'.S6\0', k + 1) < 0
            d[k + 1 + len(n):k + 4 + len(n)] = b'.EN'
    face, pt = a.font[0], int(a.font[1])
    new_bu = GdiFont(os.path.join(FONTS, face.lower() + '.ttf'), pt).base_units()
    cache = {}
    def scale(D):
        if not D['font']: return None
        k = (D['font']['face'], D['font']['pt'])
        if k not in ORIG_FONTS: print('  unknown dialog font', k); return None
        if k not in cache:
            ob = base_units(ORIG_FONTS[k][0], ORIG_FONTS[k][1], k[1])
            cache[k] = (ob[0] / new_bu[0], ob[1] / new_bu[1]); print(f'  {k}: base {ob} -> {face} {pt}pt {new_bu}, scale {cache[k][0]:.3f} x {cache[k][1]:.3f}')
        return cache[k]
    tr = U.load_translations(a.ui) if a.ui else {}
    fitfont = GdiFont(os.path.join(FONTS, face.lower() + '.ttf'), pt) if tr else None
    report = []
    import autofit
    sp = os.path.join(ROOT, 'tr', 'runtime_samples.tsv')
    samples = autofit.load_samples(sp) if os.path.exists(sp) else {}
    res = U.apply(d, tr, font=(face, pt), scale=scale, fitfont=fitfont, report=report, samples=samples)
    for n, title, g, st in report:
        if st != 'ok' or g: print(f'  dialog {n} {title!r}: +{g} DLU' + ('' if st == 'ok' else f' ({st}: not resized)'))
    import layouts; print('  final layouts:', layouts.apply_final(res), 'controls,', layouts.apply_pixels(res), 'icons/bitmaps')
    if a.toolbars:
        import toolbars; print('  toolbars:', toolbars.apply(res), 'bars redrawn')
    rva, n = RB.install(d, res)
    if a.strings or a.reloc_all:
        import strreloc, csv as _csv
        st = {}
        if a.strings:
            for row in _csv.DictReader(open(a.strings, encoding='utf-8-sig')):
                if row.get('english', '').strip(): st[int(row['va'], 16)] = row['english'].replace('\\n', '\n')
        cnt, refs = strreloc.apply(d, st, always=a.reloc_all)
        print(f'  strings: {cnt} relocated ({len(st)} translated), {refs} references patched')
    import patches
    for msg in patches.apply(d): print('  patch:', msg)
    open(a.out, 'wb').write(d)
    print(f'{a.out}: {len(tr)} UI strings, font {face} {pt}pt, resources at RVA {rva:#x} ({n} bytes)')

if __name__ == '__main__': main()
