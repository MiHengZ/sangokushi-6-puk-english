import sys,math,collections
def ent(b):
    if not b: return 0
    c=collections.Counter(b); n=len(b); return -sum(v/n*math.log2(v/n) for v in c.values())
def sjis_runs(d,minchars=4):
    out=[];i=0;n=len(d)
    while i<n:
        j=i;chars=0;dbl=0
        while j<n:
            b=d[j]
            if (0x81<=b<=0x9f or 0xe0<=b<=0xfc) and j+1<n and (0x40<=d[j+1]<=0xfc and d[j+1]!=0x7f):
                j+=2;chars+=1;dbl+=1
            elif 0x20<=b<0x7f or 0xa1<=b<=0xdf: j+=1;chars+=1
            else: break
        if dbl>=minchars: out.append((i,d[i:j]))
        i=j+1 if j==i else j
    return out
if __name__=='__main__':
    f=sys.argv[1]; d=open(f,'rb').read()
    lim=int(sys.argv[2]) if len(sys.argv)>2 else 15
    r=sjis_runs(d)
    print(f,len(d),'entropy %.2f'%ent(d),'sjis runs',len(r),'bytes',sum(len(x) for _,x in r))
    for o,s in r[:lim]:
        try: t=s.decode('cp932')
        except: t=s.decode('cp932','replace')
        print(hex(o),t[:70])
