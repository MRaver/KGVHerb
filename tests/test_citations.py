import json
import unittest
from types import SimpleNamespace

from test_graph_questions import CROTIN, Q1, Q2, Q3, QUERCETIN, RUTIN, RUTIN_FLAT, ontology, small_plan
from vietherb_benchmark import graph_questions as gq
from vietherb_graphrag import citations, cited
from vietherb_ontology.pipeline import IntegrityError

LEVELS = {(QUERCETIN[:14], Q3, 'q8'): 'otherSpecies', (QUERCETIN[:14], Q1, '10.1/a'): 'rightPlant',
          (RUTIN[:14], Q1, 'q8'): 'otherSpecies', (RUTIN[:14], Q1, '10.1/a'): 'toRead'}
PACK = {'id': 'S-001', 'type': 'G2', 'asksFor': 'taxa', 'question': 'Chất rutin có ở những cây nào?',
        'plantsAlsoCalled': {'Croton tiglium': ['Tiglium officinale']},
        'records': [{'compound': 'Rutin', 'plant': 'Croton tiglium', 'papers': {'10.1/a': 'rightPlant', '10.1/b': 'otherSpecies'}},
                    {'compound': 'Rutin', 'plant': 'Croton argyratus', 'papers': {'10.1/b': 'otherSpecies'}},
                    {'compound': 'Rutin', 'plant': 'Ricinus communis', 'papers': {'10.1/c': 'open'}}],
        'texts': [{'doi': '10.1/a', 'title': 'Croton tiglium', 'abstract': 'Seeds.'},
                  {'doi': '10.1/b', 'title': 'Croton lobatus', 'abstract': None}]}


def answer(system, *replies):
    """(the answer of a system, the prompts it asked)"""
    run, asked, sent = cited.SYSTEMS[system](PACK), [], None
    replies = iter(replies)
    try:
        while True:
            prompts = run.send(sent)
            asked += prompts
            sent = [next(replies) for _ in prompts]
    except StopIteration as done:
        return done.value, asked


class SystemTests(unittest.TestCase):
    def test_without_a_model(self):
        self.assertEqual(answer('cited-all'), ({'answer': ['Croton tiglium', 'Croton argyratus', 'Ricinus communis']}, []))
        self.assertEqual(answer('cited-names'), ({'answer': ['Croton tiglium', 'Ricinus communis']}, []))

    def test_one_prompt_for_everything(self):
        got, (prompt,) = answer('cited-joint', '{"answer": ["croton tiglium", "Ricinus communis", "Croton lobatus"]}')
        self.assertEqual(got, {'answer': ['Croton tiglium', 'Ricinus communis'], 'notInRecords': 1})
        self.assertIn('- Rutin was found in Croton tiglium (some texts call it Tiglium officinale). Source: text [1], text [2]\n', prompt)
        self.assertIn('- Rutin was found in Ricinus communis. Source: paper 10.1/c, text not shown\n', prompt)
        self.assertIn('[2] Title: Croton lobatus\nAbstract: not available', prompt)
        self.assertIn('names of the plants, as the records write them', prompt)
        _, (plain,) = answer('cited-plain', '{"answer": "not found"}')
        self.assertIn(cited.STUDIED, prompt)
        self.assertEqual(plain, prompt.replace(cited.STUDIED, ''))

    def test_replies_without_a_list(self):
        self.assertEqual(answer('cited-joint', '{"answer": "Not found"}')[0], {'answer': None})
        for reply in ('', 'Croton tiglium', '{"answer": "Croton tiglium"}', '{"answer": [1]}'):
            self.assertEqual(answer('cited-joint', reply)[0], {'answer': None, 'unreadable': True})

    def test_each_paper_on_its_own(self):
        """A paper is read once for each plant; an item goes only when all of its papers are on others."""
        yes, other, unsaid = ('{"studied": "x", "label": "%s"}' % x for x in cited.LABELS)
        got, prompts = answer('cited-read', yes, other, other)
        self.assertEqual(got['answer'], ['Croton tiglium', 'Ricinus communis'])     # the last one has no text
        self.assertEqual(got['read'], [['Croton tiglium', '10.1/a', 'yes'], ['Croton tiglium', '10.1/b', 'other plants only'],
                                       ['Croton argyratus', '10.1/b', 'other plants only']])
        self.assertEqual(len(prompts), 3)
        self.assertTrue(all('Rutin' not in p and PACK['question'] not in p for p in prompts))
        for last in (unsaid, 'no idea'):                                            # not known to be wrong: it stays
            self.assertIn('Croton argyratus', answer('cited-read', yes, other, last)[0]['answer'])
        self.assertEqual(answer('cited-read', other, other, other)[0]['answer'], ['Ricinus communis'])

    def test_a_label_for_every_pair_in_one_prompt(self):
        """The same pairs, labels and rule as cited-read: only the number of papers in a prompt differs."""
        def reply(*labels):
            return '\n'.join('{"pair": %d, "studied": "x", "label": "%s"}' % x for x in enumerate(labels, start=1))
        labels = 'yes', 'other plants only', 'Other plants only'
        got, (prompt,) = answer('cited-listed', 'Here: [' + reply(*labels) + ']')
        self.assertEqual(got, answer('cited-read', *('{"label": "%s"}' % x for x in labels))[0])
        self.assertEqual(got['answer'], ['Croton tiglium', 'Ricinus communis'])
        self.assertIn('1. text [1] and the plant Croton tiglium (some texts call it Tiglium officinale)\n'
                      '2. text [2] and the plant Croton tiglium (some texts call it Tiglium officinale)\n'
                      '3. text [2] and the plant Croton argyratus\n', prompt)
        self.assertIn('[2] Title: Croton lobatus\nAbstract: not available', prompt)
        self.assertNotIn('Rutin', prompt)
        short, _ = answer('cited-listed', reply('yes', 'other plants only') + '\n{"pair": 3, "label": ')
        self.assertEqual((short['read'][2][2], 'Croton argyratus' in short['answer']), ('unreadable', True))

    def test_every_system_gives_json(self):
        for name in cited.SYSTEMS:
            json.dumps(answer(name, '', '', '')[0])


class QuestionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facts = gq.Facts(small_plan(), gq.ancestors(ontology()))
        cls.evidence = SimpleNamespace(
            level=lambda c, t, doi: LEVELS.get((c, t, doi), 'open'), text={'q8': 'Croton lobatus. Seeds.'},
            pool=SimpleNamespace(texts={'q8': ('Croton lobatus', 'Seeds.')},
                                 other_names=lambda t, doi: 'Tiglium officinale; Tiglium album' if t == Q1 else ''))
        cls.records = citations.Records(cls.facts, cls.evidence)

    def test_an_item_is_wrong_when_all_its_papers_are(self):
        found = {(r['compound'], r['plant']): citations.is_wrong(r) for r in
                 self.records.of('G2', {'compound': QUERCETIN}) + self.records.of('G2', {'compound': RUTIN})}
        self.assertEqual({pair for pair, wrong in found.items() if wrong}, {(QUERCETIN, Q3)})
        self.assertIn((RUTIN, Q1), found)                                           # one of its two papers is fine

    def test_rates(self):
        candidates = {**dict.fromkeys(citations.RATED, ()), 'G2': [{'compound': QUERCETIN}, {'compound': RUTIN}]}
        got = citations.rates(self.records, candidates, {Q1, Q2, Q3})['G2']
        self.assertEqual(got, {'questions': 2, 'withWrongItem': 1, 'onlyWrongItems': 0, 'items': 5, 'wrongItems': 1})
        self.assertEqual(citations.rates(self.records, candidates, {Q1, Q2})['G2']['questions'], 1)

    def test_drawn_questions_have_a_wrong_and_a_right_item(self):
        candidates = {'G1b': [], 'G4': [], 'G2': [{'compound': c} for c in (QUERCETIN, RUTIN, RUTIN_FLAT, CROTIN)]}
        drawn = citations.draw(self.records, candidates, {Q1, Q2, Q3}, lambda type_, p: p['compound'])
        self.assertEqual([(t, p) for t, p, _ in drawn], [('G2', {'compound': QUERCETIN})])
        self.assertEqual(citations.draw(self.records, candidates, {Q1, Q2}, lambda type_, p: p['compound']), [])
        got = citations.pack('S-001', *drawn[0], self.facts, self.evidence)
        self.assertEqual(got['question'], 'Theo các bài báo mà KGVHerb dẫn, chất Quercetin được tìm thấy ở những cây nào?')
        self.assertEqual(got['records'][0], {'compound': 'Quercetin', 'plant': 'Croton tiglium', 'papers': {'10.1/a': 'rightPlant'}})
        self.assertEqual(got['texts'], [{'doi': 'q8', 'title': 'Croton lobatus', 'abstract': 'Seeds.'}])
        self.assertEqual(got['plantsAlsoCalled'], {'Croton tiglium': ['Tiglium album', 'Tiglium officinale']})
        self.assertNotIn('wikidata:', json.dumps(got))

    def test_score(self):
        replies = [{'id': 'S-001', 'answer': ['Croton tiglium', 'Croton argyratus']}]
        self.assertEqual(citations.score([PACK], replies, {}),
                         {'wrong': 1, 'wrongKept': 1, 'right': 2, 'rightKept': 1, 'unclear': 0, 'unreadable': 0})
        labels = {('10.1/b', 'Croton argyratus'): 'unclear', ('10.1/a', 'Croton tiglium'): 'other'}
        self.assertEqual(citations.score([PACK], [{'id': 'S-001', 'answer': None, 'unreadable': True}], labels),
                         {'wrong': 1, 'wrongKept': 0, 'right': 1, 'rightKept': 0, 'unclear': 1, 'unreadable': 1})
        with self.assertRaises(IntegrityError):
            citations.score([PACK], [], {})


if __name__ == '__main__':
    unittest.main()
