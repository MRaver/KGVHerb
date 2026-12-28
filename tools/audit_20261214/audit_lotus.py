"""Independent recount of LOTUS 260413 facts quoted in docs (audit, no project imports)."""
import collections
import csv
import gzip
import json
import sys

root = sys.argv[1]
FROZEN = root + '/260413_frozen.csv.gz'
META = root + '/260413_frozen_metadata.csv.gz'


def rows(path):
    with gzip.open(path, 'rt', encoding='utf-8', newline='') as fh:
        yield from csv.DictReader(fh)


out = {}
# frozen
n = 0
trip = set()
mv = collections.Counter()
doi = 0
refwd = 0
for r in rows(FROZEN):
    n += 1
    trip.add((r['structure_inchikey'], r['organism_wikidata'], r['reference_wikidata']))
    mv[r['manual_validation']] += 1
    doi += bool(r['reference_doi'].strip())
    refwd += bool(r['reference_wikidata'].strip())
out['frozen'] = {'rows': n, 'uniqueTriplets': len(trip), 'manualValidation': dict(mv),
                 'rowsWithDoi': doi, 'rowsWithRefWikidata': refwd}

# metadata
n = 0
mtrip = set()
mmv = collections.Counter()
kingdom = collections.Counter()
orgs, structs, refs = set(), set(), set()
fill = collections.Counter()
euph = {'rows': 0, 'orgs': set(), 'orgNames': set(), 'species': set(), 'structs': set(), 'refs': set()}
genus_names = set()
family_names = set()
for r in rows(META):
    n += 1
    mtrip.add((r['structure_inchikey'], r['organism_wikidata'], r['reference_wikidata']))
    mmv[r['manual_validation']] += 1
    kingdom[r['organism_taxonomy_02kingdom']] += 1
    orgs.add(r['organism_wikidata']); structs.add(r['structure_inchikey']); refs.add(r['reference_wikidata'])
    for col, key in (('reference_doi', 'doi'), ('organism_taxonomy_gbifid', 'gbif'),
                     ('organism_taxonomy_ncbiid', 'ncbi'), ('organism_taxonomy_06family', 'family'),
                     ('organism_taxonomy_08genus', 'genus'), ('organism_taxonomy_09species', 'species'),
                     ('structure_nameTraditional', 'nameTraditional')):
        v = r[col].strip()
        if v and v != 'NA':
            fill[key] += 1
    g = r['organism_taxonomy_08genus'].strip()
    if g and g != 'NA':
        genus_names.add(g.lower())
    f = r['organism_taxonomy_06family'].strip()
    if f and f != 'NA':
        family_names.add(f.lower())
    if r['organism_taxonomy_06family'] == 'Euphorbiaceae':
        euph['rows'] += 1
        euph['orgs'].add(r['organism_wikidata'])
        euph['orgNames'].add(r['organism_name'])
        sp = r['organism_taxonomy_09species'].strip()
        if sp and sp != 'NA':
            euph['species'].add(sp)
        euph['structs'].add(r['structure_inchikey'])
        euph['refs'].add(r['reference_wikidata'])
out['metadata'] = {'rows': n, 'uniqueTriplets': len(mtrip), 'manualValidation': dict(mmv),
                   'kingdom': dict(kingdom), 'uniqueOrganisms': len(orgs),
                   'uniqueStructures': len(structs), 'uniqueReferences': len(refs), 'fill': dict(fill)}
out['tripletDiff'] = {'onlyFrozen': len(trip - mtrip), 'onlyMetadata': len(mtrip - trip)}
out['euphorbiaceae'] = {k: (v if isinstance(v, int) else len(v)) for k, v in euph.items()}
json.dump({'genus': sorted(genus_names), 'family': sorted(family_names)},
          open(sys.argv[2], 'w', encoding='utf-8'))
print(json.dumps(out, ensure_ascii=False, indent=1))
