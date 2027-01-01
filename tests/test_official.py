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
        self.assertEqual(found['withoutModel']['nothing'], {'f1': 0, 'refused': 1, 'toRefuse': 1, 'unreadable': 0})
        self.assertEqual(found['runs'][FIRST]['list-graph'], [{'f1': 1, 'refused': 1, 'toRefuse': 1, 'unreadable': 0}])
        self.assertEqual(found['runs'][FIRST]['list-cypher'], [{'f1': 0.667, 'refused': 0, 'toRefuse': 1, 'unreadable': 0}])
        self.assertEqual(found['runs'][FIRST]['list-text'], [])
        self.assertEqual({(x['system'], x['run']) for x in found['incomplete'][FIRST]},
                         {(s, n) for s in lists.SYSTEMS for n in (1, 2)} - {('list-graph', 1), ('list-cypher', 1)})
        # only the question that has an answer is compared; three models are missing
        self.assertEqual((found['graphMinusCypher'][FIRST]['questions'], found['graphMinusCypher'][FIRST]['pHolm']), (1, 1.0))


if __name__ == '__main__':
    unittest.main()
