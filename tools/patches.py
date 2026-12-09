"""Code/data patches for the English build (applied to the DRM-free EXE).
Each patch is verified against the original bytes before writing."""
import struct, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rsrcbuild as RB
IMAGE_BASE = 0x400000

def fo(d, va):
    r = va - IMAGE_BASE
    for s in RB.sections(d):
        if s['rva'] <= r < s['rva'] + max(s['vsize'], s['rsize']): return s['raw'] + r - s['rva']
    raise ValueError(hex(va))

def put(d, va, new, expect=None):
    o = fo(d, va)
    if expect is not None:
        assert bytes(d[o:o + len(expect)]) == expect, f'{va:#x}: found {bytes(d[o:o+len(expect)]).hex()} expected {expect.hex()}'
    d[o:o + len(new)] = new

# ---------------------------------------------------------------- officer list
FIELD_TABLE = 0x75BDB8           # 95 x {char* title; BYTE width_units; pad[3]}
# width unit = (w+1) x sample "nn" (about one original kanji); values chosen for English content
FIELD_WIDTHS = {1: 7, 3: 5, 38: 7, 37: 4, 94: 3, 6: 3, 33: 5, 28: 4, 53: 3, 65: 3, 29: 15, 25: 7, 42: 7, 44: 7, 93: 7, 39: 7, 40: 7,
                72: 3, 75: 3, 77: 3, 80: 3}
COLUMN_ARRAYS = [0x75C3B0, 0x76A16C, 0x76A394,   # tab column lists (int32, -1 terminated)
                 0x76A204, 0x76A594, 0x76A6F8, 0x76B944]   # duel-mode officer selection lists
READING_FIELD = 4

def officer_list(d):
    for f, w in FIELD_WIDTHS.items():
        put(d, FIELD_TABLE + 8 * f + 4, bytes([w]))
    for a in COLUMN_ARRAYS:
        o = fo(d, a); vals = []
        while True:
            v = struct.unpack_from('<i', d, o + 4 * len(vals))[0]
            if v == -1: break
            vals.append(v)
        new = [v for v in vals if v != READING_FIELD] + [-1, -1]
        new = new[:len(vals) + 1]
        d[o:o + 4 * len(new)] = struct.pack('<%di' % len(new), *new)

# other lists with a reading column: (column array, reading field, terminator)
#   general list (field table 0x774CC8), city list Status tab (field table 0x779000; also City Editor's Select City)
READING_ARRAYS = [(0x774EF0, 2, 0x23), (0x7794C8, 2, 0x4D)]

def remove_reading(d):
    for a, field, term in READING_ARRAYS:
        o = fo(d, a); vals = []
        while True:
            v = struct.unpack_from('<i', d, o + 4 * len(vals))[0]; vals.append(v)
            if v == term: break
        assert field in vals, hex(a)
        new = [v for v in vals if v != field] + [term]
        d[o:o + 4 * len(new)] = struct.pack('<%di' % len(new), *new)

# ---------------------------------------------------------------- message-style font
def logfont(height=-11, weight=400, face='Tahoma'):
    return struct.pack('<iiiiiBBBBBBBB32s', height, 0, 0, 0, weight, 0, 0, 0, 0, 0, 0, 0, 0, face.encode())

def message_font(d, lf_va):
    """0x58A19B: 'if no custom LOGFONT, use the system message font' -> always use our Tahoma LOGFONT."""
    put(d, 0x58A19B, b'\xEB' + bytes([0x58A1D8 - (0x58A19B + 2)]) + b'\x90' * 7,
        expect=bytes.fromhex('833d48017700ff7534'))
    put(d, 0x58A1D8, b'\x68' + struct.pack('<I', lf_va), expect=b'\x68' + struct.pack('<I', 0x770148))

def apply(d):
    officer_list(d)
    remove_reading(d)
    secs = RB.sections(d); last = max(secs, key=lambda s: s['rva'])
    rva = (last['rva'] + max(last['vsize'], last['rsize']) + 0xFFF) & ~0xFFF
    base = IMAGE_BASE + rva
    LF, CODE, TABLE = 0x000, 0x040, 0x100
    code = assemble(HOOK_ASM.format(table=hex(base + TABLE), resume=hex(MOVEWINDOW + 7)))
    table = b''.join(struct.pack('<Iiiii', ra, *r) for ra, r in sorted(RECT_OVERRIDES.items())) + b'\0' * 4
    blob = bytearray(TABLE + len(table))
    blob[LF:LF + 60] = logfont(); blob[CODE:CODE + len(code)] = code; blob[TABLE:] = table
    assert CODE + len(code) <= TABLE
    RB.add_section(d, '.rtkP', bytes(blob), 0xE0000060)
    message_font(d, base + LF)
    put(d, MOVEWINDOW, b'\xE9' + struct.pack('<i', base + CODE - (MOVEWINDOW + 5)), expect=bytes.fromhex('558bec5189'))
    for va, old, new in CODE_CONSTANTS: put(d, va, new, expect=old)
    return ['officer list: reading column removed, %d widths' % len(FIELD_WIDTHS), 'general + city lists: reading column removed', 'message font -> Tahoma 8',
            f'MoveWindow hook: {len(RECT_OVERRIDES)} rect overrides, {len(CODE_CONSTANTS)} code constants']

