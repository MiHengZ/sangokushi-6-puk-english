"""Widen dialogs so English text fits, keeping column alignment.
For a control lacking `d` DLU at its right edge R: every control starting at/after R shifts right by d,
controls spanning R widen by d, and the dialog grows by d. Child (embedded) dialogs are not resized."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from overflow import need
WS_CHILD = 0x40000000
TEXT_CLASSES = (0x80, 0x82)

def load_samples(path):
    m = {}
    for l in open(path, encoding='utf-8'):
        if l.startswith('#') or not l.strip(): continue
        dl, cid, txt = l.rstrip('\n').split('\t')
        m.setdefault(int(dl), {})[int(cid)] = txt
    return m

def fit(D, font, max_iter=60, samples=None):
    if D['style'] & WS_CHILD: return 0, 'child'
    samples = samples or {}
    grown = 0
    for _ in range(max_iter):
        worst = None
        for I in D['items']:
            txt = samples.get(I['id'] & 0xFFFF) or I['text']
            if I['cls'] not in TEXT_CLASSES or not isinstance(txt, str) or not txt.strip(): continue
            w, nl = need(dict(I, text=txt), font); x, y, cx, cy = I['rect']
            if I['cls'] == 0x82 and cy >= 8 * nl + 8: continue
            d = w - cx
            if d > 0.5 and (worst is None or d > worst[0]): worst = (d, I)
        if not worst: return grown, 'ok'
        d = int(worst[0] + 1.999); I0 = worst[1]
        x0, R = I0['rect'][0], I0['rect'][0] + I0['rect'][2]
        # column edges inside a wide control's span get an equal share of the extra width
        edges = sorted({J['rect'][0] + J['rect'][2] for J in D['items'] if J is not I0 and J['rect'][2] > 0
                        and J['rect'][0] >= x0 and J['rect'][0] + J['rect'][2] <= R - 2
                        and J['rect'][1] != I0['rect'][1]} | {R})
        share = [d // len(edges)] * len(edges); share[-1] += d - sum(share)
        for E, dd in sorted(zip(edges, share), reverse=True):
            if dd <= 0: continue
            for I in D['items']:
                x, y, cx, cy = I['rect']
                if I is I0: continue
                stretchable = I['cls'] in TEXT_CLASSES or isinstance(I['cls'], str) and I['cls'].startswith('msctls')
                if (x < E < x + cx + 1 and x <= x0) or (x < E and abs(x + cx - E) <= 1):
                    if stretchable: I['rect'] = [x, y, cx + dd, cy]
                elif x >= E: I['rect'] = [x + dd, y, cx, cy]
        I0['rect'][2] += d
        D['rect'][2] += d; grown += d
    return grown, 'gave up'
