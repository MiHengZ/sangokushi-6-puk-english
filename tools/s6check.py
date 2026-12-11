"""Record checksums of RTK VI PUK scenario files (SNDATAxx.S6).

The game rejects a scenario ("An error was found in the data") when a record's stored checksum does not match.
Every checksum is a (weighted) sum of the record's fields plus its index, modulo 0xFFFF. Relation fields that
hold FFFF (= none) count as 0. Formulas taken from the EXE and verified on every record of all 23 stock files.

    from s6check import fix_all
    n = fix_all(buf)          # buf: bytearray of a whole SNDATA file; returns number of checksums rewritten
"""
import struct

def _u16(b, o): return struct.unpack_from('<H', b, o)[0]
def _u32(b, o): return struct.unpack_from('<I', b, o)[0]
def _ref(b, o):
    v = _u16(b, o); return 0 if v == 0xFFFF else v

# ---- officers: 650 x 650 at 0x17D04, checksum u16 at +0x288 (game 0x40F49E)
OFFICER_WEIGHTS = {0x1e: 2, 0x20: 3, 0x22: 4, 0x24: 5, 0x26: 6, 0x30: 8, 0x32: 9, 0x34: 10, 0x36: 11, 0x38: 12,
                   0x44: 13, 0x46: 18, 0x54: 19, 0x56: 20, 0x58: 21, 0x5a: 22, 0x5c: 47,
                   0x76: 25, 0x78: 26, 0x7a: 27, 0x7c: 28, 0x7e: 29}
def officer_checksum(r, i):
    return (i + sum(w * _u16(r, o) for o, w in OFFICER_WEIGHTS.items())) % 0xFFFF

# ---- factions: 27 x 0xC0 at 0x7EF68, checksum at +0xBE (game 0x54AEA6)
FACTION_REF_WEIGHTS = {0x0a: 2, 0x96: 3, 0x86: 10, 0x88: 11, 0x8a: 12, 0x8c: 14, 0x8e: 15, 0xa8: 16}
def faction_checksum(r, i):
    s = i + 4 * _u32(r, 0x0c) + 5 * _u32(r, 0x10) + sum(_u16(r, 0x14 + 2 * k) for k in range(27))
    s += sum(w * _ref(r, o) for o, w in FACTION_REF_WEIGHTS.items())
    return s % 0xFFFF

# ---- cities: 51 x 104 at 0x803A8, checksum at +0x66 (game 0x67785F)
CITY_SUM = (0x12, 0x14, 0x16, 0x18, 0x1c, 0x1e, 0x20, 0x22, 0x24, 0x26, 0x28, 0x2a, 0x2e, 0x30, 0x42, 0x44, 0x48, 0x4a)
def city_checksum(r, i):
    return (i + _ref(r, 0x0e) + sum(_u16(r, o) for o in CITY_SUM)) % 0xFFFF

# ---- provinces: 14 x 22 at 0x81860, checksum at +0x14
def province_checksum(r, i):
    return (i + 2 * _u16(r, 0x10)) % 0xFFFF

# ---- battle locations: 117 x 30 at 0x81994, checksum at +0x1C (game 0x6383C8)
def location_checksum(r, i):
    return (i + _u16(r, 0x18) + _u16(r, 0x1a) + r[0]) % 0xFFFF

# ---- ranks: 56 x 0x50 at 0x8274A, checksum at +0x4E (fits the stock data; not yet traced in the EXE)
def rank_checksum(r, i):
    return (i + sum(_u16(r, o) for o in (0x12,) + tuple(range(0x16, 0x3a, 2)))) % 0xFFFF

# ---- treasures: 80 x 0x22 at 0x838CA, checksum at +0x20
def item_checksum(r, i):
    return (i + 2 * _ref(r, 0x10) + sum((k + 3) * _u16(r, 0x12 + 2 * k) for k in range(6))) % 0xFFFF

TABLES = {  # name: (offset, stride, count, checksum offset, function)
    'officers':  (0x17d04, 650, 650, 0x288, officer_checksum),
    'factions':  (0x7ef68, 0xc0, 27, 0xbe, faction_checksum),
    'cities':    (0x803a8, 104, 51, 0x66, city_checksum),
    'provinces': (0x81860, 22, 14, 0x14, province_checksum),
    'locations': (0x81994, 30, 117, 0x1c, location_checksum),
    'ranks':     (0x8274a, 0x50, 56, 0x4e, rank_checksum),
    'items':     (0x838ca, 0x22, 80, 0x20, item_checksum),
}

def check_all(buf):
    """Return a list of (table, index, stored, computed) for every mismatching record."""
    bad = []
    for name, (t, s, n, c, f) in TABLES.items():
        for i in range(n):
            r = buf[t + i * s:t + (i + 1) * s]; want = f(r, i)
            if _u16(r, c) != want: bad.append((name, i, _u16(r, c), want))
    return bad

def fix_all(buf):
    """Rewrite every wrong checksum in a whole-file bytearray; returns how many were changed."""
    n = 0
    for name, i, _, want in check_all(buf):
        t, s, _, c, _ = TABLES[name]; struct.pack_into('<H', buf, t + i * s + c, want); n += 1
    return n
