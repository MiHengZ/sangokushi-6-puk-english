"""Make another EXE string translatable: finds its references and adds it to tr/strings_en.csv + tr/string_refs.json.
usage: addstrings.py VA "English text" [VA "English" ...]      (VA = address of the Japanese string, hex)"""
import csv, json, os, re, struct, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
EXE = os.path.join(ROOT, 'work', 'San6WPK_unpacked.exe')
CSV, REFS = os.path.join(ROOT, 'tr', 'strings_en.csv'), os.path.join(ROOT, 'tr', 'string_refs.json')

def find_refs(vas):
    d = open(EXE, 'rb').read(); code = {v: [] for v in vas}; data = {v: [] for v in vas}
    for l in subprocess.check_output(['objdump', '-d', '-w', '-M', 'intel', EXE]).decode().split('\n'):
        p = l.split('\t')
        if len(p) < 3: continue
        op = p[2].split()[0] if p[2].split() else ''
        if op not in ('push', 'mov') or '[' in p[2].split(',')[-1]: continue
        bs = bytes.fromhex(p[1].replace(' ', ''))
        if len(bs) >= 5:
            v = struct.unpack('<I', bs[-4:])[0]
            if v in code: code[v].append([int(p[0].strip(' :'), 16) + len(bs) - 4, op])
    for o in range(0x30f000, 0x37e000 - 3, 4):           # aligned pointers in .rdata / .data
        v = struct.unpack_from('<I', d, o)[0]
        if v in data: data[v].append(0x400000 + o)
    return code, data

def add(pairs):
    d = open(EXE, 'rb').read(); code, data = find_refs(pairs)
    rows = list(csv.DictReader(open(CSV, encoding='utf-8-sig'))); have = {r['va']: r for r in rows}; refs = json.load(open(REFS))
    for va, en in pairs.items():
        if not code[va] and not data[va]: raise SystemExit(f'{va:#x}: no reference found')
        jp = d[va - 0x400000:d.index(b'\0', va - 0x400000)].decode('cp932')
        if hex(va) in have: have[hex(va)]['english'] = en
        else: rows.append(dict(va=hex(va), japanese=jp, english=en))
        if code[va]: refs['code'][hex(va)] = code[va]
        if data[va]: refs['data'][hex(va)] = data[va]
        print(hex(va), jp, '->', en, len(code[va]) + len(data[va]), 'references')
    with open(CSV, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, ['va', 'japanese', 'english']); w.writeheader(); w.writerows(rows)
    json.dump(refs, open(REFS, 'w'), separators=(',', ':'))

if __name__ == '__main__':
    a = sys.argv[1:]; add({int(a[i], 16): a[i + 1] for i in range(0, len(a), 2)})
