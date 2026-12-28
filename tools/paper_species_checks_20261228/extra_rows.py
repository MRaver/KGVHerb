"""When a paper names only another species, does LOTUS list that species for the paper too?

For every (taxon, paper) pair of kind `other` this looks up the other organisms that LOTUS
260413 lists for the same paper, and asks whether the species named in the title or
abstract is one of them: for the paper at all, for the same compound (same InChIKey), or
for the same skeleton (first block of the InChIKey, any stereo form). If it is, the pair
under study is an extra row beside the right one. Offline; writes extra_rows.json.

    python -B tools/paper_species_checks_20261228/extra_rows.py     (PYTHONPATH=src)
"""
import collections
import csv
import json
from pathlib import Path

from vietherb_benchmark.paper_species import binomial, same_epithet
from vietherb_enrichment.wikidata_names import _csv

ROOT = Path(__file__).resolve().parents[2]
FLAT = '-UHFFFAOYSA-'       # second block of an InChIKey without stereochemistry


def main():
    csv.field_size_limit(1 << 30)
    with open(ROOT / 'data/derived/pilot-papers-20261228.tsv', encoding='utf-8', newline='') as fh:
        rows = {(r['qid'], r['reference']): r for r in csv.DictReader(fh, delimiter='\t')}
    other = {at: r for at, r in rows.items() if r['kind'] == 'other'}
    papers = {paper for _, paper in other}
    listed = collections.defaultdict(set)       # paper / (paper, key) / (paper, skeleton)
    compounds, flat = collections.defaultdict(set), collections.defaultdict(collections.Counter)
    seen = set()
    for row in _csv(ROOT / 'data/raw/lotus/260413/260413_frozen.csv.gz'):
        qid, paper = (row[k].rsplit('/', 1)[-1] for k in ('organism_wikidata',
                                                          'reference_wikidata'))
        key = row['structure_inchikey']
        if (qid, paper) in rows and (qid, paper, key) not in seen:
            seen.add((qid, paper, key))
            flat[rows[qid, paper]['kind']][FLAT in key] += 1
        if paper in papers:
            compounds[qid, paper].add(key)
            for at in (paper, (paper, key), (paper, key[:14])):
                listed[at].add((qid, binomial(row['organism_name'])))

    def has_named(at, qid, named):
        return any(name and q != qid and any(name[0] == g and same_epithet(name[1], e)
                                             for g, e in named) for q, name in listed[at])
    pairs, records = collections.Counter(), collections.Counter()
    for (qid, paper), r in other.items():
        named = [tuple(n.split(' ', 1)) for n in r['species_named'].split('; ')]
        in_paper = has_named(paper, qid, named)
        pairs['namedSpeciesListedForThePaper' if in_paper else 'namedSpeciesNotListed'] += 1
        for key in compounds[qid, paper]:
            records['sameCompound' if has_named((paper, key), qid, named) else
                    'sameSkeletonOtherStereoForm' if has_named((paper, key[:14]), qid, named) else
                    'onlyOtherCompounds' if in_paper else 'namedSpeciesNotListed'] += 1
    result = {'otherPairs': {'total': len(other), **pairs},
              'otherRecordsByWhatIsListedForTheNamedSpecies': {'total': sum(records.values()),
                                                               **records},
              'recordsWithoutStereochemistryPercent': {
                  k: round(100 * c[True] / sum(c.values()), 1) for k, c in sorted(flat.items())}}
    with open(Path(__file__).with_suffix('.json'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
