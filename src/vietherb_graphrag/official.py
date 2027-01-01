"""The official run from replies.json to tables: every system, every model and every run.

    cited   the list questions with wrong citations (citations.py), against a finished sheet of labels:
            the counts, the three conditions of docs/METHOD_DESIGN.md section 12, and the same again
            without the items that are close to the trial (section 13)
    lists   the questions that need the graph (lists.py), with the plans and the queries carried out
    yes     does a text say that the plant has the compound (group V)? Against the finished sheet, with
            the three conditions of section 5, three rules that are code only, and again without the close
            items. A pair that the reader calls unclear is no question; it counts in `reader` alone

Written and tried on the replies of the trial before any official reply was opened. A run that lacks
replies is named in `incomplete` and not scored: a mean over the easy part of it would mislead.
"""
import argparse
import collections
import csv
import hashlib
import json
import re
from pathlib import Path

from vietherb_benchmark.metrics import holm
from vietherb_ontology.pipeline import IntegrityError

from . import cited, citations, lists
from .notebook import MODELS, read_replies
from .run import read_lines, step

ASKED = 'cited-plain', 'cited-joint', 'cited-read', 'cited-listed'
FREE = 'cited-all', 'cited-names'                       # no model
KEEPS_WRONG, GAIN, DROPS_RIGHT, P, ENOUGH = 0.20, 0.15, 0.10, 0.05, 3       # section 12, 2026-12-29
ANSWER = {'yes': 'có', 'other plants only': 'không', 'not said': 'không rõ'}
YES = 'closed', 'text', 'joint', 'proposed', 'proposed-listed'
FOOLED, MARGIN = 0.20, 0.08                             # section 5, 2026-12-28
READING = {'yes': 'có', 'no': 'không', 'unclear': 'không rõ'}
CUES = Path(__file__).resolve().parents[2] / 'tools/benchmark_checks_20261228/cue_words.py'     # the rule as it was fixed then


def load(paths):
    """{model: {number of the run: {key of a prompt: output}}}, in the order of notebook.MODELS"""
    found = collections.defaultdict(dict)
    for path in paths:
        for name, rows in read_replies(path).items():
            models, outputs = {r['model'] for r in rows}, {}
            if len(models) != 1:
                raise IntegrityError(f'{name}: one model for each file, found {sorted(models)}')
            for r in rows:
                if outputs.setdefault(r['key'], r['output']) != r['output']:
                    raise IntegrityError(f"{name}: two outputs for the prompt {r['key'][:12]}")
            model, n = models.pop(), int(re.search(r'-run(\d+)\.jsonl$', name)[1])
            if n in found[model]:
                raise IntegrityError(f'Run {n} of {model} is in two files')
            found[model][n] = outputs
    order = [*MODELS, *sorted(found.keys() - MODELS.keys())]
    return {m: dict(sorted(found[m].items())) for m in order if m in found}


def answers_of(systems, packs, runs, incomplete):
    """{system: {run: answers}} of one model"""
    out = {s: {} for s in systems}
    for system in systems:
        for n, outputs in runs.items():
            answers, missing = step(system, packs, outputs)
            if missing:
                incomplete.append({'system': system, 'run': n, 'promptsMissing': len(missing)})
            else:
                out[system][n] = answers
    return out


def read_sheet(path):
    with open(path, encoding='utf-8-sig', newline='') as fh:
        return list(csv.DictReader(fh))


def mean(values):
    values = list(values)
    return sum(values) / len(values) if values else None


def row(run):
    return {'wrongDropped': run['wrong'] - run['wrongKept'], 'wrong': run['wrong'], 'rightKept': run['rightKept'],
            'right': run['right'], 'points': round(mean(run['points'].values()), 3), 'unreadable': run['unreadable']}


