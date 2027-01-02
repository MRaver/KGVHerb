import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from test_citations import PACK
from test_evaluate import names, question
from vietherb_graphrag import citations, cited, official
from vietherb_graphrag.notebook import MODELS
from vietherb_graphrag.run import step
from vietherb_ontology.pipeline import IntegrityError

FIRST, *OTHERS = MODELS
LABELS = {('10.1/a', 'Croton tiglium'): 'studied', ('10.1/b', 'Croton tiglium'): 'other', ('10.1/b', 'Croton argyratus'): 'other'}
SHEET = [{'item': '1', 'plant': 'Croton tiglium', 'doi': '10.1/a', 'title': 'A', 'answer': 'có'},
         {'item': '2', 'plant': 'Croton argyratus', 'doi': '10.1/b', 'title': 'B', 'answer': 'không'},
         {'item': '3', 'plant': 'Croton tiglium', 'doi': '10.1/b', 'title': 'B', 'answer': ''}]


def replies(system, outputs):
    """{key: output}: the same outputs for the prompts of a system, in their order"""
    return dict(zip(step(system, [PACK], {})[1], outputs, strict=True))


def labels_of(*labels):
    return ['\n'.join(json.dumps({'pair': i, 'studied': 'x', 'label': x}) for i, x in enumerate(labels, start=1))]


GOOD = replies('cited-listed', labels_of('yes', 'other plants only', 'other plants only'))
KEEPS = replies('cited-joint', ['{"answer": ["Croton tiglium", "Croton argyratus"]}'])


def many(n):
    """The pack n times, each about plants of its own: {model: answers}, packs and labels"""
    packs = [{**PACK, 'id': f'S-{i}', 'records': [{**r, 'plant': f"{r['plant']} {i}"} for r in PACK['records']]} for i in range(n)]
    return packs, {(d, f'{p} {i}'): x for (d, p), x in LABELS.items() for i in range(n)}


def run_of(packs, wrong, right):
    """Answers that keep the wrong item and the right item of every question, or not"""
    keep = [right, wrong, True]
    return [{'id': p['id'], 'answer': [r['plant'] for r, k in zip(p['records'], keep) if k]} for p in packs]


class LoadTests(unittest.TestCase):
    def files(self, *contents):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        paths = [Path(folder.name) / f'{i}.json' for i in range(len(contents))]
        for path, content in zip(paths, contents):
            path.write_text(json.dumps(content), encoding='utf-8')
        return paths

    def test_sessions_are_joined_in_the_order_of_the_plan(self):
        row = lambda model, output='o': {'model': model, 'key': 'k', 'output': output}
        paths = self.files({'b-run2.jsonl': [row(OTHERS[0])], 'b-run1.jsonl': [row(OTHERS[0], 'p')]}, {'a-run1.jsonl': [row(FIRST)]})
        self.assertEqual(list(official.load(paths).items()), [(FIRST, {1: {'k': 'o'}}), (OTHERS[0], {1: {'k': 'p'}, 2: {'k': 'o'}})])

    def test_mixed_files_are_refused(self):
        row = {'model': FIRST, 'key': 'k', 'output': 'o'}
        for contents in ([{'a-run1.jsonl': [row]}, {'a-run1.jsonl': [row]}], [{'a-run1.jsonl': [row, {**row, 'output': 'p'}]}],
                         [{'a-run1.jsonl': [row, {**row, 'model': 'other', 'key': 'l'}]}]):
            with self.assertRaises(IntegrityError):
                official.load(self.files(*contents))


