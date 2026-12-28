"""What can a title or abstract say about a LOTUS record, by matching names?

A record is a compound (stereoisomers merged), a plant and a cited paper. Each falls into one:
    namesBoth               the text names the plant and the compound; whether it says that the
                            plant contains the compound only a reader can tell
    namesThePlant           but not the compound, or the compound has no name to look for
    ambiguousSynonym        the plant only by a synonym that GBIF also gives to another species
    namesAnotherSpecies     of the plant's genus only another species
    namesNoSpecies          of the plant's genus
    noText                  neither source has the paper
openFullText: records whose paper is open access in Europe PMC.

    $env:PYTHONPATH='src'; .\\venv\\Scripts\\python.exe -B tools/benchmark_checks_20261228/what_texts_confirm.py
"""
import collections
import functools
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from vietherb_benchmark import text_pairs as tp

EUROPE_PMC = tp.ROOT / 'data/raw/papers' / tp.SNAPSHOTS['europepmc']


def open_access():
    out = set()
    for path in EUROPE_PMC.glob('europepmc-*.json'):
        for r in json.loads(path.read_bytes())['resultList']['result']:
            if r.get('isOpenAccess') == 'Y' and r.get('doi'):
                out.add(r['doi'].lower())
    return out


def count(limits):
    pool, sort, is_open = tp._pool(limits), tp._papers_sorted(), open_access()
    text = {d: '. '.join(t) for d, t in pool.texts.items()}
    plants, compounds = functools.cache(pool.plants), functools.cache(pool.asked)
    status, full = collections.Counter(), 0
    for (c, t), papers in pool.papers.items():
        for d in papers:
            full += d in is_open
            if d not in text:
                status['noText'] += 1
            elif t in plants(text[d]):
                status['namesBoth' if c in compounds(text[d]) else 'namesThePlant'] += 1
            else:
                status[{'own': 'ambiguousSynonym', 'other': 'namesAnotherSpecies'}.get(
                    sort.get((t, d)), 'namesNoSpecies')] += 1
    records, cited = sum(status.values()), {d for papers in pool.papers.values() for d in papers}
    return {'records': records, 'percent': {k: round(100 * n / records, 1) for k, n in status.most_common()},
            'openFullText': {'recordsPercent': round(100 * full / records, 1), 'papers': len(cited & is_open),
                             'papersPercent': round(100 * len(cited & is_open) / len(cited), 1)}}


def main():
    with ProcessPoolExecutor(2) as ex:
        out = dict(zip(('all300', 'first80'), ex.map(count, (None, tp.FIRST))))
    Path(__file__).with_suffix('.json').write_text(json.dumps(out, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
