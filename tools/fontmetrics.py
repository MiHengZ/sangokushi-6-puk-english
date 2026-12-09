"""GDI-style dialog base units and text widths from a TrueType font file (96 dpi)."""
from fontTools.ttLib import TTFont, TTCollection
import math

SAMPLE = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'

class GdiFont:
    def __init__(self, path, pt, dpi=96, index=0):
        f = TTCollection(path).fonts[index] if path.lower().endswith('.ttc') else TTFont(path)
        self.f = f; self.upem = f['head'].unitsPerEm
        self.ppem = round(pt * dpi / 72)               # lfHeight = -MulDiv(pt,dpi,72) -> em height in px
        os2 = f['OS/2']
        self.ascent = round(os2.usWinAscent * self.ppem / self.upem)
        self.descent = round(os2.usWinDescent * self.ppem / self.upem)
        self.height = self.ascent + self.descent         # tmHeight
        self.cmap = f.getBestCmap(); self.hmtx = f['hmtx']
        self.hdmx = None
        if 'hdmx' in f and self.ppem in f['hdmx'].hdmx: self.hdmx = f['hdmx'].hdmx[self.ppem]
    def adv(self, ch):
        g = self.cmap.get(ord(ch))
        if g is None: return self.ppem // 2
        if self.hdmx and g in self.hdmx: return self.hdmx[g]
        return round(self.hmtx[g][0] * self.ppem / self.upem)
    def width(self, s): return sum(self.adv(c) for c in s)
    def base_units(self):
        cx = (self.width(SAMPLE) // 26 + 1) // 2         # GdiGetCharDimensions
        return cx, self.height
    def dlu_width(self, s):
        """width of s in horizontal dialog units"""
        cx, _ = self.base_units(); return self.width(s) * 4 / cx
