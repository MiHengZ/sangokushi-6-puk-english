"""List places where a long tag ends with a variable (a name is printed) but the English that
follows reads like a new sentence (no punctuation/verb joining the name)."""
import sys, os, re, glob
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tr'))
import ls11, msgexport, tsvload
dic, blocks = ls11.unpack(os.path.join(os.environ.get('RTK6_GAME', '/mnt/user-data/uploads/San6WPK'), 'message.s6'))
jp = {}
for bi in range(len(blocks)):
    for mid, r in msgexport.entries(blocks, bi): jp[mid] = r
for f in sys.argv[1:] or sorted(glob.glob('tr/msg/*.tsv')):
    for k, v in tsvload.load(f).items():
        if k not in jp: continue
        lt = msgexport.long_tags(jp[k])
        for m in re.finditer(r'\{#(\d+)\}(\{T\})?(.{0,25})', v):
            tag = lt[int(m.group(1)) - 1]
            ends_var = re.search(r'02 [0-9A-F]{2} (6[5-9A-F]|BF)\}$', tag)
            nxt = m.group(3)
            if ends_var and re.match(r'[A-Z]', nxt) and not re.match(r"(I |I'|A |An )", nxt):
                print(k, '#' + m.group(1), repr(nxt))
            if not ends_var and re.match(r"[,:']|'s| is| has| and", nxt):
                print(k, '#' + m.group(1), 'NO VAR but', repr(nxt))
