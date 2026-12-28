"""Which benchmark questions would the recorded uses open up, and do they need both sources?

usesOfATaxon        What is plant T recorded as used for?        taxa with 2-20 uses
taxaOfAUse          Which plants are recorded as used for Z?     uses with 2-10 taxa
referencesOfAUse    Which source records plant T for use Z?      (T, Z) pairs
taxaWithCompoundAndUse  Which plants contain C and are recorded as used for Z?
                    C from LOTUS (short name), Z from Dr. Duke. Answer of 2-5 taxa, and
                    neither half of the question gives the answer alone: at least two more
                    taxa have C, and at least two more have Z.
    settled         the answer stays the same when stereoisomers are merged and when records
                    whose paper names another species only are left out
    meanF1          on the settled ones: naming every plant with C, every plant with Z, the
                    plants with Z that have most compounds, or the commonest plants
Only matches by the sheet name or an unshared synonym count. Writes question_counts.json.

    python -B tools/duke_checks_20261228/question_counts.py     (PYTHONPATH=src)
"""
import collections
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from vietherb_benchmark import graph_questions as gq
from vietherb_benchmark.metrics import set_scores
from vietherb_enrichment.duke_uses import FIRST_RANKS, ROOT

HERE = Path(__file__).resolve().parent


def count(limits):
    _, facts, (supported, merged, *_) = gq.load(True, limits)
    of_use, uses_of = collections.defaultdict(set), collections.defaultdict(set)
    sources = collections.defaultdict(set)
    with open(ROOT / 'data/derived/duke-uses-20261228.tsv', encoding='utf-8', newline='') as fh:
        for x in csv.DictReader(fh, delimiter='\t'):
            taxon = f"wikidata:{x['qid']}"
            if x['name_basis'] in ('sheetName', 'synonym') and taxon in facts.of_taxon:
                of_use[x['use']].add(taxon)
                uses_of[taxon].add(x['use'])
                sources[taxon, x['use']].add(x['reference_code'])
    pairs = [(c, use) for c, taxa in facts.of_compound.items() if facts.readable([c])
             for use, users in of_use.items()
             if 2 <= len(taxa & users) <= 5 and min(len(taxa), len(users)) >= len(taxa & users) + 2]
    settled = [(c, use) for c, use in pairs
               if supported.of_compound[c] & of_use[use] == facts.of_compound[c] & of_use[use]
               == merged.of_compound[gq.skeleton(c)] & of_use[use]]

    def mean_f1(name):
        return round(sum(set_scores(facts.of_compound[c] & of_use[use], name(c, use))['f1']
                         for c, use in settled) / len(settled), 2)
    common = sorted(facts.of_taxon, key=lambda t: (-len(facts.of_taxon[t]), t))
    used = {use: [t for t in common if t in taxa] for use, taxa in of_use.items()}
    sizes = range(1, gq.MAX_GUESS + 1)
    return {'taxa': len(facts.of_taxon), 'taxaWithUses': len(uses_of),
            'usesOfATaxon': sum(2 <= len(u) <= 20 for u in uses_of.values()),
            'taxaOfAUse': sum(2 <= len(t) <= 10 for t in of_use.values()),
            'taxaWithCompoundAndUse': {
                'pairs': len(pairs), 'compounds': len({c for c, _ in pairs}),
                'uses': len({use for _, use in pairs}),
                'settled': len(settled), 'settledCompounds': len({c for c, _ in settled}),
                'settledUses': len({use for _, use in settled}),
                'meanF1': {
                    'everyPlantWithTheCompound': mean_f1(lambda c, use: facts.of_compound[c]),
                    'everyPlantWithTheUse': mean_f1(lambda c, use: of_use[use]),
                    'commonestPlantsWithTheUse': max(mean_f1(lambda c, use: used[use][:k]) for k in sizes),
                    'commonestPlants': max(mean_f1(lambda c, use: common[:k]) for k in sizes)}},
            'referencesOfAUse': {'pairs': len(sources),
                                 'withTwoOrMoreReferences': sum(len(s) > 1 for s in sources.values())}}


if __name__ == '__main__':
    with ProcessPoolExecutor(2) as pool:
        result = dict(zip(('allRows', 'firstRanks'),
                          pool.map(count, (None, (FIRST_RANKS['A'], FIRST_RANKS['B'])))))
    (HERE / 'question_counts.json').write_text(json.dumps(result, indent=2) + '\n',
                                               encoding='utf-8', newline='\n')
    print(json.dumps(result, indent=2))
