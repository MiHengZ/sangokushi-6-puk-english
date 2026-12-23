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
    import asmtool
    start = (len(blob) + 0x1F) & ~0x1F
    hooks, sym = asmtool.assemble('windows.s', base + start)
    blob += b'\0' * (start - len(blob)) + hooks
    RB.add_section(d, '.rtkP', bytes(blob), 0xE0000060)
    for va, old, op, name in HOOK_SITES:
        put(d, va, {'call': b'\xE8', 'jmp': b'\xE9'}[op] + struct.pack('<i', sym[name] - (va + 5)), expect=bytes.fromhex(old))
    put(d, DRAG_SLOT[0], struct.pack('<I', sym[DRAG_SLOT[2]]), expect=struct.pack('<I', DRAG_SLOT[1]))
    message_font(d, base + LF)
    put(d, MOVEWINDOW, b'\xE9' + struct.pack('<i', base + CODE - (MOVEWINDOW + 5)), expect=bytes.fromhex('558bec5189'))
    for va, old, new in CODE_CONSTANTS: put(d, va, new, expect=old)
    return ['officer list: reading column removed, %d widths' % len(FIELD_WIDTHS), 'general + city lists: reading column removed', 'message font -> Tahoma 8',
            f'MoveWindow hook: {len(RECT_OVERRIDES)} rect overrides, {len(CODE_CONSTANTS)} code constants', f'window hooks: {len(HOOK_SITES) + 1}']

# ---------------------------------------------------------------- hardcoded pixel layouts
# CWnd::MoveWindow(LPCRECT, BOOL) wrapper used by 183 call sites; the hook swaps in a new rect
# when the return address is listed in RECT_OVERRIDES.
MOVEWINDOW = 0x404E60
RECT_OVERRIDES = {
    # Select Ruler (dialog 302), OnInitDialog 0x654376 -- return address: (left, top, right, bottom) px
    0x654428: (360, 12, 625, 34),    # 1394 scenario line
    0x654464: (633, 12, 733, 34),    # 1409 rulers selected
    0x654606: (360, 308, 733, 476),    # 1722 Ruler Info group
    0x6546A2: (508, 328, 720, 350),    # 1393 ruler name
    0x6546F0: (500, 358, 552, 374),    # Title
    0x65473E: (500, 380, 552, 396),    # Strategist
    0x65478C: (500, 402, 552, 418),    # Gold
    0x6547DA: (500, 424, 552, 440),    # Food
    0x654828: (500, 446, 552, 462),    # Troops
    0x654876: (556, 358, 728, 374),    # title value
    0x6548C4: (556, 380, 728, 396),    # strategist value
    0x654912: (556, 402, 610, 418),    # gold value
    0x654960: (556, 424, 610, 440),    # food value
    0x6549AE: (556, 446, 610, 462),    # troops value
    0x6549FC: (618, 402, 664, 418),    # Virtue
    0x654A4A: (618, 424, 664, 440),    # Officer
    0x654A98: (618, 446, 664, 462),    # Base
    0x654AE6: (668, 402, 700, 418),    # virtue value
    0x654B34: (668, 424, 700, 440),    # officers value
    0x654B82: (666, 446, 728, 462),    # base value
    0x654BCD: (453, 484, 541, 514),    # OK
    0x654C18: (549, 484, 637, 514),    # Cancel
    0x654C63: (645, 484, 733, 514),    # Help
    # Select Ruler for short scenarios, OnInitDialog 0x657F.. (same info panel, two more text blocks above it)
    0x65802E: (360, 12, 733, 34),
    0x65806A: (360, 52, 428, 68),
    0x6580AC: (360, 78, 428, 94),
    0x6580F4: (432, 52, 733, 68),
    0x65813C: (432, 78, 733, 94),
    0x65830A: (400, 128, 733, 144),
    0x658358: (400, 152, 733, 168),
    0x6583A6: (400, 176, 733, 192),
    0x6583F4: (400, 200, 733, 216),
    0x65852C: (400, 250, 733, 266),
    0x65857A: (400, 274, 733, 290),
    0x6585C8: (360, 308, 733, 476),
    0x658664: (508, 328, 720, 350),
    0x6586B2: (500, 358, 552, 374),
    0x658700: (500, 380, 552, 396),
    0x65874E: (500, 402, 552, 418),
    0x65879C: (500, 424, 552, 440),
    0x6587EA: (500, 446, 552, 462),
    0x658838: (556, 358, 728, 374),
    0x658886: (556, 380, 728, 396),
    0x6588D4: (556, 402, 610, 418),
    0x658922: (556, 424, 610, 440),
    0x658970: (556, 446, 610, 462),
    0x6589BE: (618, 402, 664, 418),
    0x658A0C: (618, 424, 664, 440),
    0x658A5A: (618, 446, 664, 462),
    0x658AA8: (668, 402, 700, 418),
    0x658AF6: (668, 424, 700, 440),
    0x658B44: (666, 446, 728, 462),
    0x658B8F: (453, 484, 541, 514),
    0x658BDA: (549, 484, 637, 514),
    0x658C28: (645, 484, 733, 514),
}
# loop-placed ruler buttons / flags in 302: column spacing 114 -> 127 px, button right edge 466 -> 479
CODE_CONSTANTS = [
    (0x6544CE, bytes([0x72]), bytes([0x7F])), (0x6544E4, bytes([0x72]), bytes([0x7F])),
    (0x654578, bytes([0x72]), bytes([0x7F])), (0x65458F, bytes([0x72]), bytes([0x7F])),
    (0x6544D0, struct.pack('<I', 0x1D2), struct.pack('<I', 0x1DF)),
    (0x6543B0, struct.pack('<I', 0x2C2), struct.pack('<I', 0x2C2 + 39)),   # window width 706 -> 745
    (0x657FB6, struct.pack('<I', 0x2C2), struct.pack('<I', 0x2C2 + 39)),   # same, short scenarios
    # War Council bubble: 16 px bold -> 13 px regular, 4 lines per page
    (0x4769D7, struct.pack('<i', -16), struct.pack('<i', -13)),
    (0x4769E5, struct.pack('<I', 700), struct.pack('<I', 400)),
    (0x476CD6, bytes([3]), bytes([4])),
    # general list column widths (field table 0x774CC8)
    (0x774CF4, bytes([4]), bytes([7])), (0x774DD4, bytes([7]), bytes([15])),
    # Japanese suffixes that have no English counterpart (a blank translation in strings_en.csv is ignored)
    (0x76B5EC, '将軍'.encode('cp932'), b'\0' * 4),       # Officer Info: rank suffix
    (0x770AF8, '月'.encode('cp932'), b'\0' * 2),          # Ruler Chronology: month
    # Tactical Simulation save header: 0x28 bytes in the file, longer battle names froze the Load menu
    (0x777394, b'%s       %02d/%02d/%02d %02d:%02d:%02d\0', b'%.17s  %02d/%02d/%02d %02d:%02d:%02d\0\0\0'),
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

# calls redirected to asm/windows.s: (address, original bytes, 'call' / 'jmp', routine)
HOOK_SITES = [
    (0x40DF75, 'e86d77ffff', 'call', 'full_name_spaced'),
    (0x476CE3, 'e8bafbffff', 'call', 'war_council_call'),
    (0x5B21CF, 'e85c01e7ff', 'call', 'bubble_layout'),
    (0x6CAF55, '558bec83ec', 'jmp', 'movie_window_fit'),
    (0x57257D, 'e83edaecff', 'call', 'ruler_label'),
]
DRAG_SLOT = (0x72D92C, 0x6EC2CA, 'panel_drag')    # vtable entry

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
