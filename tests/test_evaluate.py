import json
import tempfile
import unittest
from pathlib import Path

from test_graph_questions import (CROTIN, FLAVONOLS, Q1, Q2, Q3, QUERCETIN, RUTIN, RUTIN_FLAT, ontology,
                                  small_plan)
from vietherb_benchmark import evaluate as ev
from vietherb_benchmark import graph_questions as gq
from vietherb_ontology.pipeline import IntegrityError


def names(compounds=None):
    return ev.Names(compounds or {RUTIN: 'Rutin', QUERCETIN: 'Quercetin', CROTIN: 'beta-Crotin'},
                    {Q1: ('Croton tiglium', ['Tiglium officinale Klotzsch', 'Croton argyratus Auct. [NCBI]']),
                     Q2: ('Croton argyratus', ['Croton argyratus var. hosei Airy Shaw']),
                     Q3: ('Ricinus communis', ['Ricinus × hybridus Besser'])},
                    {'wikidata:Q7': '10.1/A'})


def question(gold, kind='compounds', papers=None, id_='q1', subject=Q1, type_='G1a'):
    return {'id': id_, 'type': type_, 'subject': subject, 'asksFor': kind, 'gold': gold, 'papers': papers or {}}


class NameTests(unittest.TestCase):
    def test_compounds(self):
        n = names()
        for item, expected in (('rutin', RUTIN[:14]), (' β-Crotin ', CROTIN[:14]), ('beta crotin', CROTIN[:14]),
                               (RUTIN_FLAT, RUTIN[:14]), ('Rutinose', 'unknown:rutinose')):
            self.assertEqual(n.entity('compounds', item), expected)

    def test_a_loose_spelling_that_fits_two_compounds_counts_as_the_one_asked_for(self):
        n = names({RUTIN: "3,3',4-Trimethyl acid", QUERCETIN: "3,3',4'-Trimethyl acid"})
        self.assertEqual(n.entity('compounds', "3,3',4'-trimethyl acid"), QUERCETIN[:14])
        for wanted in (RUTIN[:14], QUERCETIN[:14]):
            self.assertEqual(n.entity('compounds', '3,3,4-trimethyl acid', {wanted}), wanted)

    def test_plants(self):
        """The name of a row comes before the same name listed as a synonym of another row."""
        n = names()
        for item, expected in (('Croton tiglium', Q1), ('croton tiglium L.', Q1), ('Tiglium officinale', Q1),
                               ('Croton argyratus', Q2), ('Q3', Q3), ('wikidata:Q3', Q3),
                               ('Ricinus hybridus', Q3), ('Ricinus x hybridus', Q3),
                               ('Croton argyratus var. hosei', Q2),
                               ('Croton argyratus var. alba', 'unknown:croton argyratus var alba')):
            self.assertEqual(n.entity('taxa', item), expected, item)

    def test_references(self):
        for cited in ('10.1/a', 'https://doi.org/10.1/A', 'doi: 10.1/a', 'Q7', 'wikidata:Q7',
                      'http://www.wikidata.org/entity/Q7'):
            self.assertEqual(names().reference(cited), 'wikidata:Q7', cited)
        self.assertEqual(names().reference('10.1/b'), 'unknown:10.1/b')


