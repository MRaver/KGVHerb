"""List questions whose answer in the KG holds an item that is backed only by papers on other plants.

At 5 to 6% of the records of LOTUS the title and abstract of the cited paper name only another
species of the genus (docs/PAPER_SPECIES_CHECK.md). A list or a count that is read off the KG takes
such records in, and no model sees them. This module measures how often, and makes a small set of
questions to try the systems of cited.py on.

    rates    offline: for every question type, how many answers hold such an item
    draw     offline: such questions with their records and the texts of the cited papers, one for
             each subject and type. The file holds abstracts: keep it in .tmp
    score    answers of cited.py against labels of papers: a TSV with doi, plant and label "other",
             "studied" or "unclear". Items with a paper that is "unclear" are left out

The questions are found with the matching of names in evidence.py. So cited-names gets them right by
construction, and a question says nothing about wrong citations that the matching misses.
"""
import argparse
import collections
import csv
import json
import random
from pathlib import Path

from vietherb_benchmark import graph_questions as gq
from vietherb_ontology.pipeline import IntegrityError

from .run import read_lines, write_lines

SEED = 20261229
QUESTIONS = {
    'G1b': 'Theo các bài báo mà KGVHerb dẫn, những chất nào thuộc nhóm {class} (phân loại NPClassifier) '
           'được tìm thấy trong cây {taxon}?',
    'G2': 'Theo các bài báo mà KGVHerb dẫn, chất {compound} được tìm thấy ở những cây nào?',
    'G4': 'Theo các bài báo mà KGVHerb dẫn, những cây nào thuộc họ {vho} (phân loại VHO) có chất {compound}?'}
RATED = 'G1a', 'G1b', 'G2', 'G4', 'G5', 'G6'


class Records:
    """The records behind an answer, each with the levels of its papers (evidence.Evidence.level)."""

    def __init__(self, facts, evidence):
        self.facts, self.evidence, self.known = facts, evidence, {}

    def level(self, compound, plant, paper):
        at = compound[:14], plant, paper
        if at not in self.known:
            self.known[at] = self.evidence.level(at[0], plant, self.facts.label(paper).lower())
        return self.known[at]

    def of(self, type_, p):
        return [{'compound': c, 'plant': t, 'papers': {r: self.level(c, t, r) for r in sorted(papers)}}
                for (c, t), papers in sorted(self.facts.records(type_, p).items())]


def is_wrong(record):
    return all(level == 'otherSpecies' for level in record['papers'].values())


def is_right(record):
    """A paper names the plant, or names the compound and no species of the genus."""
    return any(level in ('rightPlant', 'toRead') for level in record['papers'].values())


def rates(records, candidates, plants):
    """{type: questions about these plants, those with a wrong item, those with only such items}"""
    out = {}
    for type_ in RATED:
        n = collections.Counter(questions=0, withWrongItem=0, onlyWrongItems=0, items=0, wrongItems=0)
        for p in candidates[type_]:
            found = records.of(type_, p)
            if all(r['plant'] in plants for r in found):
                wrong = sum(map(is_wrong, found))
                n.update(questions=1, withWrongItem=wrong > 0, onlyWrongItems=wrong == len(found),
                         items=len(found), wrongItems=wrong)
        out[type_] = dict(n)
    return out


def draw(records, candidates, plants, subject, seed=SEED):
    """One question for each subject and type, with a wrong item and a right one."""
    rng, out = random.Random(seed), []
    for type_ in QUESTIONS:
        used = set()
        for p in rng.sample(candidates[type_], len(candidates[type_])):
            found, about = records.of(type_, p), subject(type_, p)
            if (about not in used and all(r['plant'] in plants for r in found)
                    and any(map(is_wrong, found)) and any(map(is_right, found))):
                used.add(about)
                out.append((type_, p, found))
    return out