def conditions(packs, scores):
    """scores: {model: {system: [runs as from citations.score]}}. Holm over all models of the plan: one
    that has not run yet counts with p = 1, which can only make the other p-values larger."""
    ready = [m for m, s in scores.items() if s['cited-joint'] and s['cited-listed']]
    against = {m: {s: citations.difference(packs, scores[m]['cited-listed'], scores[m][s])
                   for s in ('cited-joint', 'cited-read') if scores[m][s]} for m in ready}
    missing = max(0, len(MODELS) - len(ready))
    adjusted = dict(zip(ready, holm([against[m]['cited-joint']['p'] for m in ready] + [1.0] * missing)))
    out = {}
    for m in ready:
        keeps = mean(r['wrongKept'] / r['wrong'] for r in scores[m]['cited-joint'])
        drops = mean(1 - r['rightKept'] / r['right'] for r in scores[m]['cited-listed'])
        gain = against[m]['cited-joint']
        met = (keeps >= KEEPS_WRONG, gain['difference'] >= GAIN and adjusted[m] < P, drops <= DROPS_RIGHT)
        out[m] = {'jointKeepsWrong': keeps, 'listedMinusJoint': gain, 'pHolm': adjusted[m], 'listedDropsRight': drops,
                  'listedMinusRead': against[m].get('cited-read'), 'met': met, 'allMet': all(met)}
    return {'models': out, 'modelsMissing': missing, 'holds': sum(x['allMet'] for x in out.values()) >= ENOUGH}


def score_cited(packs, labels, answers):
    """answers: {model: {system: {run: answers}}}"""
    free = {s: citations.score(packs, step(s, packs, {})[0], labels) for s in FREE}
    scores = {m: {s: [citations.score(packs, a, labels) for a in runs.values()] for s, runs in systems.items()}
              for m, systems in answers.items()}
    return {'withoutModel': {s: {**row(r), 'unclear': r['unclear'], 'notRead': r['notRead']} for s, r in free.items()},
            'runs': {m: {s: [row(r) for r in runs] for s, runs in systems.items()} for m, systems in scores.items()},
            'conditions': conditions(packs, scores)}


def leave_out(labels, sheet, items):
    """The labels without these items of the sheet."""
    gone = {(r['doi'], r['plant']) for r in sheet if r['item'] in items}
    if len(gone) != len(items):
        raise IntegrityError('An item to leave out is not in the sheet')
    return {at: x for at, x in labels.items() if at not in gone}


def differ(sheet, answers, system='cited-listed', answer=ANSWER, at=('plant', 'doi')):
    """Rows of the sheet where most runs of a model give another label than the reader, most models first."""
    said = collections.defaultdict(lambda: collections.defaultdict(list))
    for model, systems in answers.items():
        for run in systems[system].values():
            labels = {tuple(pair): label for a in run for *pair, label in a.get('read', ())}
            for pair, label in labels.items():
                said[pair][model].append(answer.get(label, 'không đọc được'))
    out = []
    for r in sheet:
        models = {m: collections.Counter(x).most_common(1)[0][0] for m, x in said[tuple(r[k] for k in at)].items()}
        others = [m for m, x in models.items() if x != r['answer']]
        if r['answer'] and others:
            out.append({'item': r['item'], **{k: r[k] for k in ('compound', 'plant') if k in r}, 'link': f"https://doi.org/{r['doi']}", 'title': r['title'],
                        'reader': r['answer'], **{m: models.get(m, '') for m in answers}, 'modelsThatDiffer': len(others), 'why': ''})
    return sorted(out, key=lambda r: -r['modelsThatDiffer'])


