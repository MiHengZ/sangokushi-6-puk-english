"""Officer-name patch builder (milestone 1: getters redirected to a full-length English table).

Input : DRM-free San6WPK.exe (from unsteamstub.py) + names CSV (slot,family,given,courtesy)
Output: patched EXE with a new section .rtk6 holding code + name table.
"""
import struct, subprocess, sys, os, csv, tempfile

IMAGE_BASE = 0x400000
SEC_RVA    = 0x4A1000          # first free RVA after .bind
SEC_VA     = IMAGE_BASE + SEC_RVA
SEC_SIZE   = 0x20000
CODE_OFF   = 0x0000            # code at start of section
TABLE_OFF  = 0x2000            # officer name table
DICT_OFF   = 0x14000           # (jp*, en*) pairs + strings for other name getters
ENTRY      = 112               # family[20] given[20] courtesy[20] full[36] jp_family[6] jp_given[6]
F_FAMILY, F_GIVEN, F_COURTESY, F_FULL, F_JPFAM, F_JPGIV = 0, 20, 40, 60, 96, 102
NSLOTS     = 650
OBJ_SIZE   = 0x120
CONTAINERS = [0x80D484, 0x81BAD0]
ISVALID    = 0x405674
EMPTY_PTR  = 0x773550

GETTERS = {  # address: (original field offset in object, table field)
    'family':   (0x40570B, 0x1A, F_FAMILY),
    'given':    (0x40572F, 0x1F, F_GIVEN),
    'courtesy': (0x405753, 0x24, F_COURTESY),
    'full':     (0x4056C3, 0x08, F_FULL),
}
# functions that must keep using the original (short, Japanese) fields:
# name-cache builders, record serializers and scenario/save writers
# other classes whose name getter returns [this+8]: (getter, IsValid)
DICT_GETTERS = {
    'g401b7b': (0x401B7B, 0x401A90), 'g45614c': (0x45614C, 0x401A90), 'g638234': (0x638234, 0x401A90),
    'rank':    (0x64A340, 0x401A90), 'item':    (0x4E26C3, 0x4E2677), 'force':   (0x54D1F7, 0x546260),
}
RAW_FLAG = 0x80D488     # set by the game while copying/serialising objects -> return the raw name
# temporary speaker records (0x410A16) store the name in the 5-byte family field: callers that feed it
# a dict-getter name must get the raw Japanese name (it is translated again when displayed)
FACE_SETUP = 0x410A16
INTERNAL_FUNCS = [0x405777, 0x4057B6, 0x4057F5, 0x405886, 0x4058F1, 0x40FDEC, 0x592FB7, 0x5966F6]


# extra call sites: (address, original bytes, 'call' / 'jmp', routine in asm/names.s, what for)
SITES = [
    (0x50E6A2, 'e877e31c00', 'call', 'kingdom_space', 'city panel: "Wei Emperor"'),
    (0x51100C, 'e80dba1c00', 'call', 'kingdom_space', "other rulers' city panel"),
    (0x54633E, '83c008eb08', 'call', 'kingdom_thunk', 'kingdom name getter 0x546316'),
    (0x59326C, 'e89a24e7ff', 'call', 'edit_family', 'Officer Editor: full-length names'),
    (0x59328D, 'e89d24e7ff', 'call', 'edit_given', ''),
    (0x5932AE, 'e8a024e7ff', 'call', 'edit_courtesy', ''),
    (0x593D69, 'e8871ae7ff', 'call', 'set_family_short', 'Officer Editor: store names'),
    (0x593D8A, 'e8f71ae7ff', 'call', 'set_given_short', ''),
    (0x593DAB, 'e8411be7ff', 'call', 'set_courtesy_short', ''),
    (0x593DCC, 'e8af1be7ff', 'call', 'store_reading', ''),
    (0x595D48, 'e80ea21400', 'call', 'set_name_text', 'Create Officer: "family given"'),
    (0x595F37, 'c745e80000', 'jmp', 'check_new_name', 'Create Officer: name check'),
    (0x596721, 'e8e5efe6ff', 'call', 'edit_family', 'Create Officer: full-length names'),
    (0x59674A, 'e8e0efe6ff', 'call', 'edit_given', ''),
    (0x596773, 'e8dbefe6ff', 'call', 'edit_courtesy', ''),
]
# plain byte changes that belong to the long names: (address, old, new)
NAME_BYTES = [
    (0x59372B, '6a04', '6a0c'), (0x59373B, '6a04', '6a0c'), (0x59374B, '6a04', '6a0c'),   # name boxes accept 12 letters
    (0x595E3C, '0f8ea9000000', 'e9aa00000090'),                                              # no kana check on the Reading
]

