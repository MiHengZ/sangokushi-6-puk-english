"""Render a dialog template to PNG (approximation: Tahoma 8 at 96 dpi, control frames outlined)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rsrcbuild as RB, autofit
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def render(exe, dlg, out, samples=None):
    D = [RB.parse_dialog(r['data']) for r in RB.parse_tree(open(exe, 'rb').read()) if r['type'] == 5 and r['name'] == dlg][0]
    bx, by = 6, 13
    px = lambda v: v * bx / 4; py = lambda v: v * by / 8
    W, H = int(px(D['rect'][2])) + 1, int(py(D['rect'][3])) + 1
    im = Image.new('RGB', (W, H), (240, 240, 240)); g = ImageDraw.Draw(im)
    f = ImageFont.truetype(os.path.join(ROOT, 'fonts', 'tahoma.ttf'), 11)
    for I in D['items']:
        x, y, cx, cy = I['rect']; X, Y, X2, Y2 = px(x), py(y), px(x + cx), py(y + cy)
        txt = I['text'] if isinstance(I['text'], str) else ''
        smp = (samples or {}).get(I['id'] & 0xFFFF)
        col = (150, 150, 150)
        if I['cls'] == 0x80 and (I['style'] & 0xF) == 7: col = (90, 90, 200)
        elif I['cls'] == 0x80: col = (60, 60, 60)
        elif I['cls'] not in (0x80, 0x82): col = (200, 120, 0)
        g.rectangle([X, Y, X2, Y2], outline=col)
        t = (txt or smp or '').replace('&', '')
        if t:
            g.text((X + 2, Y), t.split('\n')[0], font=f, fill=(0, 0, 0) if txt else (0, 120, 0))
    im = im.resize((W * 2, H * 2), Image.NEAREST); im.save(out)
if __name__ == '__main__':
    smp = autofit.load_samples(os.path.join(ROOT, 'tr', 'runtime_samples.tsv'))
    render(sys.argv[1], int(sys.argv[2]), sys.argv[3], smp.get(int(sys.argv[2])))
