"""How far does a search get on question types V1 and K1 when nothing is read?

Questions (candidates of the first 80 rows, not a benchmark): "is compound C recorded in plant
T?" for the pairs of vietherb_benchmark.text_pairs.
    recorded    LOTUS records the pair for a paper that names both: yes, most likely
    silent      the same compounds, another plant of the family without a record: no
    unrecorded  some paper names both, no record: a reader has to decide

rule    says yes when one title or abstract names both
bm25    share of the questions with a text that names both among the first k texts found
auc     chance that the best BM25 score is higher for a recorded pair than for the other
        kind: 0.5 means the score cannot tell them apart

    $env:PYTHONPATH='src'; .\\venv\\Scripts\\python.exe -B tools/benchmark_checks_20261228/search_only.py
"""
import bisect
import json
import random
from pathlib import Path

from vietherb_benchmark import text_pairs as tp
from vietherb_benchmark.bm25 import Bm25

QUESTION = 'Theo KGVHerb, chất {} có được ghi nhận trong cây {} không?'
FIRST_K = (1, 5, 10)
SAMPLE = 1000       # at most, of each kind


def auc(high, low):
    low = sorted(low)
    return sum(bisect.bisect_left(low, x) + bisect.bisect_right(low, x) for x in high) / (2 * len(high) * len(low))


def main():
    pool = tp._pool(tp.FIRST)
    kind = tp.sort_pairs(pool.together, pool.papers)
    name = {c: n for found in pool.asked.by_key.values() for c, (n, _) in found.items()}
    recorded = sorted(p for p, k in kind.items() if k == 'recorded')
    partners = tp.silent_partners(recorded, pool.papers, pool.close)
    kinds = {'recorded': recorded, 'silent': sorted({(c, x) for (c, _), xs in partners.items() for x in xs}),
             'unrecorded': sorted(p for p, k in kind.items() if k == 'unrecorded')}
    rng, search = random.Random(tp.SEED), Bm25({d: '. '.join(x) for d, x in pool.texts.items()})
    result, best = {}, {}
    for k, pairs in kinds.items():
        asked = rng.sample(pairs, min(SAMPLE, len(pairs)))
        found = {(c, t): search.search(QUESTION.format(name[c], pool.name[t]), max(FIRST_K)) for c, t in asked}
        best[k] = [hits[0][1] if hits else 0 for hits in found.values()]
        result[k] = {'pairs': len(pairs), 'ruleSaysYes': round(sum(p in pool.together for p in pairs) / len(pairs), 4),
                     'asked': len(asked)}
        if k != 'silent':
            result[k]['bm25FindsATextWithBoth'] = {str(n): round(sum(
                any(d in pool.together[p] for d, _ in hits[:n]) for p, hits in found.items()) / len(asked), 3)
                for n in FIRST_K}
    result['aucOfTheBestScore'] = {k: round(auc(best['recorded'], best[k]), 3) for k in ('silent', 'unrecorded')}
    result['texts'] = len(pool.texts)
    Path(__file__).with_suffix('.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
