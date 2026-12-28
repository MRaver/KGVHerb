"""Do the abstracts that OpenAlex does not have change the share of `other` pairs?

paper_species reads OpenAlex only, and for half of the papers that means the title alone. An
abstract may name the recorded species although the title does not. This sorts every pair
again with the texts of OpenAlex and Europe PMC together and counts the pairs that move.
Offline; prints the result and writes both_sources.json next to this script.

    python -B tools/paper_species_checks_20261228/both_sources.py     (PYTHONPATH=src)
"""
import collections
import json
from pathlib import Path

from vietherb_benchmark import paper_species as ps

OPENALEX, EUROPEPMC = 'pilot-papers-20261228', 'pilot-papers-europepmc-20261228'


def main():
    taxa = ps._taxa()
    pairs, organisms, _, sha = ps._lotus(taxa)
    own, _ = ps._own_names()
    known = ps.known_epithets(organisms | {' '.join(b) for names in own.values() for b in names})
    first, second = ps.load_abstracts(OPENALEX, sha), ps.load_abstracts(EUROPEPMC, sha)
    joined = {}
    for doi in first.keys() | second.keys():
        a, b = first.get(doi, {}).get('openalex', ('', '')), second.get(doi, {}).get('europepmc', ('', ''))
        joined[doi] = {'openalex': tuple(' . '.join(filter(None, part)) for part in zip(a, b))}
    before, after = (ps.analyze(pairs, taxa, own, known, texts) for texts in (first, joined))
    moved, records = collections.Counter(), collections.Counter()
    for a, b in zip(before, after, strict=True):
        assert (a['qid'], a['reference']) == (b['qid'], b['reference'])
        if a['kind'] != b['kind']:
            moved[f"{a['kind']} -> {b['kind']}"] += 1
            records[f"{a['kind']} -> {b['kind']}"] += a['records']
    parts = 'taxonPaperPairs', 'taxonPaperPairsWithAbstract', 'records'
    result = {name: {k: ps.summarize(rows)[k] for k in parts}
              for name, rows in (('openAlexOnly', before), ('bothSources', after))}
    result['moved'] = {k: {'pairs': n, 'records': records[k]} for k, n in moved.most_common()}
    text = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    Path(__file__).with_suffix('.json').write_text(text, encoding='utf-8', newline='\n')
    print(text)


if __name__ == '__main__':
    main()
