"""Scenario file (SNDATAxx.S6) text fields. Offsets are for the 557,124-byte scenario layout."""
OFFICER_BASE, OFFICER_STRIDE, OFFICER_COUNT = 0x17d04, 650, 650
OFFICER_FIELDS = [('family', 0, 6), ('given', 6, 6), ('courtesy', 12, 6), ('reading', 18, 12)]
def field(b, o, n):
    raw = b[o:o + n]; z = raw.find(b'\0')
    return raw[:z if z >= 0 else n]