def pack(id_, type_, p, found, facts, evidence):
    """One question for cited.py, with names instead of ids."""
    def doi(paper):
        return facts.label(paper).lower()
    papers = list(dict.fromkeys(doi(r) for record in found for r in record['papers']))
    shown = [d for d in papers if d in evidence.text]
    called = {}
    for plant in dict.fromkeys(r['plant'] for r in found):
        names = {n for d in shown for n in (evidence.pool.other_names(plant, d) or '').split('; ')} - {''}
        if names:
            called[facts.label(plant)] = sorted(names)
    return {'id': id_, 'type': type_, 'asksFor': gq.TEMPLATES[type_].asks_for,
            'question': QUESTIONS[type_].format(**{k: facts.label(v) for k, v in p.items()}),
            'records': [{'compound': facts.label(r['compound']), 'plant': facts.label(r['plant']),
                         'papers': {doi(k): level for k, level in r['papers'].items()}} for r in found],
            'plantsAlsoCalled': called,
            'texts': [dict(zip(('doi', 'title', 'abstract'), (d, *evidence.pool.texts[d]))) for d in shown]}


def score(packs, answers, labels):
    """Of the items whose papers studied other plants only: how many are in the answer. Of the other
    items: how many are left. labels: {(doi, plant): label}; a paper without one is taken by its level."""
    from .cited import item
    by_id, out = {a['id']: a for a in answers}, collections.Counter(wrong=0, wrongKept=0, right=0, rightKept=0, unclear=0)
    if set(by_id) != {p['id'] for p in packs}:
        raise IntegrityError('The answer file must hold every question exactly once')
    for one in packs:
        reply = by_id[one['id']]
        out['unreadable'] += bool(reply.get('unreadable'))
        for record in one['records']:
            found = {labels.get((doi, record['plant']), 'other' if level == 'otherSpecies' else 'studied')
                     for doi, level in record['papers'].items()}
            kind = 'right' if 'studied' in found else 'unclear' if 'unclear' in found else 'wrong'
            out[kind] += 1
            if kind != 'unclear':
                out[f'{kind}Kept'] += item(one, record) in (reply.get('answer') or ())
    return dict(out)


def read_labels(path):
    with open(path, encoding='utf-8', newline='') as fh:
        rows = list(csv.DictReader(fh, delimiter='\t'))
    if not all(r['label'] in ('other', 'studied', 'unclear') for r in rows):
        raise IntegrityError('A label is other, studied or unclear')
    return {(r['doi'], r['plant']): r['label'] for r in rows}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('rates', 'draw', 'score'))
    parser.add_argument('--packs', type=Path, help='draw: new file, only in .tmp; score: that file')
    parser.add_argument('--answers', type=Path, help='score')
    parser.add_argument('--labels', type=Path, help='score')
    args = parser.parse_args(argv)
    if args.command == 'score':
        print(json.dumps(score(read_lines(args.packs), read_lines(args.answers), read_labels(args.labels))))
        return
    from vietherb_benchmark import evaluate as ev
    from vietherb_benchmark.text_pairs import _pool

    from .evidence import Evidence
    plan, facts, _ = gq.load(True)
    evidence, twins = Evidence(_pool(None)), ev.twin_groups(plan)
    trial, records = ev.load_trial_plants(twins), Records(facts, evidence)
    candidates = {t: gq.with_short_names(t, ps, facts) for t, ps in facts.candidates().items() if t in RATED}
    if args.command == 'rates':
        parts = {'trial': trial, 'pilot': ev.load_pilot(), 'test': facts.of_taxon.keys() - trial}
        print(json.dumps({name: rates(records, candidates, plants) for name, plants in parts.items()}, indent=2))
    else:
        drawn = draw(records, candidates, trial, lambda type_, p: ev.subject(type_, p, twins))
        packs = [pack(f'S-{i:03}', *question, facts, evidence) for i, question in enumerate(drawn, start=1)]
        write_lines(args.packs, packs)
        print(json.dumps({'packs': len(packs), 'types': collections.Counter(p['type'] for p in packs),
                          'records': sum(len(p['records']) for p in packs), 'texts': sum(len(p['texts']) for p in packs)}))


if __name__ == '__main__':
    main()
