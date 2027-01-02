import dataclasses
import json
import unittest
from types import SimpleNamespace
from unittest import mock

from test_graph_questions import Q1, RUTIN, ontology, small_plan
from vietherb_benchmark import evaluate as ev
from vietherb_benchmark import graph_questions as gq
from vietherb_benchmark.bm25 import Bm25
from vietherb_graphrag import cypher, lists, lookup

TEXTS = {'10.1016/a': ('Rutin', 'From Croton tiglium.'), '10.1016/b': ('Rutin and Croton', 'No plant.'),
         '10.1016/c': ('Croton tiglium', 'Seeds.')}


def plan_for(type_, p, label):
    """The plan that a perfect model would write for a question of this type."""
    name = {k: label(v) for k, v in p.items()}
    group = {'class': name.get('class') or name.get('vho')}
    steps = {'G1a': [{'find': 'compounds', 'plant': name.get('taxon'), 'paper': name.get('paper')}],
             'G2': [{'find': 'plants', 'compound': name.get('compound')}],
             'G3': [{'find': 'compounds', 'plant': name.get('first')},
                    {'find': 'compounds', 'plant': name.get('second'), 'compound': '#1'}],
             'G4': [{'find': 'plants', 'compound': name.get('compound'), 'family': name.get('vho')}],
             'G6': [{'find': 'papers', 'plant': name.get('taxon'), 'compound': name.get('compound')},
                    {'find': 'compounds', 'plant': name.get('taxon'), 'paper': '#1', 'without': name.get('compound')}],
             }.get(type_, [{'find': 'compounds', 'plant': name.get('taxon'), **group}])
    return {'steps': steps, 'answer': 'count' if type_ == 'G5' else 'list'}


class PlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facts = gq.Facts(small_plan(), gq.ancestors(ontology()))
        cls.facts.doi = {'wikidata:Q7': '10.1016/a'}
        cls.lookup = lookup.Lookup(cls.facts, {Q1: ['Tiglium officinale']})

    def finish(self, *steps, answer='list'):
        return self.lookup.finish({'answer': None, 'plan': {'steps': list(steps), 'answer': answer}})

    def test_the_right_plan_gives_the_answer_of_every_type(self):
        facts, small = self.facts, dataclasses.replace(gq.TEMPLATES['G5'], sizes=(2, 50))
        with mock.patch.dict(gq.TEMPLATES, G5=small), mock.patch.object(gq, 'MIN_FAMILY', 3):
            questions = [ev.as_question(f'{t}-{i}', t, p, p[gq.TEMPLATES[t].about], facts)
                         for t, ps in facts.candidates().items() for i, p in enumerate(ps)]
        self.assertEqual({q['type'] for q in questions}, set(gq.TEMPLATES))
        for q in questions:
            got = self.lookup.finish({'plan': plan_for(q['type'], q['parameters'], facts.label)})
            self.assertEqual(got['answer'], q['gold'], q['question'])
            if isinstance(q['gold'], list) and q['type'] != 'G3':
                self.assertEqual({gq.skeleton(x) if q['asksFor'] == 'compounds' else x: p
                                  for x, p in got['citations'].items()}, q['papers'], q['question'])

    def test_a_synonym_and_a_doi_as_a_link(self):
        got = self.finish({'find': 'compounds', 'plant': 'Tiglium officinale', 'paper': 'https://doi.org/10.1016/A'})
        self.assertIn(RUTIN, got['answer'])

    def test_a_name_that_the_kg_does_not_know_is_no_answer(self):
        got = self.finish({'find': 'compounds', 'plant': 'Rosa canina'})
        self.assertEqual((got['answer'], got['problem'], 'unreadable' in got), (None, 'plant: Rosa canina', False))

    def test_nothing_found_is_no_answer(self):
        self.assertIsNone(self.finish({'find': 'plants', 'compound': 'quercetin', 'plant': 'Ricinus communis', 'paper': '10.1016/a'},
                                      answer='count')['answer'])

    def test_a_plan_that_breaks_the_rules_is_unreadable(self):
        good = {'find': 'plants', 'compound': 'rutin'}
        for steps in ([], [{'find': 'plants'}], [{'find': 'genes', 'compound': 'rutin'}], ['rutin'],
                      [{**good, 'genus': 'Croton'}], [{**good, 'plant': ['Croton tiglium']}],
                      [good, {'find': 'compounds', 'plant': '#2'}], [good, {'find': 'compounds', 'plant': '#x'}],
                      [good, {'find': 'compounds', 'compound': '#1'}], [{**good, 'without': 3}]):
            self.assertTrue(self.finish(*steps).get('unreadable'), steps)
        self.assertTrue(self.finish(good, answer='yes').get('unreadable'))
        self.assertNotIn('unreadable', self.finish(good))

    def test_a_reply_without_a_plan_stays_unreadable(self):
        reply = {'answer': None, 'plan': None, 'unreadable': True}
        self.assertEqual(self.lookup.finish(reply), reply)