def score_lists(questions, packs, runs, names, finish, free):
    """finish: {system: function that carries an answer out}; free: {name: answers without a model}"""
    from vietherb_benchmark import evaluate as ev
    asks = [i for i, q in enumerate(questions) if q['gold'] is not None]
    refuse = [i for i, q in enumerate(questions) if q['gold'] is None]

    def table(scores):
        by_type = {t: round(mean(ev.points(scores[i]) for i in asks if questions[i]['type'] == t), 3)
                   for t in dict.fromkeys(questions[i]['type'] for i in asks)}
        return {'f1': round(mean(ev.points(scores[i]) for i in asks), 3), 'byType': by_type, 'refused': sum(ev.points(scores[i]) for i in refuse),
                'toRefuse': len(refuse), 'unreadable': sum(s['unreadable'] for s in scores)}
    out, pairs = {'withoutModel': {n: table(ev.score_all(questions, a, names)) for n, a in free.items()}, 'runs': {}, 'incomplete': {}}, {}
    for model, by_run in runs.items():
        incomplete = []
        done = {s: [ev.score_all(questions, [finish.get(s, dict)(a) for a in answers], names) for answers in found.values()]
                for s, found in answers_of(lists.SYSTEMS, packs, by_run, incomplete).items()}
        out['runs'][model], out['incomplete'][model] = {s: [table(x) for x in found] for s, found in done.items()}, incomplete
        if done['list-graph'] and done['list-cypher']:
            first, second = ([ev.over_runs(done[s])[i] for i in asks] for s in ('list-graph', 'list-cypher'))
            pairs[model] = ev.compare_systems(first, second)
    adjusted = holm([d['p'] for d in pairs.values()] + [1.0] * max(0, len(MODELS) - len(pairs)))
    out['graphMinusCypher'] = {m: {**d, 'pHolm': p} for (m, d), p in zip(pairs.items(), adjusted)}
    return out


def label_questions(questions, sheet, key):
    """(the questions with the answers of the reader, {id: row of the sheet}). The questions were packed before the
    sheet was finished, with a gold that means nothing. Those without a label in the sheet stay as they are."""
    pair = {r['item']: (r['compound_key'], r['plant_id']) for r in key}
    rows = {pair[r['item']]: r for r in sheet}
    if len(rows) != len(sheet) or any(r['answer'] not in READING.values() for r in sheet):
        raise IntegrityError('One pair and one label for each item')
    out, read = [], {}
    for q in questions:
        r = rows.pop((q['parameters']['compound'], q['parameters']['taxon']), None)
        if r is None:
            if q['gold'] is not None:
                raise IntegrityError(f"{q['id']} is not in the sheet")
            out.append(q)
            continue
        if q['papers'] != {'yes': [r['doi']]}:
            raise IntegrityError(f"{q['id']} is about another paper")
        read[q['id']] = r
        if r['answer'] != 'không rõ':
            stated = r['answer'] == 'có'
            out.append({**q, 'gold': True if stated else None, 'papers': q['papers'] if stated else {}})
    if rows:
        raise IntegrityError(f'{len(rows)} items of the sheet are no question')
    return out, read


def code_only(packs, says):
    """{rule: answers} without a model. says(title, abstract, compound) is the rule of the cue words."""
    def answer(pack, cited):
        return {'id': pack['id'], 'answer': True, 'citations': {'yes': cited}} if cited else {'id': pack['id'], 'answer': None}
    both = {p['id']: [t for t in p['texts'] if t['namesCompound'] and t['namesPlant']] for p in packs}
    return {'record': [answer(p, [r['paper'] for r in p['records']]) for p in packs],
            'names': [answer(p, [t['doi'] for t in both[p['id']]]) for p in packs],
            'cue-words': [answer(p, [t['doi'] for t in both[p['id']] if says(t['title'], t['abstract'] or '', p['compound']) == 'có'])
                          for p in packs]}


