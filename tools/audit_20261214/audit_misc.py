"""Audit 2026-12-14: remaining checks that were first run ad hoc.

1. VHO genera matched in LOTUS, split by LOTUS kingdom (the Anabaena case).
2. Raw GBIF records for the three disputed species, and live backbone usages
   for Cinnamomum cassia, Piper methysticum, Cinnamomum aromaticum.
3. Random sample of asciiReview values (seed 20261214).
4. Reference/structure counts for the Euphorbiaceae examples quoted in docs.
5. Top of pool B in the book sheet.
6. VietMedKG benchmark recount (pipe answers, two-hop types); read-only.

Usage (repo root): python -I -B tools/audit_20261214/audit_misc.py D:/VietMedKG
"""
import collections
import csv
import gzip
import json
import random
import sys
import time
import urllib.parse
import urllib.request

from rdflib import Graph, RDFS, URIRef

VIETMEDKG = sys.argv[1] if len(sys.argv) > 1 else None
NS = 'http://www.semanticweb.org/metruoi/ontologies/2017/2/VHO#'
LOTUS = 'data/raw/lotus/260413/'
GBIF_RAW = 'data/raw/gbif/gbif-pilot-20261214/'
BACKBONE = 'd7dddbf4-2cf0-4f39-9b2a-bb099caae36c'
UA = {'User-Agent': 'kgvherb-research-client'}
EXAMPLES = {'Ricinus communis', 'Jatropha curcas', 'Croton tiglium', 'Euphorbia hirta'}

# 1 + 4
g = Graph()
g.parse('src/VHO.owl', format='xml')
par = collections.defaultdict(set)
for c, p in g.subject_objects(RDFS.subClassOf):
    par[c].add(p)


def anc(n):
    s, st = set(), [n]
    while st:
        for p in par.get(st.pop(), ()):
            if p not in s:
                s.add(p)
                st.append(p)
    return s


EUPH = URIRef(NS + 'euphorbiaceae')
genera = {str(n)[len(NS):].lower() for n in par if EUPH in anc(n) and '_' not in str(n)}
by_genus = collections.defaultdict(lambda: collections.defaultdict(set))
examples = collections.defaultdict(lambda: [set(), set()])
with gzip.open(LOTUS + '260413_frozen_metadata.csv.gz', 'rt', encoding='utf-8', newline='') as fh:
    for r in csv.DictReader(fh):
        gname = r['organism_taxonomy_08genus'].strip().lower()
        if gname in genera:
            by_genus[gname][r['organism_taxonomy_02kingdom'] or 'BLANK'].add(r['organism_wikidata'])
        if r['organism_taxonomy_06family'] == 'Euphorbiaceae' and r['organism_name'] in EXAMPLES:
            examples[r['organism_name']][0].add(r['reference_wikidata'])
            examples[r['organism_name']][1].add(r['structure_inchikey'])
plant_genera = {gn for gn, k in by_genus.items() if 'Archaeplastida' in k}
print('[1] VHO genera', len(genera), '| matched any kingdom', len(by_genus),
      '| matched Archaeplastida', len(plant_genera),
      '| plant organisms', len({q for gn in plant_genera for q in by_genus[gn]['Archaeplastida']}))
for gn, k in sorted(by_genus.items()):
    if set(k) != {'Archaeplastida'}:
        print('    non-plant match:', gn, {kk: len(v) for kk, v in k.items()})
for name, (refs, structs) in sorted(examples.items()):
    print('[4]', name, 'refs', len(refs), 'structures', len(structs))

# 2
sheet = {r['organism_name']: r for r in csv.DictReader(open('data/annotation/book-names-sheet-v1.csv', encoding='utf-8-sig'))}
for name in ('Piper methysticum', 'Cinnamomum cassia', 'Euphorbia esula'):
    r = sheet[name]
    rec = json.load(open(GBIF_RAW + f"species-{r['gbif_id']}.json", encoding='utf-8'))
    m = json.load(open(GBIF_RAW + f"match-{r['qid']}.json", encoding='utf-8'))
    print('[2] raw', name, '| LOTUS key', rec.get('scientificName'), rec.get('taxonomicStatus'),
          '-> accepted', rec.get('accepted'), '| basionym', rec.get('basionym'), '| origin', rec.get('origin'),
          '| strict match', m.get('matchType'), m.get('scientificName'))
for name in ('Cinnamomum cassia', 'Piper methysticum', 'Cinnamomum aromaticum'):
    url = 'https://api.gbif.org/v1/species/search?' + urllib.parse.urlencode(
        {'datasetKey': BACKBONE, 'q': name, 'limit': 50})
    time.sleep(0.5)
    res = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))['results']
    hits = [h for h in res if h.get('canonicalName') == name]
    print('[2] live backbone usages named', name, len(hits))
    for h in hits:
        print('     ', h.get('scientificName'), '|', h.get('taxonomicStatus'), '|', h.get('accepted'))

# 3
t = list(csv.DictReader(open('data/derived/wikidata-vi-names-20261214.tsv', encoding='utf-8'), delimiter='\t'))
a = sorted({(r['organism_name'], r['value'], r['kind']) for r in t if r['category'] == 'asciiReview'})
random.seed(20261214)
print('[3] asciiReview distinct values', len(a), '- sample of 25:')
for x in random.sample(a, 25):
    print('     ', ' | '.join(x))

# 5
pool_b = [r for r in sheet.values() if r['pool'] == 'B']
pool_b.sort(key=lambda r: int(r['rank']))
print('[5] pool B top 10:', [r['organism_name'] for r in pool_b[:10]])

# 6
if VIETMEDKG:
    d1 = json.load(open(VIETMEDKG + '/data/benchmark/1hop.json', encoding='utf-8'))
    d2 = json.load(open(VIETMEDKG + '/data/benchmark/2hop.json', encoding='utf-8'))
    pipe = sum('|' in x['answer'] for x in d1 + d2)
    print('[6] VietMedKG questions', len(d1) + len(d2), 'pipe answers', pipe)
    c = collections.Counter(x['question_type'] for x in d2)
    diet2 = c['bệnh_đi_kèm_đến_thực_phẩm_không_nên_ăn'] + c['bệnh_đi_kèm_đến_thực_phẩm_nên_ăn']
    print('[6] two-hop', len(d2), 'accompanying-disease->foods', diet2, '| all types', dict(c))
