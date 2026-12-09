"""Build tr/strings_en.csv from the batch2 TSVs plus per-address overrides."""
import sys, csv
sys.path.insert(0, 'tr'); from tsvload import load
m = load('tr/batch2_a.tsv', 'tr/batch2_b.tsv', 'tr/batch2_c.tsv')
PER_VA = {
    '0x770088': 'Tahoma',        # game's own bold 12px panel font
    '0x75b818': 'Ruler',         # status 群雄
    '0x7763d4': '%s',            # Options: "%s人" ruler count
    # list column width samples: width w -> (w+1) units of "nn" (~ one original kanji, 12 px)
    '0x75cd04': 'nnnn', '0x75ccfc': 'nnnnnn', '0x75ccf0': 'nnnnnnnnnn', '0x75ccec': 'nn',
    '0x778978': 'Ye', '0x7789bc': 'Qiao', '0x778ad4': 'Di',   # gaiji city names
    # general ranks: the rank table now holds the full English rank, so drop the 将軍 suffix
    '0x76b5ec': ' ', '0x75bc98': '%s', '0x76c6b8': '%s', '0x7757b0': '%s',
    '0x75c9bc': 'Reading', '0x775120': 'Reading', '0x779998': 'Reading',
}
rows = list(csv.DictReader(open('out/batch2_src.csv', encoding='utf-8-sig')))
out = []
for r in rows:
    e = PER_VA.get(r['va']) or m.get(r['japanese'])
    if e is None: continue
    out.append([r['va'], r['japanese'].replace('\n', '\\n'), e.replace('\n', '\\n')])
with open('tr/strings_en.csv', 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh); w.writerow(['va', 'japanese', 'english']); w.writerows(out)
print('strings_en rows', len(out))
