"""In which LOTUS release does each record of the 300 taxa first appear?

Splits the records of release 260413 by the kind found by paper_species (own / other /
none / noText) and by the oldest of three releases that already has the same compound,
plant and paper: 211220 (the first), 230106, 260413. It also counts what happened to the
records of 211220: kept or gone in 260413. Reads local files only; prints and writes
first_seen.json next to this script.

    python -B tools/paper_species_checks_20261228/first_seen.py     (PYTHONPATH=src)
"""
import collections
import csv
import json
from pathlib import Path

from vietherb_benchmark.paper_species import KINDS, _taxa
from vietherb_enrichment.acquire import _hashes
from vietherb_enrichment.wikidata_names import _csv

ROOT = Path(__file__).resolve().parents[2]
RELEASES = ('211220', '230106', '260413')       # oldest first


def records(version, taxa):
    """{(InChIKey, organism QID): {paper QIDs and DOIs}}: a paper item can be merged into
    another one on Wikidata, so a record counts as the same when either identifier agrees."""
    name = f'{version}_frozen.csv.gz'
    path = ROOT / 'data/raw/lotus' / version / name
    manifest = json.loads((ROOT / f'data/manifests/lotus-frozen-{version}.json').read_bytes())
    if _hashes(path)['sha256'] != next(f['sha256'] for f in manifest['files'] if f['name'] == name):
        raise SystemExit(f'{name} does not match its manifest')
    ids, pairs = collections.defaultdict(set), collections.defaultdict(set)
    for row in _csv(path):
        qid = row['organism_wikidata'].rsplit('/', 1)[-1]
        if qid in taxa:
            paper = row['reference_wikidata'].rsplit('/', 1)[-1]
            doi = (row['reference_doi'] or '').strip().lower()
            key = row['structure_inchikey'], qid
            ids[key] |= {paper} | ({doi} if doi not in ('', 'na') else set())
            pairs[key].add((paper, doi if doi != 'na' else ''))
    return ids, pairs


def main():
    csv.field_size_limit(1 << 30)
    taxa = _taxa()
    ids, pairs = {}, {}
    for version in RELEASES:
        ids[version], pairs[version] = records(version, taxa)
    kind_of, kind_of_doi = {}, {}
    with open(ROOT / 'data/derived/pilot-papers-20261228.tsv', encoding='utf-8', newline='') as fh:
        for r in csv.DictReader(fh, delimiter='\t'):
            kind_of[r['qid'], r['reference']] = r['kind']
            if r['doi']:
                kind_of_doi[r['qid'], r['doi']] = r['kind']

    first = collections.defaultdict(collections.Counter)
    seen = set()
    for (compound, qid), papers in pairs['260413'].items():
        for paper, doi in papers:
            if (compound, qid, paper) in seen:          # one paper item with two DOIs
                continue
            seen.add((compound, qid, paper))
            version = next(v for v in RELEASES
                           if {paper, doi} - {''} & ids[v].get((compound, qid), set()))
            first[version][kind_of[qid, paper]] += 1

    fate, seen = collections.defaultdict(collections.Counter), set()
    for (compound, qid), papers in pairs['211220'].items():
        for paper, doi in papers:
            if (compound, qid, paper) in seen:
                continue
            seen.add((compound, qid, paper))
            kept = {paper, doi} - {''} & ids['260413'].get((compound, qid), set())
            kind = kind_of.get((qid, paper)) or kind_of_doi.get((qid, doi)) or 'pairNotIn260413'
            fate['kept' if kept else 'gone'][kind] += 1

    def table(counts):
        out = {}
        for name, c in counts.items():
            decided = c['own'] + c['other']
            out[name] = {**{k: c[k] for k in (*KINDS, 'pairNotIn260413') if c[k]},
                         'total': sum(c.values()),
                         'otherOfOwnAndOther': round(100 * c['other'] / decided, 1) if decided else None}
        return out
    result = {'recordsOf260413ByOldestRelease': table({v: first[v] for v in RELEASES}),
              'recordsOf211220': table(fate)}
    with open(Path(__file__).with_suffix('.json'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
