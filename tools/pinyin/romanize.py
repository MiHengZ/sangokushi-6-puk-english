import csv,json,re,sys
D='/home/claude/rtk6/tools/pinyin/'
m=json.load(open(D+'char_final.json',encoding='utf-8'))
g=open(D+'gaiji.txt').read().split(); G={g[i]:g[i+1] for i in range(0,len(g),2)}
FW='０１２３４５６７８９'
def py(s):
    out=[]; i=0
    while i<len(s):
        if s[i]=='{':
            j=s.index('}',i); out.append(G.get(s[i+3:j],'?'+s[i:j+1])); i=j+1; continue
        c=s[i]
        if c in FW: out.append('#'+str(FW.index(c)))
        else: out.append(m.get(c,'?'+c))
        i+=1
    return out
def fmt(parts):
    r=''
    for k,p in enumerate(parts):
        if p.startswith('#'): r+=p[1:]; continue
        if not p: r+='?'; continue
        if k and r and p[0] in 'aeo' and not r[-1].isdigit(): r+="'"
        r+=p
    r=r.replace('lv','lu').replace('nv','nu')
    return r[:1].upper()+r[1:]
if __name__=='__main__':
    rows=list(csv.DictReader(open('/home/claude/rtk6/out/officers.csv',encoding='utf-8-sig')))
    with open('/home/claude/rtk6/out/names_auto.tsv','w',encoding='utf-8') as f:
        for r in rows:
            f.write('\t'.join([r['slot'],r['family']+' '+r['given'],r['courtesy'],fmt(py(r['family'])),fmt(py(r['given'])),fmt(py(r['courtesy']))])+'\n')
