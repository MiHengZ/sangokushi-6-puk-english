"""Build everything: English EXE + .EN files, and optionally the release patch.
usage: build_all.py GAME_DIR OUT_DIR [VERSION]
  GAME_DIR  folder with the original game files (never modified)
  OUT_DIR   gets San6WPK_EN.exe and the 10 .EN files; with VERSION (e.g. 1.6.4) also San6WPK_EN.patch
Needs Linux with python3 + Pillow + numpy, binutils (as, ld, objdump, objcopy, nm); fonts/ = tahoma.ttf, tahomabd.ttf,
msmincho.ttc from Windows. The version shown in Help > About is PATCH_VERSION in tools/layouts.py."""
import glob, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
TARGETS = {'MESSAGE.EN': 'message.s6', 'MAINSPR.EN': 'mainspr.S6', 'MAINSMR.EN': 'mainsmr.S6', 'MAINAUT.EN': 'mainaut.S6',
           'MAINWIN.EN': 'mainwin.S6', 'TOSHI.EN': 'TOSHI.S6', 'HEXUNIT.EN': 'HEXUNIT.S6', 'IKBKGND.EN': 'ikbkgnd.s6',
           'IKMODE.EN': 'IKMODE.S6', 'SSLG.EN': 'SSLG.S6'}

def main(game, out, version=None):
    game, out = os.path.abspath(game), os.path.abspath(out); os.makedirs(out, exist_ok=True)
    env = dict(os.environ, RTK6_GAME=game)
    run = lambda *a: subprocess.check_call([sys.executable, os.path.join(HERE, a[0]), *a[1:]], env=env)
    tr = lambda n: os.path.join(ROOT, 'tr', n)
    plain = os.path.join(ROOT, 'work', 'San6WPK_unpacked.exe')
    if not os.path.exists(plain):
        os.makedirs(os.path.dirname(plain), exist_ok=True); run('unsteamstub.py', os.path.join(game, 'San6WPK.exe'), plain)
    os.makedirs(os.path.join(ROOT, 'out'), exist_ok=True)
    run('msgbuild.py', os.path.join(game, 'message.s6'), os.path.join(out, 'MESSAGE.EN'), tr('msg_b12.tsv'), tr('msg_b61.tsv'),
        *sorted(glob.glob(tr('msg/*.tsv'))))
    exe = os.path.join(out, 'San6WPK_EN.exe')
    run('build.py', exe, '--names', tr('officer_names.csv'), '--namedict', tr('scenario_names.csv'), '--ui', tr('ui_en.csv'),
        '--strings', tr('strings_en.csv'), '--msgfile', 'MESSAGE.EN', '--toolbars', '--citymaps', out)
    if version:
        import layouts; assert layouts.PATCH_VERSION == version, 'set PATCH_VERSION in tools/layouts.py to ' + version
        run('mkpatch.py', 'build', game, os.path.join(out, 'San6WPK_EN.patch'), version, exe + '=San6WPK.exe',
            *[f'{os.path.join(out, k)}={v}' for k, v in TARGETS.items()])

if __name__ == '__main__': main(*sys.argv[1:4])
