"""Name tables in scenario files (same layout in every SNDATAxx.S6)."""
TABLES = {  # name: (offset, stride, count, name_len)
    'PROV': (0x81860, 22, 14, 6),
    'LOC':  (0x81994, 30, 117, 8),
    'RANK': (0x8274a, 0x50, 53, 6),
    'ITEM': (0x838ca, 0x22, 82, 15),
}
def read(b):
    out = {}
    for t, (o, s, n, l) in TABLES.items():
        recs = []
        for i in range(n):
            raw = b[o + i * s:o + i * s + l]; z = raw.find(b'\0')
            recs.append(raw[:z if z >= 0 else l])
        out[t] = recs
    return out
