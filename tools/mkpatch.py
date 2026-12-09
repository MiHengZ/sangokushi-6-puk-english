"""Build / apply the distributable patch file (San6WPK_EN.patch).

The patch holds only instructions to copy byte ranges from the player's own original files plus our own new
data, so no Koei file is distributed. San6WPK_EN.exe is rebuilt from the DRM-free copy of the player's
San6WPK.exe (the patcher removes SteamStub itself, like tools/unsteamstub.py).

File format (whole body raw-deflate compressed after the 8-byte magic):
  magic   b'RTK6PAT1'
  body:   str version; varint nfiles; per file:
            str target; str source; 32B source_sha256; varint target_size; 32B target_sha256; varint mode
            mode 0 (plain): OPS against the source file
            mode 1 (LS11 archive, MESSAGE.EN): varint nblocks; per block varint kind:
                0 = keep the source's compressed block, 1 = OPS against the source's decompressed block
                (result re-compressed with tools/ls11.encode_block and the source's dictionary)
            OPS: varint nops; ops: varint kind (0 = COPY, 1 = ADD), then COPY: varint src_off, varint len
                                                                     ADD:  varint len, bytes
  str = varint length + UTF-8 bytes. Source "San6WPK.exe" means the DRM-free copy of San6WPK.exe.
  Also stored: 32B sha256 of the original (DRM-protected) San6WPK.exe, right after the version.

usage: mkpatch.py build GAME_DIR OUT.patch VERSION target=source ...      (target files from out/)
       mkpatch.py apply GAME_DIR PATCH OUT_DIR                             (reference applier / test)
"""
import sys, os, struct, hashlib, zlib, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

MAGIC = b'RTK6PAT1'
KEY, STRIDE = 16, 8

def varint(n):
    out = bytearray()
    while True:
        b = n & 0x7F; n >>= 7
        out.append(b | (0x80 if n else 0))
        if not n: return bytes(out)

def rd_varint(f):
    n = s = 0
    while True:
        b = f.read(1)[0]; n |= (b & 0x7F) << s; s += 7
        if b < 0x80: return n

def wstr(s): b = s.encode('utf-8'); return varint(len(b)) + b
def rstr(f): return f.read(rd_varint(f)).decode('utf-8')
def sha(b): return hashlib.sha256(b).digest()

def diff(src, tgt, minlen=24):
    """greedy COPY/ADD ops turning src into tgt"""
    idx = {}
    for p in range(0, len(src) - KEY + 1, STRIDE):
        idx.setdefault(src[p:p + KEY], p)
    ops = []; lit = bytearray(); i = 0; n = len(tgt)
    while i < n:
        p = idx.get(tgt[i:i + KEY]) if i + KEY <= n else None
        if p is not None:
            # extend backward into pending literal bytes, then forward
            b = 0
            while b < len(lit) and p - b > 0 and src[p - b - 1] == tgt[i - b - 1]: b += 1
            l = KEY
            while i + l < n and p + l < len(src) and src[p + l] == tgt[i + l]: l += 1
            if l + b >= minlen:
                if b: del lit[-b:]
                if lit: ops.append((1, bytes(lit))); lit = bytearray()
                ops.append((0, p - b, l + b)); i += l; continue
        lit.append(tgt[i]); i += 1
    if lit: ops.append((1, bytes(lit)))
    return ops

def apply_ops(src, ops):
    out = bytearray()
    for op in ops:
        if op[0] == 0: out += src[op[1]:op[1] + op[2]]
        else: out += op[1]
    return bytes(out)

def find(game, name):
    for f in os.listdir(game):
        if f.lower() == name.lower(): return os.path.join(game, f)
    raise FileNotFoundError(name)

def source_bytes(game, name):
    if name.lower() == 'san6wpk.exe':
        import unsteamstub, tempfile
        t = tempfile.mktemp(suffix='.exe')
        unsteamstub.main(find(game, name), t)
        b = open(t, 'rb').read(); os.remove(t); return b
    return open(find(game, name), 'rb').read()

def ops_bytes(ops):
    b = bytearray(varint(len(ops)))
    for op in ops:
        if op[0] == 0: b += varint(0) + varint(op[1]) + varint(op[2])
        else: b += varint(1) + varint(len(op[1])) + op[1]
    return bytes(b)

def rd_ops(f):
    ops = []
    for _ in range(rd_varint(f)):
        k = rd_varint(f)
        if k == 0: ops.append((0, rd_varint(f), rd_varint(f)))
        else: ops.append((1, f.read(rd_varint(f))))
    return ops

def ls11_blocks(d):
    import ls11
    dic, ents = ls11.parse(d)
    return dic, ents, [ls11.decode_block(d[o:o + c], dic, u) if c != u else d[o:o + c] for c, u, o in ents]