def build_code():
    import asmtool
    code, sym = asmtool.assemble('names.s', SEC_VA)
    assert sym['NAME_TABLE'] == SEC_VA + TABLE_OFF and sym['DICT'] == SEC_VA + DICT_OFF
    return code, sym

def pe(d):
    p = struct.unpack_from('<I', d, 0x3C)[0]; opt = p + 24
    return p, opt

def rel32(frm, to): return struct.pack('<i', to - (frm + 5))

import re
def jp_bytes(s):
    """Japanese name with {G:Exxx} gaiji tags -> Shift-JIS bytes"""
    return re.sub(r'\{G:([0-9A-F]{4})\}', lambda m: chr(int(m.group(1), 16)), s).encode('cp932')

def load_names(path):
    t = {}
    for r in csv.DictReader(open(path, encoding='utf-8-sig')):
        t[int(r['slot'])] = (r['family'], r['given'], r['courtesy'], r.get('family_jp', ''), r.get('given_jp', ''))
    return t

def build_table(names):
    tab = bytearray(NSLOTS * ENTRY)
    for slot, (fa, gi, co, jf, jg) in names.items():
        full = f'{fa} {gi}'.strip()
        for off, val, size in ((F_FAMILY, fa, 20), (F_GIVEN, gi, 20), (F_COURTESY, co, 20), (F_FULL, full, 36),
                               (F_JPFAM, jf, 6), (F_JPGIV, jg, 6)):
            b = jp_bytes(val) if off >= F_JPFAM else val.encode('cp932')
            if len(b) >= size: raise ValueError(f'slot {slot}: "{val}" too long for {size-1} bytes')
            tab[slot * ENTRY + off: slot * ENTRY + off + len(b)] = b
    return bytes(tab)

def build_dict(names, extra_csv):
    """(jp*, en*) pairs: scenario names (provinces, locations, ranks, items) + officer full names"""
    pairs = []
    if extra_csv:
        for r in csv.DictReader(open(extra_csv, encoding='utf-8-sig')):
            pairs.append((jp_bytes(r['japanese']), r['english'].encode('cp932')))
    seen = {p[0] for p in pairs}
    for slot, (fa, gi, co, jf, jg) in sorted(names.items()):
        k = jp_bytes(jf + jg)
        if k and k not in seen: pairs.append((k, f'{fa} {gi}'.strip().encode('cp932'))); seen.add(k)
    base = SEC_VA + DICT_OFF
    head = 8 * (len(pairs) + 1); blob = bytearray(head); strs = bytearray()
    for i, (k, v) in enumerate(pairs):
        for j, x in enumerate((k, v)):
            struct.pack_into('<I', blob, 8 * i + 4 * j, base + head + len(strs)); strs += x + b'\0'
    return bytes(blob + strs), len(pairs)

def disasm_calls(exe, func, maxlen=0x800):
    """find 'call rel32' sites inside a function (until its first ret after body)"""
    o = func - IMAGE_BASE; sites = []
    out = subprocess.check_output(['objdump', '-D', '-b', 'binary', '-m', 'i386', '-M', 'intel',
                                   f'--start-address={func}', f'--stop-address={func+maxlen}',
                                   f'--adjust-vma={IMAGE_BASE}', exe]).decode().split('\n')
    for l in out:
        parts = l.split('\t')
        if len(parts) < 3: continue
        a = int(parts[0].strip().rstrip(':'), 16); ins = parts[2].strip()
        if ins.startswith('ret'): break
        if ins.startswith('call') and parts[1].strip().startswith('e8'):
            sites.append((a, int(ins.split()[-1], 16)))
    return sites

