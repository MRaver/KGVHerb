"""List questions whose answer in the KG holds an item that is backed only by papers on other plants.

At 5 to 6% of the records of LOTUS the title and abstract of the cited paper name only another
species of the genus (docs/PAPER_SPECIES_CHECK.md). A list or a count that is read off the KG takes
such records in, and no model sees them. This module measures how often, and makes a small set of
questions to try the systems of cited.py on.

    rates    offline: for every question type, how many answers hold such an item
    draw     offline: such questions with their records and the texts of the cited papers, one for
             each subject and type. With --size, questions about the plants of the test, few for each
             plant and paper (LIMITS). The file holds abstracts: keep it in .tmp
    sheet    what a person reads for a file of questions: every paper behind a wrong item and behind one
             other item of each question, with the plant. The page is vietherb_benchmark.label_page,
             the question whether the paper studied the plant. The sheet does not say which are wrong
    score    answers of cited.py against labels of papers: a finished sheet, or a TSV with doi, plant and
             label "other", "studied" or "unclear". Only items whose papers have a label count, and none
             with one that is "unclear". Several files of answers are several runs of the system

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
from vietherb_benchmark.metrics import compare
from vietherb_ontology.pipeline import IntegrityError

from .run import read_lines, write_lines

SEED = 20261229
QUESTIONS = {
    'G1b': 'Theo các bài báo mà KGVHerb dẫn, những chất nào thuộc nhóm {class} (phân loại NPClassifier) '
           'được tìm thấy trong cây {taxon}?',
    'G2': 'Theo các bài báo mà KGVHerb dẫn, chất {compound} được tìm thấy ở những cây nào?',
    'G4': 'Theo các bài báo mà KGVHerb dẫn, những cây nào thuộc họ {vho} (phân loại VHO) có chất {compound}?'}
RATED = 'G1a', 'G1b', 'G2', 'G4', 'G5', 'G6'
LIMITS = {'plant': 3, 'paper': 2}       # questions of a test whose wrong items share one of these
LABELS = {'có': 'studied', 'không': 'other', 'không rõ': 'unclear'}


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


def few_of_each(drawn, size, limits=LIMITS, seed=SEED):
    """`size` of the questions, in random order, so that no plant or paper makes up much of the wrong items."""
    used, out = collections.Counter(), []
    for one in random.Random(seed).sample(drawn, len(drawn)):
        wrong = [r for r in one[2] if is_wrong(r)]
        holds = {('plant', r['plant']) for r in wrong} | {('paper', p) for r in wrong for p in r['papers']}
        if len(out) < size and all(used[h] < limits[h[0]] for h in holds):
            used.update(holds)
            out.append(one)
    if len(out) < size:
        raise IntegrityError(f'Only {len(out)} of {size} questions')
    return sorted(out, key=drawn.index)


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


def to_read(packs, seed=SEED):
    """Rows of a sheet for label_page, in random order: the papers behind every wrong item and behind the
    other item of each question that has the fewest papers."""
    rows = {}
    for one in packs:
        texts = {t['doi']: t for t in one['texts']}
        right = sorted(filter(is_right, one['records']), key=lambda r: len(r['papers']))
        for record in [*filter(is_wrong, one['records']), *right[:1]]:
            for doi in record['papers'].keys() & texts.keys():
                text = f"{texts[doi]['title']} {texts[doi]['abstract'] or ''}".casefold()
                also = [n for n in one['plantsAlsoCalled'].get(record['plant'], ()) if n.casefold() in text]
                rows[doi, record['plant']] = {
                    'compound': '', 'plant': record['plant'], 'plant_in_text': '; '.join(also), 'doi': doi,
                    'title': texts[doi]['title'], 'abstract': texts[doi]['abstract'] or '', 'answer': '', 'note': ''}
    order = random.Random(seed).sample(sorted(rows), len(rows))
    return [{'item': str(i), **rows[at]} for i, at in enumerate(order, start=1)]


def kind(record, shown, labels):
    """What the labels {(doi, plant): label} make of an item: "wrong", "right", "unclear", or None when one of
    its papers was not read. A paper without a text leaves an item open that no other paper supports."""
    found = {labels.get((doi, record['plant'])) if doi in shown else 'unclear' for doi in record['papers']}
    return None if None in found else 'right' if 'studied' in found else 'unclear' if 'unclear' in found else 'wrong'


def by_level(packs):
    """Labels from the matching of names, for papers that nobody read."""
    return {(doi, r['plant']): 'other' if level == 'otherSpecies' else 'studied'
            for one in packs for r in one['records'] for doi, level in r['papers'].items()}


def score(packs, answers, labels):
    """Of the items whose papers studied other plants only: how many are in the answer. Of the other
    items: how many are left. `points`: {question: share of its items that were treated right}"""
    from .cited import item
    by_id, points = {a['id']: a for a in answers}, {}
    out = dict.fromkeys(('wrong', 'wrongKept', 'right', 'rightKept', 'unclear', 'notRead', 'unreadable'), 0)
    if set(by_id) != {p['id'] for p in packs}:
        raise IntegrityError('The answer file must hold every question exactly once')
    for one in packs:
        reply, shown, good = by_id[one['id']], {t['doi'] for t in one['texts']}, []
        out['unreadable'] += bool(reply.get('unreadable'))
        for record in one['records']:
            is_ = kind(record, shown, labels)
            out[is_ or 'notRead'] += 1
            if is_ in ('wrong', 'right'):
                kept = item(one, record) in (reply.get('answer') or ())
                out[f'{is_}Kept'] += kept
                good.append(kept == (is_ == 'right') and not reply.get('unreadable'))
        if good:
            points[one['id']] = sum(good) / len(good)
    return {**out, 'points': points}


def groups(packs):
    """{question: a number for all questions whose wrong items share a plant}: these are not independent."""
    plants = {one['id']: {r['plant'] for r in one['records'] if is_wrong(r)} for one in packs}
    number = {id_: i for i, id_ in enumerate(plants)}
    for _ in plants:
        for a in plants:
            for b in plants:
                if plants[a] & plants[b]:
                    number[a] = number[b] = min(number[a], number[b])
    return number


def difference(packs, first, second):
    """first, second: runs of two systems, as from score(). The mean of the runs counts for each question."""
    def mean(runs):
        return {i: sum(r['points'][i] for r in runs) / len(runs) for i in runs[0]['points']}
    a, b, group = mean(first), mean(second), groups(packs)
    return compare(list(a.values()), [b[i] for i in a], [group[i] for i in a])


def read_labels(path):
    """A sheet (.csv), as far as it is done, or a TSV."""
    if path.suffix == '.csv':
        with open(path, encoding='utf-8-sig', newline='') as fh:
            return {(r['doi'], r['plant']): LABELS[r['answer']] for r in csv.DictReader(fh) if r['answer']}
    with open(path, encoding='utf-8', newline='') as fh:
        rows = list(csv.DictReader(fh, delimiter='\t'))
    if not all(r['label'] in LABELS.values() for r in rows):
        raise IntegrityError('A label is other, studied or unclear')
    return {(r['doi'], r['plant']): r['label'] for r in rows}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('rates', 'draw', 'sheet', 'score'))
    parser.add_argument('--packs', type=Path, help='draw: new file, only in .tmp; sheet and score: that file')
    parser.add_argument('--size', type=int, help='draw: so many questions about the plants of the test')
    parser.add_argument('--sheet', type=Path, help='sheet: new file')
    parser.add_argument('--answers', type=Path, nargs='+', help='score')
    parser.add_argument('--against', type=Path, nargs='+', help='score: the runs of a second system')
    parser.add_argument('--labels', type=Path, help='score')
    parser.add_argument('--by-names', action='store_true', help='score: a paper without a label is taken by the names in its text')
    args = parser.parse_args(argv)
    if args.command == 'score':
        packs = read_lines(args.packs)
        labels = (by_level(packs) if args.by_names else {}) | read_labels(args.labels)
        first, second = ([score(packs, read_lines(p), labels) for p in paths or ()] for paths in (args.answers, args.against))
        result = {name: [{'file': p.name, **{k: v for k, v in run.items() if k != 'points'},
                          'points': round(sum(run['points'].values()) / len(run['points']), 3)} for p, run in zip(paths, runs)]
                  for name, paths, runs in (('runs', args.answers, first), ('against', args.against, second)) if runs}
        if second:
            result['difference'] = difference(packs, first, second)
        print(json.dumps(result, indent=2))
        return
    if args.command == 'sheet':
        from vietherb_benchmark.label_page import write
        from vietherb_benchmark.text_pairs import SHEET
        if args.sheet.exists():
            raise IntegrityError(f'{args.sheet.name} exists; choose another name')
        rows = to_read(read_lines(args.packs))
        write(args.sheet, rows, SHEET)
        print(json.dumps({'items': len(rows), 'papers': len({r['doi'] for r in rows}), 'plants': len({r['plant'] for r in rows}),
                          'titleOnly': sum(not r['abstract'] for r in rows)}))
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
        plants = facts.of_taxon.keys() - trial if args.size else trial
        drawn = draw(records, candidates, plants, lambda type_, p: ev.subject(type_, p, twins))
        drawn = few_of_each(drawn, args.size) if args.size else drawn
        packs = [pack(f'S-{i:03}', *question, facts, evidence) for i, question in enumerate(drawn, start=1)]
        write_lines(args.packs, packs)
        print(json.dumps({'packs': len(packs), 'types': collections.Counter(p['type'] for p in packs),
                          'records': sum(len(p['records']) for p in packs), 'texts': sum(len(p['texts']) for p in packs)}))


if __name__ == '__main__':
    main()
