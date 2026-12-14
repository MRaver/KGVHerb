"""Second audit pass: P2c candidate counts, family-match kingdoms, Euphorbiaceae top species,
and VHO structural facts (blank nodes, cycles, multiple parents, roots)."""
import collections
import csv
import gzip
import sys

from rdflib import BNode, Graph, RDFS, URIRef

root, owl = sys.argv[1], sys.argv[2]
NS = 'http://www.semanticweb.org/metruoi/ontologies/2017/2/VHO#'
g = Graph()
g.parse(owl, format='xml')
bnodes = {x for t in g for x in t if isinstance(x, BNode)}
par = collections.defaultdict(set)
for c, p in g.subject_objects(RDFS.subClassOf):
    par[c].add(p)
multi = [c for c, ps in par.items() if len(ps) > 1]


def anc(n):
    s, st = set(), [n]
    while st:
        for p in par.get(st.pop(), ()):
            if p not in s:
                s.add(p)
                st.append(p)
    return s


cyc = [c for c in par if c in anc(c)]
nodes = set(par) | {p for ps in par.values() for p in ps}
roots = [n for n in nodes if n not in par and str(n).startswith(NS)]
desc = {str(r).split('#')[-1]: sum(1 for n in par if r in anc(n)) for r in roots}
print('VHO blankNodes', len(bnodes), 'multiParent', len(multi), 'cycles', len(cyc), 'roots', desc)

plant_fams = set()
ROOT = URIRef(NS + 'plantae_family')
for n in par:
    loc = str(n)[len(NS):].lower()
    if ROOT in anc(n) and (loc.endswith('aceae') or loc in ('compositae', 'leguminosae')):
        plant_fams.add(loc)

frozen_orgs = set()
with gzip.open(root + '/260413_frozen.csv.gz', 'rt', encoding='utf-8', newline='') as fh:
    for r in csv.DictReader(fh):
        frozen_orgs.add(r['organism_wikidata'])
kingdom = {}
fam_kingdoms = collections.defaultdict(collections.Counter)
euph = collections.defaultdict(lambda: [set(), set()])
with gzip.open(root + '/260413_frozen_metadata.csv.gz', 'rt', encoding='utf-8', newline='') as fh:
    for r in csv.DictReader(fh):
        q = r['organism_wikidata']
        k = r['organism_taxonomy_02kingdom'].strip()
        if k and q not in kingdom:
            kingdom[q] = k
        f = r['organism_taxonomy_06family'].strip().lower()
        if f in plant_fams:
            fam_kingdoms[f][k or 'BLANK'] += 1
        if r['organism_taxonomy_06family'] == 'Euphorbiaceae':
            e = euph[r['organism_name']]
            e[0].add(r['reference_wikidata'])
            e[1].add(r['structure_inchikey'])
cand = collections.Counter(kingdom.get(q, 'NO_METADATA_KINGDOM') for q in frozen_orgs)
print('frozen organisms', len(frozen_orgs), 'by metadata kingdom', dict(cand))
print('VHO plant families matched in LOTUS', len(fam_kingdoms))
nonplant = {f: dict(c) for f, c in fam_kingdoms.items() if set(c) - {'Archaeplastida'}}
print('matched families with non-Archaeplastida rows:', nonplant)
top = sorted(euph.items(), key=lambda kv: (-len(kv[1][0]), kv[0]))[:6]
for name, (refs, structs) in top:
    print('  euph', name, 'refs', len(refs), 'structures', len(structs))