def main(src, dst, names_csv, dict_csv=None):
    d = bytearray(open(src, 'rb').read())
    p, opt = pe(d)
    # 0. English dialog layouts (in-place template edits)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import layouts
    for dlg, fn in layouts.LAYOUTS.items():
        print(f'dialog {dlg}: {fn(d)} controls re-laid out')
    # 1. drop the (now invalid) Authenticode certificate at end of file
    sec_va, sec_sz = struct.unpack_from('<II', d, opt + 96 + 8 * 4)
    if sec_va:
        del d[sec_va:]
        struct.pack_into('<II', d, opt + 96 + 8 * 4, 0, 0)
    raw = (len(d) + 0xFFF) & ~0xFFF
    d += b'\0' * (raw - len(d))
    # 2. section header
    ns = struct.unpack_from('<H', d, p + 6)[0]
    hdr = opt + struct.unpack_from('<H', d, p + 20)[0] + 40 * ns
    assert d[hdr:hdr + 40] == b'\0' * 40
    d[hdr:hdr + 40] = struct.pack('<8sIIIIIIHHI', b'.rtk6', SEC_SIZE, SEC_RVA, SEC_SIZE, raw, 0, 0, 0, 0, 0xE0000060)
    struct.pack_into('<H', d, p + 6, ns + 1)
    struct.pack_into('<I', d, opt + 56, SEC_RVA + SEC_SIZE)          # SizeOfImage
    # 3. contents
    code, sym = build_code()
    assert len(code) <= TABLE_OFF
    body = bytearray(SEC_SIZE)
    body[CODE_OFF:CODE_OFF + len(code)] = code
    tab = build_table(load_names(names_csv))
    body[TABLE_OFF:TABLE_OFF + len(tab)] = tab
    assert TABLE_OFF + len(tab) <= DICT_OFF
    dic, ndict = build_dict(load_names(names_csv), dict_csv)
    assert DICT_OFF + len(dic) <= SEC_SIZE
    body[DICT_OFF:DICT_OFF + len(dic)] = dic
    d += body
    va = lambda s: sym[s]
    # 4. reroute internal callers to the original-field getters (before hooking!)
    tmp = dst + '.tmp'; open(tmp, 'wb').write(d)
    by_addr = {a: n for n, (a, _, _) in GETTERS.items()}
    rerouted = 0
    for f in INTERNAL_FUNCS:
        for site, target in disasm_calls(tmp, f):
            if target in by_addr:
                fo = site - IMAGE_BASE
                d[fo + 1:fo + 5] = rel32(site, va('orig_' + by_addr[target]))[0:4]
                rerouted += 1
    os.remove(tmp)
    # 4b. dict-getter calls whose result goes straight into a temporary speaker record -> raw name
    face = 0
    by_dict = {a: n for n, (a, _) in DICT_GETTERS.items()}
    lines = subprocess.check_output(['objdump', '-d', '-M', 'intel', '--no-show-raw-insn', src]).decode().split('\n')
    for i, l in enumerate(lines):
        m = re.match(r'\s*([0-9a-f]+):\s+call\s+0x([0-9a-f]+)$', l)
        if m and int(m.group(2), 16) in by_dict:
            nxt = [x for x in lines[i + 1:i + 8] if 'call' in x]
            if len(nxt) >= 2 and nxt[1].rstrip().endswith('call   0x%x' % FACE_SETUP):
                site = int(m.group(1), 16); fo = site - IMAGE_BASE
                assert d[fo] == 0xE8
                d[fo + 1:fo + 5] = rel32(site, va('raw_' + by_dict[int(m.group(2), 16)]))[0:4]
                face += 1
    print(f'  {face} speaker-record name calls use the raw name')
    # 5. hook getters: jmp to hook_X
    for name, (addr, _, _) in GETTERS.items():
        fo = addr - IMAGE_BASE
        d[fo:fo + 5] = b'\xE9' + rel32(addr, va('hook_' + name))
    for name, (addr, _) in DICT_GETTERS.items():
        fo = addr - IMAGE_BASE
        assert d[fo] == 0x55, hex(addr)
        d[fo:fo + 5] = b'\xE9' + rel32(addr, va('dhook_' + name))
    # 6. other call sites
    orig = open(src, 'rb').read()              # (step 4 may already have redirected some of them)
    for site, old, op, name, _ in SITES:
        fo = site - IMAGE_BASE; assert orig[fo:fo + 5].hex() == old, hex(site)
        d[fo:fo + 5] = {'call': b'\xE8', 'jmp': b'\xE9'}[op] + rel32(site, va(name))
    for site, old, new in NAME_BYTES:
        old, new = bytes.fromhex(old), bytes.fromhex(new); fo = site - IMAGE_BASE
        assert d[fo:fo + len(old)] == old, hex(site); d[fo:fo + len(new)] = new
    open(dst, 'wb').write(d)
    print(f'patched: {len(GETTERS)} getters hooked, {rerouted} internal call sites rerouted, '
          f'{len(load_names(names_csv))} names, {len(DICT_GETTERS)} other name getters, {ndict} dictionary entries, code {len(code)} bytes')

if __name__ == '__main__':
    main(*sys.argv[1:5])