class CitedTests(unittest.TestCase):
    def test_a_run_that_lacks_replies_is_named_and_not_scored(self):
        incomplete = []
        found = official.answers_of(('cited-listed', 'cited-joint'), [PACK], {1: GOOD | KEEPS, 2: KEEPS}, incomplete)
        self.assertEqual({s: list(runs) for s, runs in found.items()}, {'cited-listed': [1], 'cited-joint': [1, 2]})
        self.assertEqual(incomplete, [{'system': 'cited-listed', 'run': 2, 'promptsMissing': 1}])

    def test_counts(self):
        answers = {FIRST: official.answers_of(('cited-joint', 'cited-listed'), [PACK], {1: GOOD | KEEPS}, [])}
        found = official.score_cited([PACK], LABELS, {FIRST: {'cited-read': {}, **answers[FIRST]}})
        pick = lambda r: (r['wrongDropped'], r['wrong'], r['rightKept'], r['right'], r['points'])
        self.assertEqual({s: [pick(r) for r in runs] for s, runs in found['runs'][FIRST].items()},
                         {'cited-read': [], 'cited-joint': [(0, 1, 1, 1, 0.5)], 'cited-listed': [(1, 1, 1, 1, 1.0)]})
        self.assertEqual({s: pick(r) for s, r in found['withoutModel'].items()},
                         {'cited-all': (0, 1, 1, 1, 0.5), 'cited-names': (1, 1, 1, 1, 1.0)})

    def check(self, models, joint=(True, True), listed=(False, True), n=12):
        packs, labels = many(n)
        scores = {m: {'cited-joint': [citations.score(packs, run_of(packs, *joint), labels)], 'cited-read': [],
                      'cited-listed': [citations.score(packs, run_of(packs, *listed), labels)]} for m in models}
        return official.conditions(packs, scores)

    def test_conditions(self):
        found = self.check(MODELS)
        self.assertTrue(found['holds'])
        self.assertEqual(found['models'][FIRST]['met'], (True, True, True))
        self.assertAlmostEqual(found['models'][FIRST]['listedMinusJoint']['difference'], 0.5)
        # the prompt with the papers drops everything wrong: no need for labels
        self.assertEqual(self.check(MODELS, joint=(False, True))['models'][FIRST]['met'], (False, False, True))
        # labels that also drop the right items
        self.assertEqual(self.check(MODELS, listed=(False, False))['models'][FIRST]['met'], (True, False, False))

    def test_a_missing_model_makes_it_harder(self):
        two, three = self.check(list(MODELS)[:2]), self.check(list(MODELS)[:3])
        self.assertEqual((two['modelsMissing'], two['holds'], three['holds']), (2, False, True))
        p = three['models'][FIRST]['listedMinusJoint']['p']
        self.assertAlmostEqual(three['models'][FIRST]['pHolm'], 4 * p)
        self.assertEqual(self.check(list(MODELS)[:3], n=3)['models'][FIRST]['met'], (True, False, True))      # too few questions

    def test_leave_out(self):
        self.assertEqual(official.leave_out(LABELS, SHEET, {'2'}), {k: v for k, v in LABELS.items() if k[1] != 'Croton argyratus'})
        with self.assertRaises(IntegrityError):
            official.leave_out(LABELS, SHEET, {'9'})

    def test_differ(self):
        said = replies('cited-listed', labels_of('not said', 'yes', 'other plants only'))
        runs = official.answers_of(('cited-listed',), [PACK], {1: GOOD, 2: said, 3: said}, [])
        rows = official.differ(SHEET, {FIRST: runs, OTHERS[0]: official.answers_of(('cited-listed',), [PACK], {1: GOOD}, [])})
        self.assertEqual([(r['item'], r['reader'], r[FIRST], r[OTHERS[0]], r['modelsThatDiffer']) for r in rows], [('1', 'có', 'không rõ', 'có', 1)])

    def test_systems_and_labels_exist(self):
        self.assertLessEqual({*official.ASKED, *official.FREE}, cited.SYSTEMS.keys())
        self.assertEqual(tuple(official.ANSWER), cited.LABELS)


def pairs(n):
    """n questions of each kind, each about a plant of its own, with a made-up gold as in the packs: questions, sheet, key"""
    questions, sheet, key = [], [], []
    for i, (type_, answer) in enumerate([('V1', 'có'), ('V1', 'không'), ('V2', 'không'), ('V1', 'không rõ')] * n, start=1):
        questions.append({**question(True, 'yes', {'yes': [f'10.1/{i}']}, f'{type_}-{i}', f'Q{i}', type_),
                          'parameters': {'compound': 'C', 'taxon': f'Q{i}'}})
        sheet.append({'item': str(i), 'compound': 'Rutin', 'plant': f'Plant {i}', 'doi': f'10.1/{i}', 'title': 'T', 'answer': answer})
        key.append({'item': str(i), 'compound_key': 'C', 'plant_id': f'Q{i}'})
    return questions, sheet, key


