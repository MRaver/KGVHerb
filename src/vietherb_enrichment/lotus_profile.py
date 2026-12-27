"""Deterministic profile of a LOTUS frozen_metadata export, plus name-level
overlap with VHO plant taxa. Reads the verified local artifact only.

Output (data/profiles/lotus-<version>.json) records the input SHA-256 from the
acquisition manifest so every number is traceable to exact bytes.

VHO overlap rules (name level, not reviewed):
- family and genus names count only in rows of the VHO kingdom (Archaeplastida).
  The same spelling can name a taxon in another kingdom: VHO's plant genus
  anabaena (Anabaena A.Juss., Euphorbiaceae; GBIF: synonym of Romanoa Trevis.)
  is spelt like the cyanobacterium Anabaena Bory ex Bornet & Flahault, which
  LOTUS lists with an empty kingdom. Names seen only outside the kingdom are
  reported, not counted.
- family names are compared after folding the ICN Art. 18.5 names of long usage
  onto their -aceae nom. alt. (VHO compositae = LOTUS Asteraceae).
- species names are compared with the VHO local name and with VHO rdfs:label
  (euphorbia_hira has the label "euphorbia hirta"@en).
"""
import argparse
import collections
import csv
import gzip
import json
from pathlib import Path

from vietherb_ontology.pipeline import IntegrityError

from .vho_taxa import family_key, label_key

ROOT = Path(__file__).resolve().parents[2]
TRIPLET = ('structure_inchikey', 'organism_wikidata', 'reference_wikidata')
FILL_COLUMNS = ('reference_doi', 'structure_nameTraditional', 'organism_taxonomy_gbifid',
                'organism_taxonomy_ncbiid', 'organism_taxonomy_06family',
                'organism_taxonomy_08genus', 'organism_taxonomy_09species')
FOCUS_FAMILY = 'Euphorbiaceae'
# LOTUS organism_taxonomy_02kingdom value for plants (Open Tree of Life naming;
# it also covers green and red algae).
VHO_KINGDOM = 'Archaeplastida'
TOP_N = 25
csv.field_size_limit(1 << 30)


def blank(value):
    return value is None or value.strip() in ('', 'NA')


def iter_rows(path):
    with gzip.open(path, 'rt', encoding='utf-8', newline='') as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in (*TRIPLET, *FILL_COLUMNS, 'organism_name', 'manual_validation',
                               'organism_taxonomy_02kingdom') if c not in reader.fieldnames]
        if missing:
            raise IntegrityError('LOTUS export lacks expected columns')
        yield from reader


