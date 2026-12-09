"""Add extra EXE strings (by VA) to batch2_src.csv / string_refs.json with references found by disassembly."""
import re, struct, json, csv, sys
def add(vas, exe='work/San6WPK_unpacked.exe', asm='out/text_raw.asm', src='out/batch2_src.csv', refs_path='out/string_refs.json'):
    d = open(exe, 'rb').read(); want = set(vas)
    refs = json.load(open(refs_path))
    pat = re.compile(r'^\s+([0-9a-f]+):\s+((?:[0-9a-f]{2} )+)\s*(\S*)')
    for l in open(asm):
        m = pat.match(l)
        if not m: continue
        a = int(m.group(1), 16); bs = bytes.fromhex(m.group(2).replace(' ', '')); op = m.group(3)
        if op not in ('push', 'mov'): continue
        for k in range(len(bs) - 3):
            v = struct.unpack_from('<I', bs, k)[0]
            if v in want and '[' not in l.split(op, 1)[1].split(',')[-1]:
                refs['code'].setdefault(hex(v), [])
                if [a + k, op] not in refs['code'][hex(v)]: refs['code'][hex(v)].append([a + k, op])
    for lo, hi in ((0x30f000, 0x35b000), (0x35b000, 0x37e000)):
        for o in range(lo, hi - 3, 4):
            v = struct.unpack_from('<I', d, o)[0]
            if v in want:
                refs['data'].setdefault(hex(v), [])
                if 0x400000 + o not in refs['data'][hex(v)]: refs['data'][hex(v)].append(0x400000 + o)
    json.dump(refs, open(refs_path, 'w'))
    rows = list(csv.DictReader(open(src, encoding='utf-8-sig'))); have = {r['va'] for r in rows}
    for va in vas:
        if hex(va) in have: continue
        o = va - 0x400000; t = d[o:d.index(b'\0', o)].decode('cp932')
        rows.append(dict(va=hex(va), japanese=t, code_refs=len(refs['code'].get(hex(va), [])),
                         data_refs=len(refs['data'].get(hex(va), [])), slot=''))
    with open(src, 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    return {hex(v): (len(refs['code'].get(hex(v), [])), len(refs['data'].get(hex(v), []))) for v in vas}
if __name__ == '__main__':
    print(add([int(x, 16) for x in sys.argv[1:]]))