def says(questions, yes):
    """Answers that say yes to these questions; every paper is read"""
    return [{'id': q['id'], 'read': {q['papers']['yes'][0]: 'yes' if yes(q) else 'no'},
             **({'answer': True, 'citations': q['papers']} if yes(q) else {'answer': None})} for q in questions]


class YesTests(unittest.TestCase):
    def test_the_labels_replace_the_gold_of_the_packs(self):
        questions, sheet, key = pairs(1)
        refuse = {**question(None, 'yes', id_='K1-1', type_='K1'), 'parameters': {'compound': 'C', 'taxon': 'Q99'}}
        found, read = official.label_questions([*questions, refuse], sheet, key)
        self.assertEqual([(q['id'], q['gold'], q['papers']) for q in found],
                         [('V1-1', True, {'yes': ['10.1/1']}), ('V1-2', None, {}), ('V2-3', None, {}), ('K1-1', None, {})])
        self.assertEqual({i: r['item'] for i, r in read.items()}, {'V1-1': '1', 'V1-2': '2', 'V2-3': '3', 'V1-4': '4'})

    def test_a_sheet_that_does_not_fit_is_refused(self):
        questions, sheet, key = pairs(1)
        for q, s in ((questions, sheet[1:]), (questions[1:], sheet), (questions, [{**sheet[0], 'answer': ''}, *sheet[1:]]),
                     (questions, [{**sheet[0], 'doi': '10.1/other'}, *sheet[1:]])):
            with self.assertRaises(IntegrityError):
                official.label_questions(q, s, key)

    def test_code_only(self):
        text = lambda doi, **names: {'doi': doi, 'title': doi, 'abstract': None, 'namesCompound': True, 'namesPlant': True, **names}
        packs = [{'id': 'a', 'compound': 'Rutin', 'records': [{'paper': '10.1/r'}], 'texts': [text('good'), text('other', namesPlant=False)]},
                 {'id': 'b', 'compound': 'Rutin', 'records': [], 'texts': [text('bad')]}]
        found = official.code_only(packs, lambda title, abstract, compound: 'có' if title != 'bad' else 'không')
        yes = lambda *dois: {'answer': True, 'citations': {'yes': list(dois)}}
        self.assertEqual(found, {'record': [{'id': 'a', **yes('10.1/r')}, {'id': 'b', 'answer': None}],
                                 'names': [{'id': 'a', **yes('good')}, {'id': 'b', **yes('bad')}],
                                 'cue-words': [{'id': 'a', **yes('good')}, {'id': 'b', 'answer': None}]})

    def test_the_cue_words_are_the_rule_of_the_design(self):
        import runpy
        rule = runpy.run_path(str(official.CUES))['says']
        self.assertEqual([rule(t, '', 'Rutin') for t in ('Rutin isolated from the leaves', 'Cells treated with rutin')], ['có', 'không'])

    def check(self, joint, proposed, cue, models=MODELS, n=12):
        questions, sheet, key = pairs(n)
        labelled, read = official.label_questions(questions, sheet, key)
        answers = {m: {'closed': {}, 'text': {}, 'proposed-listed': {}, 'joint': {1: says(questions, joint)},
                       'proposed': {1: says(questions, proposed)}} for m in models}
        return official.score_yes(labelled, read, answers, {'cue-words': says(questions, cue)})

    def test_counts_and_conditions(self):
        right = lambda q: int(q['id'][3:]) % 4 == 1          # the first of every four is the yes question
        always, never = (lambda q: True), (lambda q: False)
        found = self.check(always, right, never)
        row, = found['runs'][FIRST]['joint']
        self.assertEqual((row['yes'], row['trap'], row['otherSpecies'], row['V1'], row['kappa']), ([12, 12], [0, 12], [0, 12], 0.5, 0))
        self.assertEqual(found['runs'][FIRST]['proposed'][0]['kappa'], 1)
        # the pairs that the reader calls unclear are in this table only
        self.assertEqual(found['reader'][FIRST]['proposed'], [{'có > có': 12, 'không > không': 24, 'không rõ > không': 12}])
        self.assertTrue(found['conditions']['holds'])
        self.assertEqual(found['conditions']['models'][FIRST]['jointWrongOnOtherSpecies'], 1)
        met = lambda *systems, **more: self.check(*systems, **more)['conditions']['models'][FIRST]['met']
        self.assertEqual(met(right, right, never), (False, True, True))     # nothing to repair
        self.assertEqual(met(right, never, never), (False, False, False))   # worse than without the check
        self.assertEqual(met(always, right, right), (True, True, False))    # code does it as well
        two = self.check(always, right, never, models=list(MODELS)[:2])['conditions']
        self.assertEqual((two['modelsMissing'], two['holds']), (2, False))

    def test_differ_by_question(self):
        questions, sheet, key = pairs(1)
        _, read = official.label_questions(questions, sheet, key)
        rows = [{**r, 'id': i} for i, r in read.items()]
        answers = {FIRST: {'proposed-listed': {1: [{'read': [('V1-1', 'no'), ('V1-2', 'no')]}]}}}
        found = official.differ(rows, answers, 'proposed-listed', official.READING, ('id',))
        self.assertEqual([(r['item'], r['compound'], r['reader'], r[FIRST]) for r in found], [('1', 'Rutin', 'có', 'không')])


