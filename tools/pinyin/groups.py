import re,json,bisect
L=[l for l in open('/usr/share/i18n/locales/iso14651_t1_pinyin',encoding='utf-8') if l.startswith('<U')]
cps=[int(re.match(r'<U([0-9A-F]+)>',l).group(1),16) for l in L]
grp=[];g=0
for i,c in enumerate(cps):
    if i and c<cps[i-1]: g+=1
    grp.append(g)
gof={}
for c,g in zip(cps,grp): gof.setdefault(chr(c),g)
toks=open('anchors.txt',encoding='utf-8').read().split()
anch=[(toks[i],toks[i+1]) for i in range(0,len(toks),2)]
extra=[l.split() for l in open('extra_anchors.txt',encoding='utf-8') if l.strip()] if __import__('os').path.exists('extra_anchors.txt') else []
gs={}
for s,c in anch+[(a,b) for a,b in extra]:
    if c in gof: gs.setdefault(gof[c],set()).add(s)
conf={g:s for g,s in gs.items() if len(s)>1}
print('groups',g+1,'anchored groups',len(gs),'conflicts',conf)
order=[s for s,c in anch]; oi={s:i for i,s in enumerate(order)}
ag=sorted((g,min(s,key=lambda x:oi[x])) for g,s in gs.items())
G=[a for a,b in ag]
def lab(g):
    k=bisect.bisect_right(G,g)-1
    if k>=0 and G[k]==g: return ag[k][1]
    a=ag[k][1] if k>=0 else None; b=ag[k+1][1] if k+1<len(ag) else None
    if a==b: return a
    # candidates: all syllables in order between a and b inclusive
    return '|'.join(order[oi[a]:oi[b]+1]) if a and b else '%s|%s'%(a,b)
cmap={c:lab(g) for c,g in gof.items()}
json.dump(cmap,open('char_pinyin.json','w',encoding='utf-8'),ensure_ascii=False)
print('chars',len(cmap),'ambiguous',sum('|' in v for v in cmap.values()))
