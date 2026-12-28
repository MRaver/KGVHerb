"""How many of the records that their paper does not support does the name rule find?

The rule of docs/PAPER_SPECIES_CHECK.md calls a record doubtful when its paper names another
species of the genus only. A method that uses it as its check can only be as good as it is, so
this puts together the share of "không" that reading found in each kind of recorded pair:
    thePlant         a cited text names the compound and the plant
    anotherSpecies   none does, but one names the compound and another species of the genus
    noSpecies        those that name the compound name no species of the genus
Pairs without a cited text that names the compound are not counted: there a title or abstract
says nothing either way. Plants with twins or without a settled name are left out.

One reader (Claude), so a rough estimate and no gold label. The readings:
    named_together_reading.tsv   48 pairs of thePlant, from the first 80 rows of the sheet
    other_species_reading.tsv    59 pairs of anotherSpecies, from the same rows
    recorded_pairs_reading.tsv   sample noSpeciesNamed, 45 pairs drawn from 153 plants

    $env:PYTHONPATH='src'; .\\venv\\Scripts\\python.exe -B tools/benchmark_checks_20261228/what_the_name_rule_misses.py
"""
import collections
import csv
import functools
import json
from pathlib import Path

from vietherb_benchmark import text_pairs as tp
from vietherb_benchmark.feasibility import wilson

HERE = Path(__file__).parent


def rows(name):
    with open(HERE / name, encoding='utf-8', newline='') as fh:
        return list(csv.DictReader(fh, delimiter='\t'))


def readings():
    together = [r for r in rows('named_together_reading.tsv')
                if r['kept_by_final_rules'] == '1' and r['read_before'] != '1' and r['kind'] == 'recorded']
    return {'thePlant': [r['by_guide'] for r in together],
            'anotherSpecies': [r['by_guide'] for r in rows('other_species_reading.tsv')],
            'noSpecies': [r['by_guide'] for r in rows('recorded_pairs_reading.tsv') if r['sample'] == 'noSpeciesNamed']}


def count():
    pool, sort = tp._pool(None), tp._papers_sorted()
    text = {d: '. '.join(t) for d, t in pool.texts.items()}
    compounds, plants = functools.cache(pool.asked), functools.cache(pool.plants)
    out = collections.Counter()
    for (c, t), cited in pool.papers.items():
        naming = [d for d in cited if d in text and c in compounds(text[d])] if t not in pool.unclear else ()
        if naming:
            kinds = {'own' if t in plants(text[d]) else sort.get((t, d)) for d in naming}
            out['thePlant' if 'own' in kinds else 'anotherSpecies' if 'other' in kinds else 'noSpecies'] += 1
    return out


def main():
    pairs, result, unsupported = count(), {}, {}
    for kind, labels in readings().items():
        no = labels.count('không')
        unsupported[kind] = pairs[kind] * no / len(labels)
        result[kind] = {'pairs': pairs[kind], 'read': len(labels), 'labels': dict(collections.Counter(labels)),
                        'notStatedPercent': round(100 * no / len(labels)),
                        'interval95': wilson(no, len(labels)), 'estimatedPairsNotStated': round(unsupported[kind])}
    result['shareFoundByTheRulePercent'] = round(100 * unsupported['anotherSpecies'] / sum(unsupported.values()))
    Path(__file__).with_suffix('.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n',
                                                   encoding='utf-8', newline='\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