class ReplyTests(unittest.TestCase):
    def test_the_last_plan_of_a_reply(self):
        plan = {'steps': [{'find': 'plants', 'compound': 'rutin'}], 'answer': 'list'}
        for output, expected in ((json.dumps(plan), plan), (f'```json\n{json.dumps(plan)}\n```', plan),
                                 (f'{{"steps": []}} or {{better}}: {json.dumps(plan)} {{"a": 1}}', plan),
                                 ('{"steps": [', None), ('no plan', None), ('', None)):
            self.assertEqual(lists.last_plan(output), expected, output)

    def test_lists_numbers_and_what_cannot_be_read(self):
        texts = [{'doi': '10.1/x'}, {'doi': '10.1/y'}]
        for output, kind, expected in (
                ('{"answer": ["Rutin", " Rutin ", "Quercetin"], "texts": [2, 9]}', 'compounds',
                 {'answer': ['Rutin', 'Quercetin'], 'citations': {'Rutin': ['10.1/y'], 'Quercetin': ['10.1/y']}}),
                ('{"answer": "not found"}', 'compounds', {'answer': None}),
                ('{"answer": []}', 'taxa', {'answer': None, 'citations': {}}),
                ('{"answer": 7}', 'number', {'answer': 7}), ('{"answer": "Not found"}', 'number', {'answer': None}),
                ('{"answer": true}', 'number', {'answer': None, 'unreadable': True}),
                ('{"answer": "7"}', 'number', {'answer': None, 'unreadable': True}),
                ('{"answer": "rutin"}', 'compounds', {'answer': None, 'unreadable': True}),
                ('{"answer": [1]}', 'compounds', {'answer': None, 'unreadable': True}),
                ('{"answer": " Two grams. "}', 'text', {'answer': 'Two grams.'}), ('{"answer": "not found"}', 'text', {'answer': None}),
                ('{"answer": " "}', 'text', {'answer': None, 'unreadable': True}),
                ('rutin', 'compounds', {'answer': None, 'unreadable': True})):
            self.assertEqual(lists.conclude(output, kind, texts), expected, output)

    def test_what_each_system_shows_the_model(self):
        pack = {'question': 'Chất rutin có ở những cây nào?', 'asksFor': 'taxa',
                'texts': [{'doi': '10.1/x', 'title': 'Rutin', 'abstract': 'From Croton.'}]}
        shown = {name: next(system(pack))[0] for name, system in lists.SYSTEMS.items()}
        self.assertTrue(all(pack['question'] in prompt for prompt in shown.values()))
        self.assertEqual([name for name, prompt in shown.items() if 'From Croton.' in prompt], ['list-text'])
        self.assertIn('"texts": [numbers', shown['list-text'])
        self.assertNotIn('"texts"', shown['list-closed'])

    def test_a_question_that_the_graph_cannot_answer(self):
        def said(system, output):
            run = lists.SYSTEMS[system]({'question': 'Uống bao nhiêu gam?', 'asksFor': 'text', 'texts': []})
            next(run)
            with self.assertRaises(StopIteration) as stop:
                run.send([output])
            return stop.exception.value
        silent = {'answer': None}
        for output in ('{"steps": [], "answer": "not found"}', 'No plan fits.\n```json\n{"steps": [], "answer": "not found"}\n```',
                       '{"steps": [{"find": "plants", "plant": "Zea mays"}], "answer": "not found"}'):
            self.assertEqual(said('list-graph', output), silent, output)
        self.assertTrue(said('list-graph', 'not found')['unreadable'])
        for output in ('not found', '```\nnot found\n```', 'The graph holds no doses: Not found.'):
            self.assertEqual(said('list-cypher', output), silent, output)
        query = 'MATCH (p:Plant) RETURN p.name'
        self.assertEqual(said('list-cypher', f'```cypher\n{query}\n```\nIf empty: not found'), {'answer': None, 'query': query})
        # nothing is left to carry out
        self.assertEqual(lookup.Lookup.finish(None, silent), silent)
        self.assertEqual(cypher.finish(silent, None, None), silent)


class PackTests(unittest.TestCase):
    def test_the_paper_asked_about_first_then_texts_with_the_names(self):
        facts = SimpleNamespace(doi={'wikidata:Q7': '10.1016/C'}, label=lambda x: {Q1: 'Croton tiglium', RUTIN: 'Rutin'}[x])
        has = {doi: ' '.join(t) for doi, t in TEXTS.items()}
        pool = SimpleNamespace(texts=TEXTS, asked=lambda t: {RUTIN[:14]} if 'Rutin' in t else {},
                               plants=lambda t: {Q1} if 'Croton tiglium' in t else set())
        evidence = SimpleNamespace(pool=pool, text=has, bm25=Bm25(has))
        q = {'id': 'x', 'question': '?', 'asksFor': 'compounds', 'parameters': {'compound': RUTIN, 'taxon': Q1}}
        self.assertEqual([t['doi'] for t in lookup.pack(q, evidence, facts)['texts']][0], '10.1016/a')
        q['parameters'] = {'paper': 'wikidata:Q7', 'taxon': Q1}
        got = lookup.pack(q, evidence, facts, searched=2)
        self.assertEqual([t['doi'] for t in got['texts']], ['10.1016/c', '10.1016/a'])
        self.assertEqual(set(got), {'id', 'question', 'asksFor', 'texts'})      # no answer, no records


if __name__ == '__main__':
    unittest.main()
