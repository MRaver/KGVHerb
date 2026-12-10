"""Deterministic profile of a LOTUS frozen_metadata export, plus name-level
overlap with VHO plant taxa. Reads the verified local artifact only.

Output (data/profiles/lotus-<version>.json) records the input SHA-256 from the
acquisition manifest so every number is traceable to exact bytes.
"""
import argparse
import collections
import csv
import gzip
import json
from pathlib import Path

from vietherb_ontology.pipeline import IntegrityError

ROOT = Path(__file__).resolve().parents[2]
TRIPLET = ('structure_inchikey', 'organism_wikidata', 'reference_wikidata')
FILL_COLUMNS = ('reference_doi', 'structure_nameTraditional', 'organism_taxonomy_gbifid',
                'organism_taxonomy_ncbiid', 'organism_taxonomy_06family',
                'organism_taxonomy_08genus', 'organism_taxonomy_09species')
FOCUS_FAMILY = 'Euphorbiaceae'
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


def profile(rows, vho_taxa, focus_family=FOCUS_FAMILY, top_n=TOP_N):
    n = 0
    triplets = set()
    fill = collections.Counter()
    validation = collections.Counter()
    kingdoms = collections.Counter()
    organisms, structures, references = set(), set(), set()
    family_orgs = collections.defaultdict(set)
    genus_orgs = collections.defaultdict(set)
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
        kingdoms[row['organism_taxonomy_02kingdom'] or 'EMPTY'] += 1
        org = row['organism_wikidata']
        organisms.add(org)
        structures.add(row['structure_inchikey'])
        references.add(row['reference_wikidata'])
        family = row['organism_taxonomy_06family']
        genus = row['organism_taxonomy_08genus']
        if not blank(family):
            family_orgs[family.lower()].add(org)
        if not blank(genus):
            genus_orgs[genus.lower()].add(org)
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

    def overlap(rank, index):
        names = sorted({t['matchName'] for t in vho_taxa if t['rankHeuristic'] == rank})
        matched = [m for m in names if m in index]
        return {'vhoNames': len(names), 'matchedInLotus': len(matched),
                'lotusOrganismsUnderMatched': len(set().union(*(index[m] for m in matched)))
                if matched else 0,
                'unmatchedSample': [m for m in names if m not in index][:20]}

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
        'vhoOverlap': {'family': overlap('family', family_orgs),
                       'genus': overlap('genus', genus_orgs),
                       'species': overlap('species', {k.lower(): v for k, v in
                                                      per_species.items()})},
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
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: result[k] for k in ('rows', 'uniqueTriplets', 'focusFamily',
                                              'vhoPlantTaxa')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
