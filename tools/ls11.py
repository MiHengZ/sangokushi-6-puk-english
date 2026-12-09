"""Koei LS11 archive: decode / encode."""
import struct,sys

class BitReader:
    def __init__(s,d): s.d=d; s.p=0; s.b=0
    def bit(s):
        v=(s.d[s.p]>>(7-s.b))&1; s.b+=1
        if s.b==8: s.b=0; s.p+=1
        return v
    def num(s):
        c1=0;n=0
        while True:
            b=s.bit(); c1=(c1<<1)|b; n+=1
            if b==0: break
        c2=0
        for _ in range(n): c2=(c2<<1)|s.bit()
        return c1+c2

def decode_block(data,dic,outsize):
    r=BitReader(data); out=bytearray()
    while len(out)<outsize:
        c=r.num()
        if c<256: out.append(dic[c])
        else:
            off=c-256; ln=r.num()+3; st=len(out)-off
            for i in range(ln): out.append(out[st+i])
    return bytes(out)

def parse(d):
    assert d[:4]==b'LS11'
    dic=d[16:16+256]; p=16+256; ents=[]
    while True:
        cs,us,off=struct.unpack_from('>III',d,p)
        if cs==0: break
        ents.append((cs,us,off)); p+=12
    return dic,ents

def unpack(path):
    d=open(path,'rb').read(); dic,ents=parse(d)
    return dic,[decode_block(d[o:o+c],dic,u) if c!=u else d[o:o+c] for c,u,o in ents]

class BitWriter:
    def __init__(s): s.o=bytearray(); s.cur=0; s.n=0
    def bit(s,v):
        s.cur=(s.cur<<1)|v; s.n+=1
        if s.n==8: s.o.append(s.cur); s.cur=0; s.n=0
    def num(s,v):
        # find n: smallest n>=1 with v < 2^(n+1)-2 ... c1 = 2^n-2 (n-1 ones then 0), c2 < 2^n
        n=1
        while v >= (1<<n)-2 + (1<<n): n+=1
        c1=(1<<n)-2; c2=v-c1
        for i in range(n-1,-1,-1): s.bit((c1>>i)&1)
        for i in range(n-1,-1,-1): s.bit((c2>>i)&1)
    def done(s):
        while s.n: s.bit(0)
        return bytes(s.o)

def encode_block(raw,dic,window=4096,maxlen=258):
    inv={b:i for i,b in enumerate(dic)}
    # bytes not in dictionary can't be encoded as literals
    w=BitWriter(); i=0; n=len(raw); heads={}
    def add(pos):
        if pos+3<=n: heads.setdefault(raw[pos:pos+3],[]).append(pos)
    while i<n:
        best=0;bo=0
        if i+3<=n:
            for c in reversed(heads.get(raw[i:i+3],[])):
                if i-c>window: break
                l=3
                while i+l<n and l<maxlen and raw[c+l]==raw[i+l]: l+=1
                if l>best: best=l;bo=i-c
                if l==maxlen: break
        if best>=3:
            w.num(256+bo); w.num(best-3)
            for k in range(best): add(i+k)
            i+=best
        else:
            w.num(inv[raw[i]]); add(i); i+=1
    return w.done()

def build_dict(blocks):
    from collections import Counter
    c=Counter()
    for b in blocks: c.update(b)
    order=[b for b,_ in c.most_common()]
    order+= [b for b in range(256) if b not in order]
    return bytes(order[:256])

def pack(blocks,dic=None,path=None):
    if dic is None: dic=build_dict(blocks)
    enc=[encode_block(b,dic) for b in blocks]
    head=16+256+12*len(blocks)+4
    out=bytearray(b'LS11'+b'\0'*12+dic); off=head; tab=bytearray()
    for e,b in zip(enc,blocks):
        tab+=struct.pack('>III',len(e),len(b),off); off+=len(e)
    out+=tab+b'\0'*4
    for e in enc: out+=e
    if path: open(path,'wb').write(out)
    return bytes(out)
