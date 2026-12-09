"""Report dialog controls whose (English) text does not fit, measured with the real font."""
import sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rsrcbuild as RB
from fontmetrics import GdiFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BS_TYPE = 0x0F
def need(I, f):
    t = I['text'].replace('&&', '\0').replace('&', '').replace('\0', '&')
    lines = t.split('\n'); w = max(f.dlu_width(l) for l in lines)
    cls, st = I['cls'], I['style']
    pad = 0
    if cls == 0x80:  # button
        bt = st & BS_TYPE
        if bt in (2, 3, 4, 5, 6, 9): pad = 12        # check box / radio: box + gap
        elif bt == 7: pad = 8                         # group box: left inset + gap
        else: pad = 6                                 # push button margins
    return w + pad, len(lines)
def check(exe, face='tahoma', pt=8):
    f = GdiFont(os.path.join(ROOT, 'fonts', face + '.ttf'), pt)
    out = []
    for r in RB.parse_tree(open(exe, 'rb').read()):
        if r['type'] != 5: continue
        D = RB.parse_dialog(r['data'])
        for i, I in enumerate(D['items']):
            if not isinstance(I['text'], str) or not I['text'].strip(): continue
            if I['cls'] not in (0x80, 0x82): continue
            w, nl = need(I, f); cx = I['rect'][2]
            multiline_ok = I['rect'][3] >= 8 * nl + 8 and I['cls'] == 0x82   # tall statics wrap
            if w > cx + 0.5 and not multiline_ok:
                out.append(dict(dialog=r['name'], title=D['title'], idx=i, text=I['text'], need=round(w, 1), have=cx))
    return out
if __name__ == '__main__':
    o = check(sys.argv[1])
    import collections
    by = collections.Counter(x['dialog'] for x in o)
    print(len(o), 'controls too narrow in', len(by), 'dialogs')
    with open(sys.argv[2], 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.DictWriter(fh, fieldnames=list(o[0])); w.writeheader(); w.writerows(o)
    for d, n in by.most_common(15): print(' ', d, n, [x['title'] for x in o if x['dialog'] == d][0])
