"""Every settled question of group G for the first 48 + 32 species, answered again from the two
LOTUS files alone: no plan, no VHO file, no code shared with the answers being checked.

G4 uses the family LOTUS gives a plant, so it also tests the VHO mapping. G1c needs VHO's
classes and is left out.

    $env:PYTHONPATH='src'; .\\venv\\Scripts\\python.exe -B tools/benchmark_checks_20261228/settled_against_raw.py

With `--questions FILE` it checks the drawn questions of that file instead, against the records of all
300 species, and only prints.
"""
import argparse
import collections
import csv
import gzip
import json
from pathlib import Path

from vietherb_benchmark import graph_questions as gq

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / 'data/raw/lotus'
SHEET = ROOT / 'data/annotation/book-names-sheet-v2.csv'
SAME_FAMILY = {'leguminosae': 'fabaceae', 'compositae': 'asteraceae', 'labiatae': 'lamiaceae',
               'cruciferae': 'brassicaceae', 'umbelliferae': 'apiaceae', 'gramineae': 'poaceae'}


def rows(name):
    path = next(RAW.rglob(name))
    with gzip.open(path, 'rt', encoding='utf-8', newline='') as fh:
        yield from csv.DictReader(fh)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--questions', type=Path)
    drawn = parser.parse_args().questions
    csv.field_size_limit(1 << 30)
    asked = collections.defaultdict(list)       # type -> (parameters, answer)
    if drawn:
        with open(SHEET, encoding='utf-8-sig', newline='') as fh:
            species = {r['qid'] for r in csv.DictReader(fh)}
        for line in drawn.read_text(encoding='utf-8').splitlines():
            q = json.loads(line)
            asked[q['type']].append((q['parameters'], q['gold']))
    else:
        _, facts, others = gq.load(True, (48, 32))
        species = {t.split(':')[1] for t in facts.of_taxon}
        for type_, questions in facts.candidates().items():
            if type_ != 'G1c':
                good = [p for p in questions if gq.settled(type_, p, facts, others)]
                asked[type_] = [(p, gq.answer(type_, facts.records(type_, p))) for p in gq.with_short_names(type_, good, facts)]
    papers, plants = collections.defaultdict(set), collections.defaultdict(set)
    for r in rows('260413_frozen.csv.gz'):
        q = r['organism_wikidata'].rsplit('/', 1)[-1]
        if q in species:
            papers[q, r['reference_wikidata'].rsplit('/', 1)[-1]].add(r['structure_inchikey'])
            plants[r['structure_inchikey']].add(q)
    compounds, label, family = collections.defaultdict(set), {}, collections.defaultdict(set)
    for c, qs in plants.items():
        for q in qs:
            compounds[q].add(c)
    for r in rows('260413_frozen_metadata.csv.gz'):
        if r['structure_inchikey'] in plants:
            label.setdefault(r['structure_inchikey'], r['structure_taxonomy_npclassifier_03class'])
        q = r['organism_wikidata'].rsplit('/', 1)[-1]
        if q in species:
            family[q].add(r['organism_taxonomy_06family'].lower())

    def raw_answer(type_, p):
        q = {k: v.split(':')[1] for k, v in p.items() if v.startswith('wikidata:')}
        if type_ == 'G1a':
            return papers[q['taxon'], q['paper']]
        if type_ in ('G1b', 'G5'):
            wanted = p['class'].split(':', 2)[2]
            return {c for c in compounds[q['taxon']] if wanted == label.get(c)}
        if type_ == 'G2':
            return plants[p['compound']]
        if type_ == 'G3':
            return compounds[q['first']] & compounds[q['second']]
        if type_ == 'G6':
            of_plant = [found for (plant, _), found in papers.items() if plant == q['taxon']]
            return set().union(*(found for found in of_plant if p['compound'] in found)) - {p['compound']}
        name = p['vho'].rsplit('#', 1)[-1]
        return {t for t in plants[p['compound']] if SAME_FAMILY.get(name, name) in family[t]}

    result = {}
    for type_, good in asked.items():
        different = []
        for p, found in good:
            raw = raw_answer(type_, p)
            same = (found == len(raw) if type_ == 'G5'
                    else {x.split(':')[-1] for x in found} == raw)
            if not same:
                different.append({'parameters': p, 'answer': found, 'raw': sorted(raw)})
        result[type_] = {'questions': len(good), 'different': len(different), 'examples': different[:5]}
    if not drawn:
        out = Path(__file__).with_suffix('.json')
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
