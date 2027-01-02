"""Which taxa of the 300-species list occur in Vietnam, and the pilot made of them.

fetch   : for every taxon that gbif_taxa resolved, the distributions GBIF collects from
          checklists, and the number of occurrence records in Vietnam (snapshot).
analyze : offline; data/derived/<id>.tsv and data/profiles/<id>.json.
select  : offline; the pilot, as a new sheet for the names in books: see pilot().

Three kinds of source, because each misses species: the World Checklist of Vascular Plants
(Kew, from the literature; area TDWG:VIE), the other checklists GBIF holds, and GBIF
occurrence records (specimens, sightings). A species is `present` when any of them has it,
wild or cultivated. `absent` only means that none has it: the plant may still grow in
Vietnam, or be in a Vietnamese book as an imported drug. Being present does not mean being
in a book either. No names other than scientific ones are read.
"""
import argparse
import collections
import csv
import json
import re
from pathlib import Path

from vietherb_ontology.pipeline import IntegrityError

from .acquire import _hashes
from .gbif_taxa import ACCEPTED_RESOLUTIONS, BACKBONE, fetch, load_responses
from .pilot_pool import SHEET_COLUMNS, generated_digest, write_sheet

ROOT = Path(__file__).resolve().parents[2]
TAXA = ROOT / 'data/derived/gbif-pilot-20261220.tsv'
SNAPSHOT = 'gbif-pilot-vietnam-20261228'
SPECIES = ROOT / 'data/annotation/book-names-sheet-v2.csv'      # 300 species, ranked in two pools
QUOTAS = {'A': 48, 'B': 32}
WCVP = 'The World Checklist of Vascular Plants (WCVP)'     # one part is '...: Fabaceae'
COL = 'Catalogue of Life'      # one text per species: 'Laos [c]; Vietnam [c]; ?Java'
AREA = 'TDWG:VIE'
PAGE, KEYS_PER_REQUEST = 1000, 80
COLUMNS = ('row', 'qid', 'organism_name', 'gbif_key', 'wcvp_vietnam', 'other_lists_vietnam',
           'gbif_records_vietnam', 'in_vietnam')


def accepted_keys(taxa):
    return sorted({int(t['resolved_key']) for t in taxa
                   if t['resolution'] in ACCEPTED_RESOLUTIONS})


def request_plan(taxa):
    keys = accepted_keys(taxa)
    groups = [keys[i:i + KEYS_PER_REQUEST] for i in range(0, len(keys), KEYS_PER_REQUEST)]
    occurrence = ('/occurrence/search?country=VN&limit=0&facet=speciesKey&facetLimit='
                  f'{2 * KEYS_PER_REQUEST}')
    return ([('backbone-dataset.json', f'/dataset/{BACKBONE}')]
            + [(f'occurrences-{n}.json', occurrence + ''.join(f'&taxonKey={k}' for k in g))
               for n, g in enumerate(groups, start=1)]
            + [(f'distributions-{k}.json', f'/species/{k}/distributions?limit={PAGE}')
               for k in keys])


def wcvp_status(response):
    """native / introduced / no (WCVP knows the species, not in Vietnam) / noData."""
    if not response['endOfRecords']:
        raise IntegrityError('More distribution records than one page')
    listed = [d for d in response['results'] if (d.get('source') or '').startswith(WCVP)]
    here = {(d.get('establishmentMeans') or 'NATIVE').lower()
            for d in listed if d.get('locationId') == AREA}
    if here - {'native', 'introduced'}:
        raise IntegrityError(f'Unknown establishmentMeans: {sorted(here)}')
    return ('native' if 'native' in here else 'introduced' if here else
            'no' if listed else 'noData')


def other_lists(response):
    """Checklists other than WCVP that place the species in Vietnam, wild or cultivated.
    A country written with a question mark is doubtful and does not count."""
    out = set()
    for d in response['results']:
        source, locality = d.get('source') or '', d.get('locality') or ''
        if source == COL:
            here = re.search(r'(?<![?\w])Vietnam\b', locality)
        else:
            here = not source.startswith(WCVP) and (d.get('country') == 'VN'
                                                    or d.get('locationId') == AREA
                                                    or locality == 'Vietnam')
        if here:
            out.add(source)
    return sorted(out)


def records_by_species(responses):
    """{species key: occurrence records in Vietnam} over all grouped requests."""
    out = collections.Counter()
    for name, body in responses.items():
        if name.startswith('occurrences-'):
            for facet in body['facets']:
                out.update({int(c['name']): c['count'] for c in facet['counts']})
    return out


def analyze(taxa, responses):
    records, rows = records_by_species(responses), []
    for t in taxa:
        line = {'row': f"{t['pool']}-{t['rank']}", 'qid': t['qid'],
                'organism_name': t['organism_name'], 'gbif_key': '', 'wcvp_vietnam': '',
                'other_lists_vietnam': '', 'gbif_records_vietnam': '',
                'in_vietnam': 'undecided'}
        if t['resolution'] in ACCEPTED_RESOLUTIONS:
            key = int(t['resolved_key'])
            response = responses[f'distributions-{key}.json']
            status, others = wcvp_status(response), other_lists(response)
            present = status in ('native', 'introduced') or others or records[key]
            line.update(gbif_key=key, wcvp_vietnam=status, other_lists_vietnam='; '.join(others),
                        gbif_records_vietnam=records[key],
                        in_vietnam='present' if present else 'absent')
        rows.append(line)
    return rows


