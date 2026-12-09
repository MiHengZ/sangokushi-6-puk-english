import struct
def imports(d):
    pe=struct.unpack_from('<I',d,0x3c)[0]; nsec=struct.unpack_from('<H',d,pe+6)[0]
    opt=pe+24; base=struct.unpack_from('<I',d,opt+28)[0]
    secs=[]; so=opt+struct.unpack_from('<H',d,pe+20)[0]
    for i in range(nsec):
        vs,va,rs,ro=struct.unpack_from('<IIII',d,so+40*i+8); secs.append((va,max(vs,rs),ro))
    def off(rva):
        for va,sz,ro in secs:
            if va<=rva<va+sz: return rva-va+ro
    irva=struct.unpack_from('<I',d,opt+96+8)[0]; o=off(irva); res={}
    while True:
        oft,_,_,name,ft=struct.unpack_from('<IIIII',d,o)
        if not name: break
        dll=d[off(name):d.index(b'\0',off(name))].decode()
        t=off(oft or ft); k=0
        while True:
            v=struct.unpack_from('<I',d,t+4*k)[0]
            if not v: break
            if not v&0x80000000:
                n=d[off(v)+2:d.index(b'\0',off(v)+2)].decode()
                res[base+ft+4*k]=(dll,n)
            k+=1
        o+=20
    return res
if __name__=='__main__':
    import sys
    d=open(sys.argv[1],'rb').read()
    for a,(dl,n) in sorted(imports(d).items()):
        if any(s in n for s in sys.argv[2:]): print(hex(a),dl,n)