def score_yes(questions, read, answers, free):
    """answers: {model: {system: {run: answers}}}, also to the pairs that are no question; free: {rule: answers}"""
    from vietherb_benchmark import evaluate as ev
    from vietherb_benchmark.metrics import cohen_kappa
    asked, names = {q['id'] for q in questions}, ev.Names({}, {}, {})
    cell = {q['id']: 'yes' if q['gold'] else {'V1': 'trap', 'V2': 'otherSpecies'}.get(q['type'], 'noRecord') for q in questions}
    first = [i for i, q in enumerate(questions) if q['type'] == 'V1']

    def scored(a):
        return ev.score_all(questions, [x for x in a if x['id'] in asked], names)

    def table(a):
        scores, out = scored(a), {}
        for c in ('yes', 'trap', 'otherSpecies', 'noRecord'):
            mine = [ev.points(s) for s in scores if cell[s['id']] == c]
            out[c] = [int(sum(mine)), len(mine)]
        # does the answer cite the paper that the reader has read? As in compare_labels.py
        pairs = [(read[x['id']]['answer'] == 'có', read[x['id']]['doi'] in x.get('citations', {}).get('yes', ()))
                 for x in a if x['id'] in read and x['id'] in asked and not x.get('unreadable')]
        cited = [s['citationRecall'] for s in scores if s['citationRecall'] is not None]
        return {**out, 'V1': round(mean(ev.points(scores[i]) for i in first), 3), 'unreadable': sum(s['unreadable'] for s in scores),
                'citesTheText': [int(sum(cited)), len(cited)], 'kappa': cohen_kappa(pairs)['kappa']}

    def labels_read(a):
        """{"label of the reader > label of the model": how many}, every pair, the unclear ones as well"""
        return dict(sorted(collections.Counter(
            f"{r['answer']} > {READING.get(x['read'][r['doi']], 'không đọc được') if r['doi'] in x['read'] else 'không đọc'}"
            for x in a if (r := read.get(x['id']))).items()))

    free_scores, models = {n: scored(a) for n, a in free.items()}, {}
    for model, systems in answers.items():
        if not all(systems[s] for s in ('joint', 'proposed')):
            continue
        joint, proposed = (ev.over_runs([scored(a) for a in systems[s].values()]) for s in ('joint', 'proposed'))
        on_first = lambda rows: [rows[i] for i in first]
        models[model] = {
            'jointWrongOnOtherSpecies': mean(1 - ev.points(s) for s in joint if cell[s['id']] == 'otherSpecies'),
            'proposedMinusJoint': ev.compare_systems(on_first(proposed), on_first(joint)),
            'proposedMinusCueWords': ev.compare_systems(on_first(proposed), on_first(free_scores['cue-words']))}
    missing = max(0, len(MODELS) - len(models))
    adjusted = holm([m['proposedMinusCueWords']['p'] for m in models.values()] + [1.0] * missing)
    for m, p in zip(models.values(), adjusted):
        cue = m['proposedMinusCueWords']
        m['pHolm'] = p
        m['met'] = (m['jointWrongOnOtherSpecies'] >= FOOLED, m['proposedMinusJoint']['ci95'][0] > -MARGIN, cue['difference'] > 0 and p < P)
        m['allMet'] = all(m['met'])
    return {'withoutModel': {n: table(a) for n, a in free.items()},
            'runs': {m: {s: [table(a) for a in runs.values()] for s, runs in systems.items()} for m, systems in answers.items()},
            'reader': {m: {s: [labels_read(a) for a in systems[s].values()] for s in ('proposed', 'proposed-listed')} for m, systems in answers.items()},
            'conditions': {'models': models, 'modelsMissing': missing, 'holds': sum(m['allMet'] for m in models.values()) >= ENOUGH}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('cited', 'lists', 'yes'))
    parser.add_argument('--replies', type=Path, nargs='+', required=True, help='replies.json of each session')
    parser.add_argument('--packs', type=Path, required=True)
    parser.add_argument('--labels', type=Path, help='cited, yes: the finished sheet')
    parser.add_argument('--labels-sha256', help='cited, yes: stop when the sheet has another hash')
    parser.add_argument('--without', type=int, nargs='*', default=[], help='cited, yes: score again without these items of the sheet')
    parser.add_argument('--differ', type=Path, help='cited, yes: new file with the items that models label otherwise')
    parser.add_argument('--questions', type=Path, help='lists, yes')
    parser.add_argument('--key', type=Path, help='yes: the pair of each item')
    parser.add_argument('--out', type=Path, required=True, help='new file')
    args = parser.parse_args(argv)
    for path in (args.out, args.differ):
        if path and path.exists():
            raise IntegrityError(f'{path.name} exists; choose another name')
    packs, runs = read_lines(args.packs), load(args.replies)
    result = {'packs': hashlib.sha256(args.packs.read_bytes()).hexdigest(),
              'replies': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in args.replies}}
    rows = []
    if args.command != 'lists':
        result['labels'] = hashlib.sha256(args.labels.read_bytes()).hexdigest()
        if args.labels_sha256 and not result['labels'].startswith(args.labels_sha256):
            raise IntegrityError('The labels are not the ones that were locked')
    if args.command == 'cited':
        labels, incomplete = citations.read_labels(args.labels), {m: [] for m in runs}
        answers = {m: answers_of(ASKED, packs, r, incomplete[m]) for m, r in runs.items()}
        result |= {'incomplete': incomplete, 'all': score_cited(packs, labels, answers)}
        if args.labels.suffix == '.csv':
            sheet = read_sheet(args.labels)
            if args.without:
                result['withoutItems'] = score_cited(packs, leave_out(labels, sheet, set(map(str, args.without))), answers)
                result['holdsInBoth'] = result['all']['conditions']['holds'] and result['withoutItems']['conditions']['holds']
            rows = differ(sheet, answers)
    elif args.command == 'yes':
        import runpy
        questions, read = label_questions(read_lines(args.questions), read_sheet(args.labels), read_sheet(args.key))
        incomplete, free = {m: [] for m in runs}, code_only(packs, runpy.run_path(str(CUES))['says'])
        answers = {m: answers_of(YES, packs, r, incomplete[m]) for m, r in runs.items()}
        result |= {'incomplete': incomplete, 'all': score_yes(questions, read, answers, free)}
        if args.without:
            kept = {i: r for i, r in read.items() if int(r['item']) not in args.without}
            if len(read) - len(kept) != len(set(args.without)):
                raise IntegrityError('An item to leave out is not in the sheet')
            result['withoutItems'] = score_yes([q for q in questions if q['id'] not in read or q['id'] in kept], kept, answers, free)
            result['holdsInBoth'] = result['all']['conditions']['holds'] and result['withoutItems']['conditions']['holds']
        by_id = {m: {'proposed-listed': {n: [{'read': [(x['id'], x['read'][read[x['id']]['doi']])]} for x in a
                                             if x['id'] in read and read[x['id']]['doi'] in x['read']]
                                         for n, a in s['proposed-listed'].items()}} for m, s in answers.items()}
        rows = differ([{**r, 'id': i} for i, r in read.items()], by_id, 'proposed-listed', READING, ('id',))
    else:
        import os

        from neo4j import READ_ACCESS, GraphDatabase
        from vietherb_benchmark import evaluate as ev
        from vietherb_benchmark import graph_questions as gq

        from . import cypher
        from .lookup import Lookup
        with GraphDatabase.driver('bolt://127.0.0.1:7687', auth=('kgv_reader', os.environ['KGV_NEO4J_READER_PASSWORD']), connection_timeout=5) as driver, \
                driver.session(database=cypher.DATABASE, default_access_mode=READ_ACCESS) as session:
            driver.verify_connectivity()        # before the slow part
            questions, (_, facts, _) = read_lines(args.questions), gq.load(True)
            others, names = ev.other_names(), ev.load_names(facts)
            if not cypher.same(session, cypher.flat(facts)):
                raise IntegrityError(f'{cypher.DATABASE} does not hold this graph')
            spell, run = cypher.Speller(facts, others), cypher.runner(session)
            result |= score_lists(questions, packs, runs, names,
                                  {'list-graph': Lookup(facts, others).finish, 'list-cypher': lambda a: cypher.finish(a, spell, run)},
                                  {'lookup': ev.answer_lookup(questions, facts, others), 'guess': ev.answer_guess(questions, facts)})
    if args.differ and rows:
        with open(args.differ, 'x', encoding='utf-8-sig', newline='') as fh:
            writer = csv.DictWriter(fh, rows[0])
            writer.writeheader()
            writer.writerows(rows)
    with open(args.out, 'x', encoding='utf-8', newline='\n') as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print(json.dumps({'models': list(runs), 'out': str(args.out)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