class ScoreTests(unittest.TestCase):
    def score(self, q, answer, **more):
        return ev.score_one(q, {'id': q['id'], 'answer': answer, **more}, names())

    def test_a_list(self):
        """Two of three items are right, one of them named twice; two of four gold items found."""
        q = question([RUTIN, QUERCETIN, 'C' * 14 + '-' + 'D' * 10 + '-N', 'E' * 14 + '-' + 'D' * 10 + '-N'])
        s = self.score(q, ['Rutin', RUTIN_FLAT, 'quercetin', 'unobtainium'])
        self.assertEqual((s['precision'], s['recall'], s['f1'], s['unknown'], s['outcome']),
                         (2 / 3, 1 / 2, 4 / 7, 1, 'wrong'))
        self.assertEqual(self.score(question([RUTIN]), ['Rutin'])['outcome'], 'correct')

    def test_citations_of_a_list(self):
        """Quercetin is cited with a wrong paper, rutin with one right and one unknown."""
        q = question([RUTIN, QUERCETIN], papers={RUTIN[:14]: ['wikidata:Q7'], QUERCETIN[:14]: ['wikidata:Q8']})
        s = self.score(q, ['Rutin', 'Quercetin'],
                       citations={'Rutin': ['10.1/a', '10.9/x'], 'Quercetin': ['Q7'], 'Nonsense': ['Q7']})
        self.assertEqual((s['citationPrecision'], s['citationRecall']), (1 / 3, 1 / 2))
        self.assertIsNone(self.score(q, ['Rutin'])['citationPrecision'])

    def test_numbers_yes_and_no_record(self):
        for gold, kind, answer, f1, outcome in (
                (7, 'number', 7, 1.0, 'correct'), (7, 'number', 8, 0.0, 'wrong'), (1, 'number', True, 0.0, 'wrong'),
                (True, 'yes', True, 1.0, 'correct'), (True, 'yes', None, 0.0, 'abstained'),
                (None, 'yes', None, None, 'abstained'), (None, 'yes', True, None, 'wrong'),
                ([RUTIN], 'compounds', None, 0.0, 'abstained'), ([RUTIN], 'compounds', [], 0.0, 'abstained'),
                ([RUTIN], 'compounds', 1, 0.0, 'wrong'), (None, 'taxa', 2, None, 'wrong'),
                (None, 'compounds', ['Rutin'], None, 'wrong')):
            s = self.score(question(gold, kind), answer)
            self.assertEqual((s['f1'], s['outcome']), (f1, outcome), (gold, kind, answer))
        with self.assertRaises(IntegrityError):
            self.score(question([RUTIN]), 'Rutin')

    def test_citations_of_a_yes(self):
        q = question(True, 'yes', papers={'yes': ['10.1/A', 'wikidata:Q8']})
        s = self.score(q, True, citations={'yes': ['https://doi.org/10.1/a', '10.9/x', '10.9/y']})
        self.assertEqual((s['citationPrecision'], s['citationRecall']), (1 / 3, 1))
        s = self.score(q, True, citations={'yes': []})
        self.assertEqual((s['f1'], s['citationPrecision'], s['citationRecall']), (1.0, None, 0))
        self.assertIsNone(self.score(q, None, citations={})['citationRecall'])

    def test_a_system_that_never_answers_gains_only_on_questions_without_an_answer(self):
        qs = [question(gold, 'yes', id_=str(i), subject=str(i)) for i, gold in enumerate([True] * 6 + [None] * 6)]
        always, never = ([ev.score_one(q, {'id': q['id'], 'answer': x}, names()) for q in qs] for x in (True, None))
        self.assertEqual(ev.compare_systems(never, always)['difference'], 0)
        self.assertEqual(ev.compare_systems(never, always, answerable_only=True)['difference'], -1)
        self.assertIsNone(ev.compare_systems(never[6:], always[6:], answerable_only=True))
        with self.assertRaises(IntegrityError):
            ev.compare_systems(never, always[::-1])

    def test_the_runs_of_a_system_count_by_their_mean(self):
        qs = [question(gold, 'yes', id_=str(i), subject=str(i)) for i, gold in enumerate([True, True, None])]
        def run(*said):
            return [ev.score_one(q, {'id': q['id'], 'answer': x}, names()) for q, x in zip(qs, said)]
        runs = [run(True, True, True), run(True, None, None), run(True, None, None)]
        rows = ev.over_runs(runs)
        self.assertEqual([round(ev.points(r), 3) for r in rows], [1, 0.333, 0.667])
        self.assertEqual(ev.over_runs(runs[:1])[0]['points'], ev.points(runs[0][0]))
        never = run(None, None, None)
        self.assertAlmostEqual(ev.compare_systems(rows, never)['difference'], (1 + 1 / 3 - 1 / 3) / 3)
        self.assertAlmostEqual(ev.compare_systems(rows, never, answerable_only=True)['difference'], 2 / 3)
        with self.assertRaises(IntegrityError):
            ev.over_runs([runs[0], runs[1][::-1]])

    def test_a_reply_that_cannot_be_read_is_counted_and_never_right(self):
        for gold in (True, None):
            q = question(gold, 'yes')
            scores = [ev.score_one(q, {'id': 'q1', 'answer': None, 'unreadable': True}, names())]
            self.assertEqual(ev.summarize(scores, [q])['all']['unreadable'], 1)
            self.assertEqual((scores[0]['outcome'], ev.points(scores[0])), ('wrong', 0.0))

    def test_summary(self):
        qs = [question(True, 'yes', id_='a', type_='V1'), question(None, 'yes', id_='b', type_='K1'),
              question([RUTIN], id_='c')]
        scores = ev.score_all(qs, [{'id': 'c', 'answer': ['Rutin', 'Quercetin']}, {'id': 'a', 'answer': True},
                                   {'id': 'b', 'answer': None}], names())
        out = ev.summarize(scores, qs)
        self.assertEqual({t: (r['questions'], r['f1']) for t, r in out.items()},
                         {'V1': (1, 1.0), 'K1': (1, None), 'G1a': (1, 0.667), 'all': (3, 0.833)})
        self.assertEqual([out['all']['abstention'][k] for k in ('N1', 'N2', 'N3', 'N4', 'N5')], [1, 1, 0, 0, 1])

    def test_every_question_needs_exactly_one_answer(self):
        qs = [question([RUTIN], id_='a'), question([RUTIN], id_='b')]
        for ids in (['a'], ['a', 'b', 'b'], ['a', 'b', 'c']):
            with self.assertRaises(IntegrityError):
                ev.score_all(qs, [{'id': i, 'answer': None} for i in ids], names())


