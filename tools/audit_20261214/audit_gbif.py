"""Independent recount of GBIF pilot facts from raw responses (audit)."""
import collections
import csv
import json
import os
import sys

raw, sheet, tsv = sys.argv[1], sys.argv[2], sys.argv[3]


def load(name):
    p = os.path.join(raw, name)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None


rows = list(csv.DictReader(open(sheet, encoding='utf-8-sig')))
print('sheet rows', len(rows))
status = collections.Counter()
mtype = collections.Counter()
doubtful = []
gf_mismatch = []
acc_by_key = collections.defaultdict(list)
for r in rows:
    gid = r['gbif_id'].strip()
    rec = load(f'species-{gid}.json') if gid else None
    m = load(f"match-{r['qid']}.json")
    st = rec.get('taxonomicStatus') if rec else 'NO_KEY'
    status[st] += 1
    mtype[m.get('matchType')] += 1
    if st == 'DOUBTFUL':
        doubtful.append((r['organism_name'], rec.get('scientificName'), rec.get('authorship'),
                         m.get('matchType'), m.get('status'), m.get('scientificName')))
    if rec and st != 'NO_KEY':
        acc = rec['key'] if st == 'ACCEPTED' else rec.get('acceptedKey')
        if acc:
            acc_by_key[acc].append(r['organism_name'])
    if rec and m.get('matchType') == 'EXACT' and st != 'DOUBTFUL':
        if (rec.get('genus'), rec.get('family')) != (m.get('genus'), m.get('family')):
            gf_mismatch.append((r['organism_name'], st, rec.get('genus'), rec.get('family'),
                                m.get('genus'), m.get('family')))
print('LOTUS key status', dict(status))
print('strict match type', dict(mtype))
print('DOUBTFUL detail:')
for d in doubtful:
    print('  ', d)
shared = {k: v for k, v in acc_by_key.items() if len(v) > 1}
print('raw accepted keys shared by >1 sheet taxa:', len(shared))
for k, v in shared.items():
    print('  ', k, v)
print('genus/family differ between LOTUS-key record and EXACT match record:', len(gf_mismatch))
for g in gf_mismatch:
    print('  ', g)
t = list(csv.DictReader(open(tsv, encoding='utf-8'), delimiter='\t'))
print('tsv rows', len(t))
print('resolution', dict(collections.Counter(x['resolution'] for x in t)))
print('vho rank (resolved only)', dict(collections.Counter(
    x['vho_match_rank'] or 'none' for x in t if x['resolution'] in ('agree', 'matchOnly'))))
res_keys = collections.defaultdict(list)
for x in t:
    if x['resolution'] in ('agree', 'matchOnly'):
        res_keys[x['resolved_key']].append(x['organism_name'])
print('resolved keys shared:', {k: v for k, v in res_keys.items() if len(v) > 1})
print('unmapped resolved:', [(x['organism_name'], x['gbif_genus'], x['gbif_family'])
                             for x in t if x['resolution'] in ('agree', 'matchOnly') and not x['vho_match_rank']])
for name in ('Cinnamomum cassia', 'Piper methysticum', 'Euphorbia esula', 'Datura inoxia'):
    x = [y for y in t if y['organism_name'] == name]
    print(name, [(y['resolution'], y['lotus_key_status'], y['lotus_accepted_name'], y['match_type']) for y in x])