def ls11_assemble(src, blocks_raw, keep):
    """same layout as msgbuild: original header + dictionary, kept blocks verbatim, others re-encoded"""
    import ls11
    dic, ents, _ = ls11_blocks(src)
    enc = [src[o:o + c] if k else ls11.encode_block(r, dic) for (c, u, o), r, k in zip(ents, blocks_raw, keep)]
    off = 16 + 256 + 12 * len(enc) + 4; tab = bytearray()
    for e, r in zip(enc, blocks_raw):
        tab += struct.pack('>III', len(e), len(r), off); off += len(e)
    return bytes(src[:16 + 256]) + bytes(tab) + b'\0' * 4 + b''.join(enc)

def build(game, out, version, pairs):
    exe = open(find(game, 'San6WPK.exe'), 'rb').read()
    body = bytearray(wstr(version) + sha(exe) + varint(len(pairs)))
    report = []
    for tpath, sname in pairs:
        src = source_bytes(game, sname); tgt = open(tpath, 'rb').read()
        tname = os.path.basename(tpath)
        body += wstr(tname) + wstr(sname) + sha(src) + varint(len(tgt)) + sha(tgt)
        if tgt[:4] == b'LS11' and src[:4] == b'LS11':
            _, sents, sraw = ls11_blocks(src); _, tents, traw = ls11_blocks(tgt)
            assert len(sents) == len(tents)
            body += varint(1) + varint(len(traw)); keep = []; added = nops = 0
            for (sc, su, so), (tc, tu, to), sr, tr_ in zip(sents, tents, sraw, traw):
                if src[so:so + sc] == tgt[to:to + tc]:
                    body += varint(0); keep.append(True)
                else:
                    ops = diff(sr, tr_); assert apply_ops(sr, ops) == tr_
                    body += varint(1) + ops_bytes(ops); keep.append(False)
                    added += sum(len(o[1]) for o in ops if o[0] == 1); nops += len(ops)
            assert ls11_assemble(src, traw, keep) == tgt, 'LS11 re-encode differs'
        else:
            ops = diff(src, tgt); assert apply_ops(src, ops) == tgt
            body += varint(0) + ops_bytes(ops)
            added = sum(len(o[1]) for o in ops if o[0] == 1); nops = len(ops)
        report.append((tname, sname, len(tgt), added, nops))
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    data = MAGIC + c.compress(bytes(body)) + c.flush()
    open(out, 'wb').write(data)
    return report, len(data)

def read(path):
    d = open(path, 'rb').read(); assert d[:8] == MAGIC
    f = io.BytesIO(zlib.decompress(d[8:], -15))
    version = rstr(f); exe_sha = f.read(32); files = []
    for _ in range(rd_varint(f)):
        t = rstr(f); s = rstr(f); ssha = f.read(32); tsize = rd_varint(f); tsha = f.read(32); mode = rd_varint(f)
        if mode == 0: body = rd_ops(f)
        else: body = [rd_ops(f) if rd_varint(f) else None for _ in range(rd_varint(f))]
        files.append((t, s, ssha, tsize, tsha, mode, body))
    return version, exe_sha, files

def apply(game, patch, outdir):
    version, exe_sha, files = read(patch)
    assert sha(open(find(game, 'San6WPK.exe'), 'rb').read()) == exe_sha, 'San6WPK.exe is not the expected Steam version'
    cache = {}
    for t, s, ssha, tsize, tsha, mode, body in files:
        if s not in cache: cache[s] = source_bytes(game, s)
        src = cache[s]
        assert sha(src) == ssha, s + ': unexpected source file'
        if mode == 0: out = apply_ops(src, body)
        else:
            _, _, sraw = ls11_blocks(src)
            raw = [r if ops is None else apply_ops(r, ops) for r, ops in zip(sraw, body)]
            out = ls11_assemble(src, raw, [ops is None for ops in body])
        assert len(out) == tsize and sha(out) == tsha, t + ': result mismatch'
        open(os.path.join(outdir, t), 'wb').write(out)
        print('%-16s %s' % (t, hashlib.sha256(out).hexdigest()[:16]))
    return version

if __name__ == '__main__':
    if sys.argv[1] == 'build':
        game, out, ver = sys.argv[2:5]
        pairs = [tuple(a.split('=', 1)) for a in sys.argv[5:]]
        rep, size = build(game, out, ver, pairs)
        for r in rep: print('%-16s <- %-12s %9d bytes, %8d new, %6d ops' % r)
        print('%s: %d bytes' % (out, size))
    else:
        print('version', apply(*sys.argv[2:5]))
