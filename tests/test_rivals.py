import json
import unittest

from test_citations import PACK
from vietherb_graphrag import cited, rivals

OTHER = 'other plants only'


def answer(system, *replies, pack=PACK):
    """(the answer of a system, the prompts it asked)"""
    run, asked, sent, replies = (rivals.SYSTEMS | cited.SYSTEMS)[system](pack), [], None, iter(replies)
    try:
        while True:
            prompts = run.send(sent)
            asked += prompts
            sent = [next(replies) for _ in prompts]
    except StopIteration as done:
        return done.value, asked


def labels(field, *values):
    return '\n'.join('{"%s": %d, "label": "%s"}' % (field, i, x) for i, x in enumerate(values, start=1))


class RivalTests(unittest.TestCase):
    def test_notes_then_an_answer(self):
        got, (prompt,) = answer('cited-notes', '{"text": 1, "note": "Croton tiglium"}\n{"answer": ["Croton tiglium"]}')
        self.assertEqual(got, {'answer': ['Croton tiglium']})
        _, (joint,) = answer('cited-joint', '{"answer": "not found"}')
        shared = prompt[:prompt.index('First read the papers')]
        self.assertTrue(joint.startswith(shared))                       # the same question, rule, records and texts
        self.assertIn(cited.STUDIED, shared)

    def test_one_reply_with_two_conclusions(self):
        """The model may label a pair as wrong and still keep the item: then only code drops it."""
        reply = labels('pair', 'yes', OTHER, OTHER) + '\n{"answer": ["Croton tiglium", "Croton argyratus", "Ricinus communis"]}'
        own, (first,) = answer('cited-own', reply)
        rule, (second,) = answer('cited-own-rule', reply)
        self.assertEqual(first, second)
        self.assertEqual(own['answer'], ['Croton tiglium', 'Croton argyratus', 'Ricinus communis'])
        self.assertEqual(rule['answer'], ['Croton tiglium', 'Ricinus communis'])
        self.assertEqual(rule, answer('cited-listed', labels('pair', 'yes', OTHER, OTHER))[0])
        _, (listed,) = answer('cited-listed', '')
        pairs = listed[listed.index('1. text [1]'):listed.index('\n\nFor each pair')]
        self.assertIn(pairs, first)

    def test_a_paper_that_is_not_relevant(self):
        got, prompts = answer('cited-graded', '{"label": "relevant"}', '{"label": "Not relevant"}')
        self.assertEqual(got['answer'], ['Croton tiglium', 'Ricinus communis'])                 # the last one has no text
        self.assertEqual(got['read'], [['10.1/a', 'relevant'], ['10.1/b', 'not relevant']])
        self.assertTrue(all(PACK['question'] in p for p in prompts))
        self.assertIn('Croton argyratus', answer('cited-graded', '', 'no idea')[0]['answer'])   # unreadable: it stays

    def test_claims(self):
        """Three pairs of a record and a paper with a text. Without support an item stays, unless the rule is strict."""
        replies = '{"label": "supported"}', '{"label": "refuted"}', '{"label": "not enough information"}'
        loose, prompts = answer('cited-claims', *replies)
        strict, same = answer('cited-claims-strict', *replies)
        self.assertEqual(prompts, same)
        self.assertEqual(loose['answer'], ['Croton tiglium', 'Croton argyratus', 'Ricinus communis'])
        self.assertEqual(strict['answer'], ['Croton tiglium'])
        self.assertIn('Claim: the compound Rutin was found in the plant Croton tiglium (some texts call it Tiglium officinale).', prompts[0])
        self.assertEqual(answer('cited-claims', *['{"label": "refuted"}'] * 3)[0]['answer'], ['Ricinus communis'])

    def test_what_names_settle(self):
        pack = {'plantsAlsoCalled': {'Croton tiglium': ['Tiglium officinale']}}

        def sure(title, level='toRead', abstract=None):
            return rivals.sure(pack, 'Croton tiglium', {'title': title, 'abstract': abstract}, level)
        self.assertEqual(sure('Seeds of Croton tiglium L.'), 'yes')
        self.assertEqual(sure('Seeds of Croton-tiglium', abstract='C. tiglium is toxic.'), 'yes')
        self.assertEqual(sure('Toxins of Tiglium officinale'), 'yes')
        self.assertEqual(sure('Croton lobatus', 'otherSpecies'), OTHER)
        for title in ('Croton tiglium and Croton lobatus', 'Croton tiglium compared with C. lobatus', 'Seeds of a croton', 'Purging nuts'):
            self.assertIsNone(sure(title), title)

    def test_only_doubtful_papers_are_read(self):
        got, prompts = answer('cited-cascade')
        self.assertEqual((got['answer'], got['prompts'], prompts), (['Croton tiglium', 'Ricinus communis'], 0, []))
        pack = json.loads(json.dumps(PACK))
        pack['texts'][0]['title'] = 'Croton tiglium and Croton lobatus'
        got, prompts = answer('cited-cascade', '{"label": "%s"}' % OTHER, pack=pack)
        self.assertEqual((got['answer'], got['prompts']), (['Ricinus communis'], 1))
        self.assertEqual(prompts, answer('cited-read', '', '', '', pack=pack)[1][:1])           # the prompt of cited-read

    def test_nothing_goes_before_a_model_has_read_it(self):
        got, prompts = answer('cited-confirm', '{"label": "%s"}' % OTHER, '{"label": "yes"}')
        self.assertEqual((got['answer'], got['prompts']), (['Croton tiglium', 'Croton argyratus', 'Ricinus communis'], 2))
        self.assertEqual(prompts, answer('cited-read', '', '', '')[1][1:])      # not the paper that names the plant alone

    def test_every_system_gives_json_and_reads_bad_replies(self):
        for name in rivals.SYSTEMS:
            json.dumps(answer(name, *[''] * 4)[0])


if __name__ == '__main__':
    unittest.main()
