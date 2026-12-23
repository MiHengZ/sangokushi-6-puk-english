import struct,re,sys
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
def pe_info(d):
    pe=struct.unpack_from('<I',d,0x3c)[0]; ns=struct.unpack_from('<H',d,pe+6)[0]
    opt=pe+24; base=struct.unpack_from('<I',d,opt+28)[0]; sz=struct.unpack_from('<H',d,pe+20)[0]
    secs=[]; s=opt+sz
    for i in range(ns):
        n=d[s:s+8].rstrip(b'\0').decode(); vs,va,rs,ra=struct.unpack_from('<IIII',d,s+8); secs.append((n,va,vs,ra,rs)); s+=40
    return base,secs
def is_lead(c): return 0x81<=c<=0x9f or 0xe0<=c<=0xfc
def scan_cstrings(d,a,b):
    """null-terminated strings containing at least one Japanese char"""
    out=[]; i=a
    while i<b:
        j=i; jp=0; ok=True
        while j<b and d[j]!=0:
            c=d[j]
            if is_lead(c) and j+1<b and 0x40<=d[j+1]<=0xfc: j+=2; jp+=1
            elif 0x20<=c<0x7f or 0xa1<=c<=0xdf or c in (9,10,13): 
                if 0xa1<=c<=0xdf: jp+=1
                j+=1
            else: ok=False; break
        if ok and jp and j<b and d[j]==0:
            k=j+1
            while k<b and d[k]==0: k+=1
            out.append((i,d[i:j],k-i))   # capacity incl. padding
            i=k
        else: i=j+1 if j>i else i+1
    return out
