"""How often does the paper behind a LOTUS record study another plant? A person reads a random sample.

paper_species.py sorts every (plant, paper) pair by the species that the title and abstract name. This
module has a person check that sorting on pairs drawn at random from two of its kinds: `other` (only
other species of the genus are named) and `own` (the plant is named). `none` and `noText` are left out:
their texts do not say which plant was studied.

    draw     offline: --sizes pairs of each kind, mixed, for vietherb_benchmark.label_page. Every pair of
             a kind has the same chance, also one that was read before; such a pair keeps its label from
             --read and is not shown again. The key tells the kinds: keep it away from the reader
    score    for each kind the share of pairs whose paper does not study the plant, with a 95% interval
             (Wilson), and the share over both kinds, weighted by their sizes, with an interval from the
             two (method of variance estimates recovery, MOVER). Pairs labelled "không rõ" are left out,
             and also counted once as "không" and once as "có"
"""
import argparse
import collections
import csv
import json
import math
import random
from pathlib import Path

from vietherb_ontology.pipeline import IntegrityError

from .feasibility import ROOT, wilson
from .label_page import read, write

PAIRS = ROOT / 'data/derived/pilot-papers-20261228.tsv'
KINDS = 'other', 'own'
KEY = 'item', 'kind', 'doi', 'plant'
YES, NO, UNCLEAR = 'có', 'không', 'không rõ'
SEED = 20270102


def read_pairs(path=PAIRS):
    """{kind: {(DOI, plant name): QID of the plant}}. A paper with two Wikidata items is one paper."""
    out = {k: {} for k in KINDS}
    with open(path, encoding='utf-8', newline='') as fh:
        for r in csv.DictReader(fh, delimiter='\t'):
            if r['kind'] in KINDS:
                out[r['kind']][r['doi'], r['organism_name']] = r['qid']
    if out['other'].keys() & out['own'].keys():
        raise IntegrityError('A pair is of two kinds')
    return out


def draw(pairs, sizes, seen, seed=SEED):
    """Rows of the key, in random order. `seen`: (DOI, plant) read before; these get no item number."""
    rng, drawn = random.Random(seed), []
    for kind in KINDS:
        drawn += [(kind, *at) for at in rng.sample(sorted(pairs[kind]), sizes[kind])]
    rng.shuffle(drawn)
    number, rows = 0, []
    for kind, doi, plant in drawn:
        number += (doi, plant) not in seen
        rows.append(dict(zip(KEY, ('' if (doi, plant) in seen else str(number), kind, doi, plant))))
    return rows


def share(wrong, n, size):
    low, high = wilson(wrong, n)
    return {'wrong': wrong, 'of': n, 'percent': round(100 * wrong / n, 1), 'interval': [low, high],
            'pairs': round(size * wrong / n), 'pairsInterval': [round(size * low / 100), round(size * high / 100)]}


def together(parts, sizes):
    """Percent over all kinds, weighted by size, with the MOVER interval."""
    total = sum(sizes.values())
    weight = {k: sizes[k] / total for k in parts}
    at = {k: 100 * p['wrong'] / p['of'] for k, p in parts.items()}
    mid = sum(weight[k] * at[k] for k in parts)
    low, high = (math.sqrt(sum((weight[k] * (at[k] - p['interval'][i])) ** 2 for k, p in parts.items())) for i in (0, 1))
    return {'percent': round(mid, 1), 'interval': [round(mid - low, 1), round(mid + high, 1)], 'ofPairs': total}


def score(key, labels, sizes):
    """labels: {(DOI, plant): label}"""
    missing = [r for r in key if not labels.get((r['doi'], r['plant']))]
    if missing:
        raise IntegrityError(f'{len(missing)} of {len(key)} pairs have no label')
    counts = {k: collections.Counter(labels[r['doi'], r['plant']] for r in key if r['kind'] == k) for k in KINDS}
    if any(set(c) - {YES, NO, UNCLEAR} for c in counts.values()):
        raise IntegrityError('A label is có, không or không rõ')
    out = {'labels': {k: {at: c[at] for at in (NO, YES, UNCLEAR)} for k, c in counts.items()}}
    for name, as_wrong, counted in (('unclearLeftOut', 0, 0), ('unclearAsWrong', 1, 1), ('unclearAsRight', 0, 1)):
        parts = {k: share(c[NO] + as_wrong * c[UNCLEAR], c[NO] + c[YES] + counted * c[UNCLEAR], sizes[k])
                 for k, c in counts.items()}
        out[name] = {**parts, 'together': together(parts, sizes)}
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('draw', 'score'))
    parser.add_argument('--key', type=Path, required=True)
    parser.add_argument('--sheet', type=Path, required=True)
    parser.add_argument('--read', type=Path, nargs='*', default=[], help='finished sheets of the same question')
    parser.add_argument('--sizes', type=int, nargs=2, metavar=('OTHER', 'OWN'), help='draw')
    args = parser.parse_args(argv)
    pairs = read_pairs()
    labels = {(r['doi'], r['plant']): r['answer'] for p in args.read for r in read(p) if r['answer']}
    if args.command == 'score':
        labels |= {(r['doi'], r['plant']): r['answer'] for r in read(args.sheet)}
        print(json.dumps(score(read(args.key), labels, {k: len(pairs[k]) for k in KINDS}), ensure_ascii=False, indent=2))
        return
    if not args.sizes:
        parser.error('draw needs --sizes')
    if args.key.exists() or args.sheet.exists():
        raise IntegrityError('The sheet or its key exists; choose another name')
    from .text_pairs import SHEET, _pool
    key, pool = draw(pairs, dict(zip(KINDS, args.sizes)), labels), _pool(None)
    plants, rows = {t.rsplit('/', 1)[-1].rsplit(':', 1)[-1]: t for t in pool.name}, []
    for r in key:
        if r['item']:
            title, abstract = pool.texts[r['doi']]
            plant = plants[pairs[r['kind']][r['doi'], r['plant']]]
            rows.append(dict.fromkeys(SHEET, '') | {
                'item': r['item'], 'plant': r['plant'], 'plant_in_text': pool.other_names(plant, r['doi']),
                'doi': r['doi'], 'title': title, 'abstract': abstract or ''})
    write(args.sheet, rows, SHEET)
    write(args.key, key, KEY)
    print(json.dumps({'pairs': len(key), 'readBefore': len(key) - len(rows), 'toRead': len(rows),
                      'titleOnly': sum(not r['abstract'] for r in rows), 'papers': len({r['doi'] for r in rows}),
                      'plants': len({r['plant'] for r in rows})}))


if __name__ == '__main__':
    main()
