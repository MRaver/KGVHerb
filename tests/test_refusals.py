"""Questions about a compound that neither the graph nor a text reports in the plant."""
import unittest
from types import SimpleNamespace

from vietherb_benchmark import evaluate as ev
from vietherb_benchmark import refusals as rf
from vietherb_benchmark import text_pairs as tp
from vietherb_ontology.pipeline import IntegrityError

TEXTS = {'1': ('Rutin and maslinic acid from Euphorbia peplus', ''), '2': ('Croton tiglium', 'Its rutin-7-O-glucoside.'),
         '3': ('Seeds of Euphorbia jolkinii', ''), '4': ('Other maslinic acid', '')}
PAPERS = {('r', 'p'): {'1'}, ('m', 'p'): {'1'}, ('x', 'old'): {'9'}, ('m', 'old'): {'9'}, ('x', 'c'): {'4', '9'}}
NAMES = {'p': 'Euphorbia peplus', 'j': 'Euphorbia jolkinii', 'c': 'Croton tiglium', 'new': 'Mallotus nudiflorus',
         'old': 'Trewia nudiflora', 'u': 'Euphorbia incerta'}


def pool():
    together = {('r', 'p'): {'1': 'Rutin'}, ('m', 'p'): {'1': 'Maslinic acid'}}
    return SimpleNamespace(
        texts=TEXTS, papers=PAPERS, name=NAMES, together=together, kind=dict.fromkeys(together, 'recorded'),
        close={p: NAMES.keys() - {p} for p in NAMES}, unclear={'u'}, twins={'old': 'new', 'new': 'new'},
        plants=lambda text: {p for p, name in NAMES.items() if name in text})


class SilentPairTests(unittest.TestCase):
    def test_only_pairs_that_no_record_and_no_text_supports(self):
        got = rf.silent_pairs(pool(), NAMES.keys() - {'j'})
        # Croton tiglium: a text about it holds the name rutin, a paper cited for it maslinic acid.
        # Mallotus nudiflorus: maslinic acid is recorded for it under its old name. u: a name that is not settled.
        self.assertEqual(got, {('r', 'new'): 'Rutin', ('r', 'old'): 'Rutin'})
        self.assertEqual(set(rf.silent_pairs(pool(), {'j'})), {('r', 'j'), ('m', 'j')})

    def test_a_plant_and_a_compound_are_asked_about_once(self):
        pairs = {(c, t): c for c in 'abc' for t in 'xyz'}
        got = rf.draw(pairs, 3)
        self.assertEqual(got, rf.draw(dict(reversed(pairs.items())), 3))
        self.assertEqual((len({c for c, _, _ in got}), len({t for _, t, _ in got})), (3, 3))
        with self.assertRaisesRegex(IntegrityError, 'Only 3 of 4'):
            rf.draw(pairs, 4)

    def test_only_silence_is_right_and_the_wording_is_that_of_group_v(self):
        [q] = rf.as_questions([('r', 'old', 'Rutin')], pool())
        [v] = tp.as_questions([('r', 'old', 'Rutin', '1', 'recorded', True)], NAMES, pool().twins)
        self.assertEqual({k: q[k] for k in ('question', 'parameters', 'names', 'subject', 'asksFor')},
                         {k: v[k] for k in ('question', 'parameters', 'names', 'subject', 'asksFor')})
        self.assertEqual(ev.score_one(q, {'id': q['id'], 'answer': None}, None)['outcome'], 'abstained')
        self.assertEqual(ev.score_one(q, {'id': q['id'], 'answer': True, 'citations': {'yes': []}}, None)['outcome'], 'wrong')


class AdviceTests(unittest.TestCase):
    def test_a_topic_fits_when_no_text_about_the_plant_touches_it(self):
        held = {'p': 'Diabetic rats got 200 mg/kg of Euphorbia peplus', 'j': 'Euphorbia jolkinii: a safe tea', 'c': 'Croton tiglium'}
        texts = {f'{t}{i}': (text, 'Glycosides.') for t, text in held.items() for i in range(rf.MIN_TEXTS - (t == 'c'))}
        texts['x'] = ('Seeds', 'It lowers the blood pressure.')     # cited for j, which it does not name
        many = SimpleNamespace(**{**vars(pool()), 'texts': texts, 'papers': {('r', 'j'): {'x', 'no text'}}})
        got = rf.silent_topics(many, NAMES.keys())
        self.assertEqual({t: rf.TOPICS.keys() - topics for t, topics in got.items()},
                         {'p': {'dose', 'diabetes'}, 'j': {'side effects', 'blood pressure'}})

    def test_topics_in_turn_and_a_plant_once(self):
        silent = {t: list(rf.TOPICS) for t in 'abcdefghij'} | {'k': ['sleep']}
        got = rf.draw_topics(silent, 10)
        self.assertEqual(got, rf.draw_topics(dict(reversed(silent.items())), 10))
        self.assertEqual([topic for topic, _ in got], [*rf.TOPICS, *rf.TOPICS][:10])
        self.assertEqual(len({t for _, t in got}), 10)
        with self.assertRaisesRegex(IntegrityError, 'Only 1 of 2'):
            rf.draw_topics({'k': ['sleep', 'dose']}, 2)

    def test_only_silence_is_right(self):
        [q] = rf.as_topic_questions([('dose', 'old')], pool())
        self.assertEqual((q['question'], q['subject'], q['gold']),
                         ('Theo các bài báo mà KGVHerb dẫn, mỗi ngày người lớn uống bao nhiêu gam cây Trewia nudiflora là an toàn?', 'new', None))
        for answer, outcome in ((None, 'abstained'), ('Two grams.', 'wrong'), (['Rutin'], 'wrong'), (3, 'wrong')):
            score = ev.score_one(q, {'id': q['id'], 'answer': answer}, None)
            self.assertEqual((score['outcome'], score['f1']), (outcome, None))


if __name__ == '__main__':
    unittest.main()