def profile(rows, vho_taxa, focus_family=FOCUS_FAMILY, top_n=TOP_N, vho_kingdom=VHO_KINGDOM):
    n = 0
    triplets = set()
    fill = collections.Counter()
    validation = collections.Counter()
    kingdoms = collections.Counter()
    organisms, structures, references = set(), set(), set()
    family_orgs = collections.defaultdict(set)  # rows of vho_kingdom only
    genus_orgs = collections.defaultdict(set)
    # names in rows of any other (or no) kingdom: name -> kingdom -> organisms
    family_orgs_other = collections.defaultdict(lambda: collections.defaultdict(set))
    genus_orgs_other = collections.defaultdict(lambda: collections.defaultdict(set))
    focus = {'rows': 0, 'organisms': set(), 'structures': set(), 'references': set()}
    per_species = collections.defaultdict(lambda: {'rows': 0, 'structures': set(),
                                                   'references': set(), 'genus': None,
                                                   'gbifid': None, 'wikidata': set()})
    for row in rows:
        n += 1
        triplets.add(tuple(row[c] for c in TRIPLET))
        for c in FILL_COLUMNS:
            if not blank(row[c]):
                fill[c] += 1
        validation[row['manual_validation'] or 'EMPTY'] += 1
        kingdom = row['organism_taxonomy_02kingdom'] or 'EMPTY'
        kingdoms[kingdom] += 1
        org = row['organism_wikidata']
        organisms.add(org)
        structures.add(row['structure_inchikey'])
        references.add(row['reference_wikidata'])
        family = row['organism_taxonomy_06family']
        genus = row['organism_taxonomy_08genus']
        in_kingdom = kingdom == vho_kingdom
        if not blank(family):
            if in_kingdom:
                family_orgs[family_key(family)].add(org)
            else:
                family_orgs_other[family_key(family)][kingdom].add(org)
        if not blank(genus):
            if in_kingdom:
                genus_orgs[genus.lower()].add(org)
            else:
                genus_orgs_other[genus.lower()][kingdom].add(org)
        if family == focus_family:
            focus['rows'] += 1
            focus['organisms'].add(org)
            focus['structures'].add(row['structure_inchikey'])
            focus['references'].add(row['reference_wikidata'])
            species = row['organism_taxonomy_09species']
            if not blank(species):
                s = per_species[species]
                s['rows'] += 1
                s['structures'].add(row['structure_inchikey'])
                s['references'].add(row['reference_wikidata'])
                s['genus'] = genus
                s['wikidata'].add(org)
                if not blank(row['organism_taxonomy_gbifid']):
                    s['gbifid'] = row['organism_taxonomy_gbifid']

    def plain_keys(t):
        return [(t['matchName'], None)]

    def family_keys(t):
        key = family_key(t['matchName'])
        return [(key, None if key == t['matchName'] else
                 f'ICN Art. 18.5 family name, compared as its nom. alt. {key}')]

    def species_keys(t):
        keys = [(t['matchName'], None)]
        for value, lang in t.get('labels', ()):
            keys.append((label_key(value), f'rdfs:label "{value}"' + (f'@{lang}' if lang else '')))
        return keys

    def overlap(rank, index, keys=plain_keys, other=None):
        """VHO names of one rank heuristic found in a LOTUS name -> organisms index.
        keys(t) gives (lookup key, rule note) pairs, tried in order; a note is
        reported for every name matched by a rule other than its plain local name."""
        by_name = {}
        for t in vho_taxa:
            if t['rankHeuristic'] == rank:
                by_name.setdefault(t['matchName'], t)
        matched, unmatched, via, orgs = [], [], {}, set()
        for name in sorted(by_name):
            hit = next(((k, note) for k, note in keys(by_name[name]) if k in index), None)
            if hit is None:
                unmatched.append(name)
                continue
            matched.append(name)
            orgs |= index[hit[0]]
            if hit[1]:
                via[name] = hit[1]
        result = {'vhoNames': len(by_name), 'matchedInLotus': len(matched),
                  'lotusOrganismsUnderMatched': len(orgs), 'unmatchedSample': unmatched[:20]}
        if via:
            result['matchedVia'] = via
        if other is not None:
            outside = {}
            for name in unmatched:
                key = next((k for k, _ in keys(by_name[name]) if k in other), None)
                if key is not None:
                    outside[name] = {k: len(v) for k, v in sorted(other[key].items())}
            result['kingdomFilter'] = vho_kingdom
            result['matchedOnlyOutsideKingdom'] = outside
        return result

    species_index = collections.defaultdict(set)
    for name, s in per_species.items():
        species_index[label_key(name)] |= s['wikidata']

    top = sorted(per_species.items(),
                 key=lambda kv: (-len(kv[1]['references']), -len(kv[1]['structures']), kv[0]))
    return {
        'rows': n,
        'uniqueTriplets': len(triplets),
        'rowsBeyondUniqueTriplets': n - len(triplets),
        'uniqueOrganisms': len(organisms),
        'uniqueStructures': len(structures),
        'uniqueReferences': len(references),
        'fillCounts': {c: fill[c] for c in FILL_COLUMNS},
        'manualValidation': dict(sorted(validation.items())),
        'kingdoms': dict(kingdoms.most_common()),
        'focusFamily': {'name': focus_family, 'rows': focus['rows'],
                        'organisms': len(focus['organisms']),
                        'structures': len(focus['structures']),
                        'references': len(focus['references']),
                        'species': len(per_species)},
        'focusTopSpeciesByReferences': [
            {'species': k, 'genus': v['genus'], 'gbifid': v['gbifid'],
             'organismWikidata': sorted(v['wikidata']), 'rows': v['rows'],
             'structures': len(v['structures']), 'references': len(v['references'])}
            for k, v in top[:top_n]],
        # species: focus-family species only, as before
        'vhoOverlap': {'family': overlap('family', family_orgs, family_keys, family_orgs_other),
                       'genus': overlap('genus', genus_orgs, plain_keys, genus_orgs_other),
                       'species': overlap('species', species_index, species_keys)},
    }


def main(argv=None):
    from .vho_taxa import load_plant_taxa
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--manifest', type=Path,
                        default=ROOT / 'data/manifests/lotus-frozen-260413.json')
    parser.add_argument('--out', type=Path, default=ROOT / 'data/profiles/lotus-260413.json')
    args = parser.parse_args(argv)
    manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
    entry = next(f for f in manifest['files'] if f['name'].endswith('_frozen_metadata.csv.gz'))
    path = ROOT / entry['rawPath']
    from .acquire import _hashes
    if _hashes(path)['sha256'] != entry['sha256']:
        raise IntegrityError('Local LOTUS file does not match its manifest')
    taxa = load_plant_taxa()
    result = {'input': {'artifact': manifest['artifact'], 'doi': manifest['doi'],
                        'license': manifest['license'], 'file': entry['name'],
                        'sha256': entry['sha256']},
              'vhoPlantTaxa': dict(collections.Counter(t['rankHeuristic'] for t in taxa)),
              **profile(iter_rows(path), taxa)}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps({k: result[k] for k in ('rows', 'uniqueTriplets', 'focusFamily',
                                              'vhoPlantTaxa')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
