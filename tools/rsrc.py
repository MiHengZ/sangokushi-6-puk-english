"""Minimal PE resource walker: dialogs (5), menus (4), string tables (6)."""
import struct
def walk(d,rsrc_raw,rsrc_rva):
    R=d
    def name(off):
        n=struct.unpack_from('<H',R,rsrc_raw+off)[0]
        return R[rsrc_raw+off+2:rsrc_raw+off+2+2*n].decode('utf-16le')
    def dirent(off):
        nn,ni=struct.unpack_from('<HH',R,rsrc_raw+off+12); out=[]
        for i in range(nn+ni):
            idn,o=struct.unpack_from('<II',R,rsrc_raw+off+16+8*i)
            key=name(idn&0x7fffffff) if idn&0x80000000 else idn
            out.append((key,o))
        return out
    res=[]
    for t,o1 in dirent(0):
        for nm,o2 in dirent(o1&0x7fffffff):
            for lang,o3 in dirent(o2&0x7fffffff):
                rva,sz=struct.unpack_from('<II',R,rsrc_raw+o3)
                fo=rsrc_raw+(rva-rsrc_rva)
                res.append((t,nm,lang,fo,sz))
    return res
def wstr(b,o):
    e=o
    while b[e:e+2]!=b'\0\0': e+=2
    return b[o:e].decode('utf-16le'),e+2
def sz_or_ord(b,o):
    if b[o:o+2]==b'\xff\xff': return struct.unpack_from('<H',b,o+2)[0],o+4
    return wstr(b,o)
def align4(o): return (o+3)&~3
def parse_dialog(b):
    """returns dict(size, title, font, controls[(id,class,text,x,y,cx,cy)])"""
    ex = struct.unpack_from('<HH',b,0)==(1,0xffff)
    if ex:
        _,_,helpid,exst,style,cdit,x,y,cx,cy=struct.unpack_from('<HHIIIHhhhh',b,0); o=26
    else:
        style,exst,cdit,x,y,cx,cy=struct.unpack_from('<IIHhhhh',b,0); o=18
    menu,o=sz_or_ord(b,o); cls,o=sz_or_ord(b,o); title,o=wstr(b,o); font=None
    if style&0x40:
        pt=struct.unpack_from('<H',b,o)[0]; o+=2
        if ex: o+=4
        face,o=wstr(b,o); font=(pt,face)
    ctr=[]
    for i in range(cdit):
        o=align4(o)
        if ex:
            hid,cexst,cst,X,Y,CX,CY,cid=struct.unpack_from('<IIIhhhhI',b,o); o+=24
        else:
            cst,cexst,X,Y,CX,CY,cid=struct.unpack_from('<IIhhhhH',b,o); o+=18
        ccls,o=sz_or_ord(b,o); txt,o=sz_or_ord(b,o)
        extra=struct.unpack_from('<H',b,o)[0]; o+=2+extra
        ctr.append((cid,ccls,txt,X,Y,CX,CY))
    return dict(ex=ex,rect=(x,y,cx,cy),title=title,font=font,controls=ctr)
def parse_strtable(b,block_id):
    o=0; out=[]
    for i in range(16):
        n=struct.unpack_from('<H',b,o)[0]; o+=2
        if n: out.append(((block_id-1)*16+i,b[o:o+2*n].decode('utf-16le')))
        o+=2*n
    return out
def parse_menu(b):
    out=[]; o=4
    def items(o,depth):
        while o<len(b):
            fl=struct.unpack_from('<H',b,o)[0]; o+=2
            if not fl&0x10: mid=struct.unpack_from('<H',b,o)[0]; o+=2
            else: mid=None
            t,o=wstr(b,o); out.append((depth,mid,t))
            if fl&0x10: o=items(o,depth+1)
            if fl&0x80: return o
        return o
    items(o,0); return out
