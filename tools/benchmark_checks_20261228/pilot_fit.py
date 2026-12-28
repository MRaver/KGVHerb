"""Do the 80 chosen species carry the planned numbers of questions? Measurement only, draws nothing.

    PYTHONPATH=src python tools/benchmark_checks_20261228/pilot_fit.py       (about 2 minutes)

V: pairs named by exactly one text, and how many of them fit the limits of text_pairs.draw (the best
of five seeds). G: settled questions with short names, one per subject and type; either every record
behind the answer is about a pilot plant, or no record is about a trial plant.
"""
import collections
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from vietherb_benchmark import evaluate, graph_questions, text_pairs

SHEET = graph_questions.ROOT / 'data/annotation/book-names-sheet-v3.csv'


def pilot():
    with SHEET.open(encoding='utf-8-sig', newline='') as fh:
        return {f"wikidata:{r['qid']}" for r in csv.DictReader(fh)}


def fits(pairs, kind):
    """The largest list that text_pairs.draw can make of these pairs."""
    best = 0
    for seed in range(5):
        low, high = 0, len(pairs)
        while low < high:
            middle = (low + high + 1) // 2
            try:
                text_pairs.draw(pairs, {kind: middle}, seed)
                low = middle
            except text_pairs.IntegrityError:
                high = middle - 1
        best = max(best, low)
    return best


def text_side():
    own, pool, out = pilot(), text_pairs._pool(None), {}
    test_part = pool.parts(text_pairs._examples())['benchmark']
    for kind in text_pairs.DRAWN:
        for name, plants in (('pilot', own), ('test part', pool.close.keys())):
            pairs = {p: (kind, doi) for p, (doi, _) in test_part.items() if pool.kind[p] == kind and p[1] in plants}
            out[f'{kind}, {name}'] = {'pairs': len(pairs), 'withinTheLimits': fits(pairs, kind)}
    return out


def graph_side():
    plan, facts, others = graph_questions.load(True)
    twins, own = evaluate.twin_groups(plan), pilot()
    trial = evaluate.load_trial_plants(twins)
    if own & trial:
        raise SystemExit('a pilot plant is also a trial plant')
    return {name: dict(collections.Counter(q['type'] for q in evaluate.draw(facts, others, twins, 10 ** 6, plants=plants)))
            for name, plants in (('pilot', own), ('test part', facts.of_taxon.keys() - trial))}


def main():
    with ProcessPoolExecutor(2) as pool:
        v, g = pool.submit(text_side), pool.submit(graph_side)
        text = json.dumps({'V': v.result(), 'G': g.result()}, indent=1)
    Path(__file__).with_suffix('.json').write_text(text + '\n', encoding='utf-8', newline='\n')
    print(text)


if __name__ == '__main__':
    main()