def _place(row):
    pool, rank = row['row'].split('-')
    return pool, int(rank)


def feasibility(rows, quotas):
    """Per pool: how many taxa occur in Vietnam, and the rank at which the quota would be
    full if every one of them (and, second figure, every undecided one) were in the book."""
    out = {}
    for pool, quota in quotas.items():
        mine = sorted((r for r in rows if _place(r)[0] == pool), key=_place)
        count = collections.Counter(r['in_vietnam'] for r in mine)

        def rank_when_full(kinds):
            hits = [_place(r)[1] for r in mine if r['in_vietnam'] in kinds]  # noqa: B023
            return hits[quota - 1] if len(hits) >= quota else None  # noqa: B023
        out[pool] = {'rows': len(mine), 'quota': quota,
                     **{k: count[k] for k in ('present', 'absent', 'undecided')},
                     'presentByWcvp': sum(r['wcvp_vietnam'] in ('native', 'introduced') for r in mine),
                     'presentByOtherLists': sum(bool(r['other_lists_vietnam']) for r in mine),
                     'presentByRecords': sum(bool(r['gbif_records_vietnam']) for r in mine),
                     'rankWhenFullIfAllPresentAreInTheBook': rank_when_full({'present'}),
                     'sameWithUndecided': rank_when_full({'present', 'undecided'})}
    return out


def pilot(species, presence, quotas=QUOTAS):
    """The first 48 species of pool A and the first 32 of pool B, by rank, that at least one
    source finds in Vietnam. In the sheet they stand in the order of their scientific names,
    as in the index of a book: which species belong to the pilot does not depend on the book."""
    present = {r['row'] for r in presence if r['in_vietnam'] == 'present'}
    out = []
    for pool, quota in quotas.items():
        found = sorted((r for r in species if r['pool'] == pool and f"{pool}-{r['rank']}" in present),
                       key=lambda r: int(r['rank']))
        if len(found) < quota:
            raise IntegrityError(f'Pool {pool} has only {len(found)} species found in Vietnam')
        out += found[:quota]
    return sorted(out, key=lambda r: r['organism_name'])


def write_pilot(path, presence):
    with open(SPECIES, encoding='utf-8-sig', newline='') as fh:
        species = list(csv.DictReader(fh))
    if any(r['in_book'] or r['vietnamese_names'] for r in species):
        raise IntegrityError('The list already holds names from a book: the rule may no longer change')
    with open(presence, encoding='utf-8', newline='') as fh:
        rows = pilot(species, list(csv.DictReader(fh, delimiter='\t')))
    write_sheet([{c: r[c] for c in SHEET_COLUMNS} for r in rows], path)
    meta = {'sheet': path.name, 'selectionRule': ' '.join(pilot.__doc__.split()), 'quotas': QUOTAS,
            'inputs': {p.name: _hashes(p)['sha256'] for p in (SPECIES, presence)},
            'wikidataNamesShown': False, 'generatedColumnsSha256': generated_digest(rows)}
    path.with_suffix('.meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2) + '\n',
                                              encoding='utf-8', newline='\n')
    return collections.Counter(r['pool'] for r in rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('fetch', 'analyze', 'select'))
    parser.add_argument('--sheet', type=Path, default=ROOT / 'data/annotation/book-names-sheet-v3.csv',
                        help='select: the new sheet')
    parser.add_argument('--snapshot', default=SNAPSHOT)
    parser.add_argument('--out', default='vietnam-presence-20261228')
    args = parser.parse_args(argv)
    if not all(re.fullmatch(r'[a-z0-9-]+', x) for x in (args.snapshot, args.out)):
        raise IntegrityError('Snapshot id must be lowercase letters, digits and dashes')
    if args.command == 'select':
        print(json.dumps(write_pilot(args.sheet, ROOT / 'data/derived' / f'{args.out}.tsv')))
        return
    with open(TAXA, encoding='utf-8', newline='') as fh:
        taxa = list(csv.DictReader(fh, delimiter='\t'))
    source = {'taxa': TAXA.name, 'taxaSha256': _hashes(TAXA)['sha256']}
    if args.command == 'fetch':
        m = fetch(args.snapshot, request_plan(taxa), input_info=source)
        print(json.dumps({'snapshot': m['snapshot'], 'responses': len(m['responses'])}))
        return
    path = ROOT / 'data/manifests' / f'{args.snapshot}.json'
    manifest = json.loads(path.read_text(encoding='utf-8'))
    if manifest['input'] != source:
        raise IntegrityError('Snapshot was fetched for another taxon table')
    rows = analyze(taxa, load_responses(manifest))
    profile = {'inputs': {**source, 'snapshot': args.snapshot,
                          'snapshotManifestSha256': _hashes(path)['sha256']},
               'pools': feasibility(rows, QUOTAS)}
    with open(ROOT / 'data/derived' / f'{args.out}.tsv', 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS, delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    (ROOT / 'data/profiles' / f'{args.out}.json').write_text(
        json.dumps(profile, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(profile['pools'], indent=2))


if __name__ == '__main__':
    main()