# ---------------------------------------------------------------- hardcoded pixel layouts
# CWnd::MoveWindow(LPCRECT, BOOL) wrapper used by 183 call sites; the hook swaps in a new rect
# when the return address is listed in RECT_OVERRIDES.
MOVEWINDOW = 0x404E60
RECT_OVERRIDES = {
    # Select Ruler (dialog 302), OnInitDialog 0x654376 -- return address: (left, top, right, bottom) px
    0x654428: (360, 12, 625, 34),    # 1394 scenario line
    0x654464: (633, 12, 733, 34),    # 1409 rulers selected
    0x654606: (360, 308, 733, 476),  # 1722 Ruler Info group
    0x6546A2: (508, 328, 720, 350),  # 1393 ruler name
    0x6546F0: (500, 358, 552, 374),  # Title
    0x65473E: (500, 380, 552, 396),  # Strategist
    0x65478C: (500, 402, 552, 418),  # Gold
    0x6547DA: (500, 424, 552, 440),  # Food
    0x654828: (500, 446, 552, 462),  # Troops
    0x654876: (556, 358, 656, 374),  # title value
    0x6548C4: (556, 380, 656, 396),  # strategist value
    0x654912: (556, 402, 610, 418),  # gold value
    0x654960: (556, 424, 610, 440),  # food value
    0x6549AE: (556, 446, 610, 462),  # troops value
    0x6549FC: (622, 402, 664, 418),  # Virtue
    0x654A4A: (622, 424, 664, 440),  # Officer
    0x654A98: (622, 446, 664, 462),  # Base
    0x654AE6: (668, 402, 700, 418),  # virtue value
    0x654B34: (668, 424, 700, 440),  # officers value
    0x654B82: (666, 446, 725, 462),  # base value
    0x654BCD: (453, 484, 541, 514),  # OK
    0x654C18: (549, 484, 637, 514),  # Cancel
    0x654C63: (645, 484, 733, 514),  # Help
}
# loop-placed ruler buttons / flags in 302: column spacing 114 -> 127 px, button right edge 466 -> 479
CODE_CONSTANTS = [
    (0x6544CE, bytes([0x72]), bytes([0x7F])), (0x6544E4, bytes([0x72]), bytes([0x7F])),
    (0x654578, bytes([0x72]), bytes([0x7F])), (0x65458F, bytes([0x72]), bytes([0x7F])),
    (0x6544D0, struct.pack('<I', 0x1D2), struct.pack('<I', 0x1DF)),
    (0x6543B0, struct.pack('<I', 0x2C2), struct.pack('<I', 0x2C2 + 39)),   # window width 706 -> 745
    # message buffer (0x465C6A, passed to 0x57DDA0): block 0 lives at +0, the current block at +0x359D,
    # decompressed with no bounds check -> original 0x8C00 leaves only 22115 bytes per block; raise to 256 KB
    (0x465C6B, struct.pack('<I', 0x8C00), struct.pack('<I', 0x40000)),
    # encyclopedia text (title x2, battlefield, city: 0x5218B8 0x525848 0x522586 0x52755B): LOGFONT -16 bold -> -13 regular
    (0X5218BB, struct.pack('<i', -16), struct.pack('<i', -13)),
    (0X5218C9, struct.pack('<I', 700), struct.pack('<I', 400)),
    (0X52584B, struct.pack('<i', -16), struct.pack('<i', -13)),
    (0X525859, struct.pack('<I', 700), struct.pack('<I', 400)),
    (0X522589, struct.pack('<i', -16), struct.pack('<i', -13)),
    (0X522597, struct.pack('<I', 700), struct.pack('<I', 400)),
    (0X52755E, struct.pack('<i', -16), struct.pack('<i', -13)),
    (0X52756C, struct.pack('<I', 700), struct.pack('<I', 400)),
]
MSG_BUFFER = 0x40000

HOOK_ASM = r'''
.intel_syntax noprefix
.code32
.text
    push esi
    push ecx
    mov  ecx, [esp+8]
    mov  esi, {table}
1:  mov  eax, [esi]
    test eax, eax
    jz   3f
    cmp  eax, ecx
    je   2f
    add  esi, 20
    jmp  1b
2:  lea  eax, [esi+4]
    mov  [esp+12], eax
3:  pop  ecx
    pop  esi
    push ebp
    mov  ebp, esp
    push ecx
    mov  [ebp-4], ecx
    push {resume}
    ret
'''

def assemble(src):
    import subprocess, tempfile
    td = tempfile.mkdtemp(); s, o, b = [os.path.join(td, x) for x in ('a.s', 'a.o', 'a.bin')]
    open(s, 'w').write(src)
    subprocess.check_call(['as', '--32', '-o', o, s]); subprocess.check_call(['objcopy', '-O', 'binary', '-j', '.text', o, b])
    return open(b, 'rb').read()
