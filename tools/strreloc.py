"""Relocate EXE strings to a new section (any length) and repoint every code/data reference.
Only references found by disassembly (push imm32 / mov ...,imm32) and aligned pointer tables are patched."""
import json, csv, struct, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rsrcbuild as RB
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGE_BASE = 0x400000

def apply(d, tr, src_csv=None, refs_json=None, always=False):
    """tr: dict va(int) -> new text (str, encoded cp932). always=True relocates even untranslated strings (test)."""
    src_csv = src_csv or os.path.join(ROOT, 'out', 'batch2_src.csv')
    refs = json.load(open(refs_json or os.path.join(ROOT, 'out', 'string_refs.json')))
    rows = list(csv.DictReader(open(src_csv, encoding='utf-8-sig')))
    blob = bytearray(); place = {}
    for r in rows:
        va = int(r['va'], 16)
        if va in tr: t = tr[va]
        elif always: t = r['japanese']
        else: continue
        b = t.encode('cp932') + b'\0'
        place[va] = len(blob); blob += b
        while len(blob) % 4: blob.append(0)
    if not place: return 0, 0
    secs = RB.sections(d); last = max(secs, key=lambda s: s['rva'])
    rva = (last['rva'] + max(last['vsize'], last['rsize']) + 0xFFF) & ~0xFFF
    newva = {va: IMAGE_BASE + rva + off for va, off in place.items()}
    got = RB.add_section(d, '.strE', bytes(blob), 0xC0000040)          # read/write data
    assert got == rva
    sec = {s['name']: s for s in RB.sections(d)}
    def fo(va):
        r = va - IMAGE_BASE
        for s in RB.sections(d):
            if s['rva'] <= r < s['rva'] + max(s['vsize'], s['rsize']): return s['raw'] + r - s['rva']
    n = 0
    for va, nv in newva.items():
        h = hex(va)
        for a, op in refs['code'].get(h, []):
            if op not in ('push', 'mov'): continue
            o = fo(a); assert struct.unpack_from('<I', d, o)[0] == va, hex(a)
            struct.pack_into('<I', d, o, nv); n += 1
        for a in refs['data'].get(h, []):
            o = fo(a); assert struct.unpack_from('<I', d, o)[0] == va, hex(a)
            struct.pack_into('<I', d, o, nv); n += 1
    return len(newva), n