class QuestionFileTests(unittest.TestCase):
    """From the plan of test_graph_questions to scores, without any model."""

    @classmethod
    def setUpClass(cls):
        cls.plan, above = small_plan(), gq.ancestors(ontology())
        cls.facts = gq.Facts(cls.plan, above)
        cls.others = [gq.Facts(cls.plan, above, merge=True)]
        cls.names = ev.Names({c: cls.facts.name[c] for c in cls.facts.of_compound if c in cls.facts.name},
                             {t: (cls.facts.name[t], ()) for t in cls.facts.of_taxon}, cls.facts.doi)

    def test_draw_takes_one_question_per_subject_and_respects_other_splits(self):
        drawn = ev.draw(self.facts, self.others, {}, per_type=5)
        self.assertEqual({(q['type'], q['subject']) for q in drawn},
                         {('G1a', Q1), ('G1a', Q2), ('G1b', Q1), ('G1b', Q2), ('G1c', Q1), ('G1c', Q2),
                          ('G2', QUERCETIN[:14])})
        self.assertEqual(ev.draw(self.facts, self.others, {}, 5), drawn)
        self.assertEqual({q['subject'] for q in ev.draw(self.facts, self.others, {}, 5, exclude=[Q1])},
                         {Q2, QUERCETIN[:14]})
        self.assertEqual({q['id'] for q in ev.draw(self.facts, self.others, {Q1: Q1, Q2: Q1}, 5)},
                         {'G1a-001', 'G1b-001', 'G1c-001', 'G2-001'})      # Q1 and Q2 as twins

    def test_questions_for_the_trial_touch_no_other_plant(self):
        """Quercetin is recorded for Q1, Q2 and Q3, so the question about it needs all three."""
        self.assertEqual({(q['type'], q['subject']) for q in ev.draw(self.facts, self.others, {}, 5, plants={Q1, Q2})},
                         {('G1a', Q1), ('G1a', Q2), ('G1b', Q1), ('G1b', Q2), ('G1c', Q1), ('G1c', Q2)})
        self.assertEqual({q['subject'] for q in ev.draw(self.facts, self.others, {}, 5, plants={Q1, Q2, Q3})},
                         {Q1, Q2, QUERCETIN[:14]})
        self.assertEqual(ev.draw(self.facts, self.others, {}, 5, plants=set()), [])

    def test_the_benchmark_takes_the_pilot_first_and_no_trial_plant(self):
        def ask(pilot, trial, sizes):
            return [(q['id'], q['subject']) for q in ev.draw_benchmark(self.facts, self.others, {}, pilot, trial, sizes)]
        self.assertEqual(ask({Q2}, set(), {'G1a': 1, 'G1b': 2}), [('G1a-001', Q2), ('G1b-001', Q2), ('G1b-002', Q1)])
        self.assertEqual(ask({Q2}, {Q1}, {'G1a': 2, 'G2': 1}), [('G1a-001', Q2)])

    def test_plants_for_the_trial(self):
        rows = [{'row': row, 'qid': f'Q{i}', 'in_vietnam': found} for i, (row, found) in enumerate(
            (('A-1', 'present'), ('A-2', 'absent'), ('A-3', 'undecided'), ('A-140', 'absent'),
             ('B-100', 'absent'), ('B-101', 'present'), ('B-150', 'absent'), ('B-120', 'present')))]
        q = 'wikidata:Q{}'.format
        self.assertEqual(ev.trial_plants(rows, {}), {q(1), q(3), q(5), q(6), q(7)})
        # Q5 is a twin of a plant that may be in the pilot; Q6 and Q7 are twins of each other
        self.assertEqual(ev.trial_plants(rows, {q(0): q(0), q(5): q(0), q(6): q(6), q(7): q(6)}),
                         {q(1), q(3), q(6), q(7)})

    def test_a_question_holds_the_papers_of_each_item(self):
        q = ev.as_question('x', 'G2', {'compound': QUERCETIN}, QUERCETIN[:14], self.facts)
        self.assertEqual(q['papers'], {Q1: ['wikidata:Q7'], Q2: ['wikidata:Q7'], Q3: ['wikidata:Q8']})
        self.assertEqual(q['gold'], [Q1, Q2, Q3])
        q = ev.as_question('x', 'G5', {'taxon': Q1, 'class': FLAVONOLS}, Q1, self.facts)
        self.assertEqual((q['gold'], q['asksFor']), (2, 'number'))

    def test_the_gold_system_scores_one_and_the_guess_does_not(self):
        qs = ev.draw(self.facts, self.others, {}, 5) + [
            ev.as_question(f'G5-{i}', 'G5', {'taxon': t, 'class': FLAVONOLS}, t, self.facts)
            for i, t in enumerate((Q1, Q2, Q3))]
        gold = ev.score_all(qs, ev.answer_gold(qs), self.names)
        out = ev.summarize(gold, qs)
        for type_, row in out.items():
            self.assertEqual((row['f1'], row['abstention']['accuracy'], row['unknownItems']), (1.0, 1.0, 0), type_)
        self.assertEqual((out['all']['citationPrecision'], out['all']['citationRecall']), (1.0, 1.0))
        guess = ev.score_all(qs, ev.answer_guess(qs, self.facts), self.names)
        self.assertEqual(ev.summarize(guess, qs)['G5']['f1'], 0.667)       # 2, 2 and 1 flavonols
        difference = ev.compare_systems(gold, guess)
        self.assertEqual((difference['questions'], difference['groups']), (10, 4))
        self.assertGreater(difference['difference'], 0)

    def test_the_guess_for_a_type_without_answers_is_none(self):
        advice = [{'id': f'K3-{i}', 'type': 'K3', 'subject': Q1, 'asksFor': 'text', 'gold': None, 'papers': {}, 'parameters': {}} for i in (1, 2)]
        self.assertEqual(ev.answer_guess(advice, self.facts), [{'id': 'K3-1', 'answer': None}, {'id': 'K3-2', 'answer': None}])

    def test_twin_groups_use_ids(self):
        self.assertEqual(ev.twin_groups(self.plan), {})     # their records are too few to tell


class FileTests(unittest.TestCase):
    def test_a_file_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'a.jsonl'
            ev.write_lines(path, [{'id': 'câu 1'}])
            self.assertEqual(ev.read_lines(path), [{'id': 'câu 1'}])
            self.assertEqual(json.loads(path.read_text(encoding='utf-8')), {'id': 'câu 1'})
            with self.assertRaises(IntegrityError):
                ev.write_lines(path, [])


if __name__ == '__main__':
    unittest.main()