class ListTests(unittest.TestCase):
    def test_counts_for_questions_with_and_without_an_answer(self):
        from test_graph_questions import QUERCETIN, RUTIN
        from vietherb_graphrag import lists
        questions = [question([RUTIN[:14], QUERCETIN[:14]], id_='q1'), question(None, id_='q2', type_='K3')]
        packs = [{'id': q['id'], 'question': q['id'], 'asksFor': 'compounds', 'texts': []} for q in questions]
        plan, query = '{"steps": [], "answer": "compound"}', '{"query": "MATCH (n) RETURN n"}'
        outputs = {k: query if 'Cypher' in p else plan for s in ('list-graph', 'list-cypher') for k, p in step(s, packs, {})[1].items()}
        finish = {'list-graph': lambda a: {'id': a['id'], 'answer': ['Rutin', 'Quercetin'] if a['id'] == 'q1' else None},
                  'list-cypher': lambda a: {'id': a['id'], 'answer': ['Rutin']}}
        found = official.score_lists(questions, packs, {FIRST: {1: outputs, 2: {}}}, names(), finish,
                                     {'nothing': [{'id': q['id'], 'answer': None} for q in questions]})
        self.assertEqual(found['withoutModel']['nothing'], {'f1': 0, 'byType': {'G1a': 0}, 'refused': 1, 'toRefuse': 1, 'unreadable': 0})
        self.assertEqual(found['runs'][FIRST]['list-graph'], [{'f1': 1, 'byType': {'G1a': 1}, 'refused': 1, 'toRefuse': 1, 'unreadable': 0}])
        self.assertEqual(found['runs'][FIRST]['list-cypher'], [{'f1': 0.667, 'byType': {'G1a': 0.667}, 'refused': 0, 'toRefuse': 1, 'unreadable': 0}])
        self.assertEqual(found['runs'][FIRST]['list-text'], [])
        self.assertEqual({(x['system'], x['run']) for x in found['incomplete'][FIRST]},
                         {(s, n) for s in lists.SYSTEMS for n in (1, 2)} - {('list-graph', 1), ('list-cypher', 1)})
        # only the question that has an answer is compared; three models are missing
        self.assertEqual((found['graphMinusCypher'][FIRST]['questions'], found['graphMinusCypher'][FIRST]['pHolm']), (1, 1.0))


if __name__ == '__main__':
    unittest.main()
