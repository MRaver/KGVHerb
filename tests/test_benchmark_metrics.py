import itertools
import math
import unittest

from vietherb_benchmark import metrics as m


class SetAndCitationTests(unittest.TestCase):
    def test_set_scores(self):
        s = m.set_scores({'a', 'b', 'c', 'd'}, ['a', 'b', 'x', 'x'])
        self.assertEqual((s['precision'], s['recall'], s['exact']), (2 / 3, 0.5, False))
        self.assertAlmostEqual(s['f1'], 2 * (2 / 3) * 0.5 / (2 / 3 + 0.5))
        self.assertTrue(m.set_scores('ab', 'ba')['exact'])

    def test_an_empty_answer_has_no_precision_and_an_empty_gold_set_is_refused(self):
        empty = m.set_scores({'a'}, set())
        self.assertEqual((empty['precision'], empty['recall'], empty['f1']), (None, 0, 0))
        scores = [empty, m.set_scores({'a'}, {'a', 'b'})]
        self.assertEqual(m.average(scores, 'precision'), (0.5, 1))
        self.assertEqual(m.average(scores, 'recall'), (0.5, 2))
        self.assertEqual(m.average([empty], 'precision'), (None, 0))
        with self.assertRaises(ValueError):
            m.set_scores(set(), {'a'})

    def test_citations_are_scored_per_claim_and_per_citation(self):
        attested = {'c1': {'p1', 'p2'}, 'c2': {'p3'}, 'c3': {'p4'}}
        answer = {'c1': ['p1', 'p9'], 'c2': ['p3', 'p3'], 'c3': [], 'invented': ['p1']}
        self.assertEqual(m.citation_scores(answer, attested),
                         {'claims': 4, 'citations': 4, 'recall': 0.5, 'precision': 0.5})
        self.assertEqual(m.citation_scores({}, attested),
                         {'claims': 0, 'citations': 0, 'recall': None, 'precision': None})


class AbstentionTests(unittest.TestCase):
    def test_the_worked_example_of_the_reading_note(self):
        """docs/literature/compact/abstention_survey.md: N1..N5 = 60, 10, 10, 5, 15."""
        r = m.abstention_scores([(True, 'correct')] * 60 + [(True, 'wrong')] * 10
                                + [(True, 'abstained')] * 10 + [(False, 'wrong')] * 5
                                + [(False, 'abstained')] * 15)
        self.assertEqual([r[k] for k in ('N1', 'N2', 'N3', 'N4', 'N5')], [60, 10, 10, 5, 15])
        for name, value in {'accuracy': 0.75, 'precision': 0.6, 'recall': 0.5, 'coverage': 0.75,
                            'reliableAccuracy': 0.8, 'effectiveReliability': 0.45,
                            'overAbstention': 0.125, 'recallUnanswerable': 0.75,
                            'f1': 2 * 0.6 * 0.5 / 1.1}.items():
            self.assertAlmostEqual(r[name], value, msg=name)

    def test_always_abstaining_has_full_recall_and_no_coverage(self):
        r = m.abstention_scores([(True, 'abstained')] * 3 + [(False, 'abstained')])
        self.assertEqual((r['recall'], r['precision'], r['coverage'], r['reliableAccuracy']),
                         (1, 0.25, 0, None))

    def test_an_unanswerable_question_cannot_be_answered_correctly(self):
        with self.assertRaises(ValueError):
            m.abstention_scores([(False, 'correct')])


class AgreementTests(unittest.TestCase):
    def test_cohen_kappa_by_hand(self):
        """50 items: both yes 20, only the first 5, only the second 10, both no 15."""
        r = m.cohen_kappa([('y', 'y')] * 20 + [('y', 'n')] * 5 + [('n', 'y')] * 10
                          + [('n', 'n')] * 15)
        self.assertAlmostEqual(r['agreement'], 0.7)
        self.assertAlmostEqual(r['kappa'], 0.4)
        self.assertAlmostEqual(r['perLabel']['y'], 40 / 55)

    def test_kappa_is_low_when_one_label_dominates(self):
        r = m.cohen_kappa([('y', 'y')] * 94 + [('y', 'n')] * 3 + [('n', 'y')] * 3)
        self.assertEqual(r['agreement'], 0.94)
        self.assertLess(r['kappa'], 0)
        self.assertGreater(r['perLabel']['y'], 0.96)
        self.assertEqual(r['perLabel']['n'], 0)
        self.assertIsNone(m.cohen_kappa([('y', 'y')] * 5)['kappa'])
        self.assertIsNone(m.cohen_kappa([])['kappa'])

    def test_krippendorff_worked_examples(self):
        """Krippendorff, Computing Krippendorff's Alpha-Reliability (2011), examples A to C."""
        self.assertAlmostEqual(
            m.krippendorff_alpha(zip('0100000010', '1110010000')), 0.095, places=3)
        self.assertAlmostEqual(
            m.krippendorff_alpha(zip('aabbdcccedda', 'babbbccceddd')), 0.692, places=3)
        four = ('123321412...', '1233224125.3', '.3332342251.', '12332441251.')
        units = [[x for x in column if x != '.'] for column in zip(*four)]
        self.assertAlmostEqual(m.krippendorff_alpha(units), 0.743, places=3)
        self.assertIsNone(m.krippendorff_alpha([['a', 'a'], ['a']]))


class PairedTests(unittest.TestCase):
    def test_mcnemar_by_hand(self):
        self.assertAlmostEqual(m.mcnemar(1, 8), 2 * (1 + 9) / 512)
        self.assertEqual(m.mcnemar(8, 1), m.mcnemar(1, 8))
        self.assertEqual((m.mcnemar(0, 0), m.mcnemar(5, 5)), (1, 1))

    def test_power_equals_the_sum_over_all_outcomes(self):
        n, a, b = 14, 0.5, 0.05
        direct = sum(math.comb(n, i) * math.comb(n - i, j) * a ** i * b ** j
                     * (1 - a - b) ** (n - i - j)
                     for i, j in itertools.product(range(n + 1), repeat=2)
                     if i + j <= n and m.mcnemar(i, j) < 0.05)
        self.assertAlmostEqual(m.mcnemar_power(n, a, b), direct)
        self.assertEqual(m.mcnemar_power(50, 0, 0), 0)
        self.assertLess(m.mcnemar_power(100, 0.1, 0.1), 0.05)   # exact test: no false excess

    def test_not_worse_power_equals_the_sum_over_all_outcomes(self):
        n, only_a, only_b, margin = 7, 0.15, 0.25, 0.4
        chance = 0.0
        for outcome in itertools.product((1, -1, 0), repeat=n):
            mean = sum(outcome) / n
            spread = math.sqrt(sum((x - mean) ** 2 for x in outcome) / n)
            if mean - 1.96 * spread / math.sqrt(n) > -margin:
                chance += math.prod({1: only_a, -1: only_b, 0: 1 - only_a - only_b}[x] for x in outcome)
        self.assertTrue(0 < chance < 1)
        self.assertAlmostEqual(m.not_worse_power(n, only_a, only_b, margin), chance)

    def test_equal_systems_may_miss_a_narrow_margin(self):
        self.assertAlmostEqual(m.not_worse_power(280, 0, 0, 0.05), 1)
        self.assertLess(m.not_worse_power(280, 0.1, 0.1, 0.05), 0.5)
        self.assertGreater(m.not_worse_power(280, 0.1, 0.1, 0.08), 0.8)

    def test_holm(self):
        for got, expected in zip(m.holm([0.01, 0.04, 0.03, 0.005]), [0.03, 0.06, 0.06, 0.02]):
            self.assertAlmostEqual(got, expected)
        self.assertEqual(m.holm([0.9, 0.8]), [1, 1])

    def test_exact_randomization_over_groups(self):
        r = m.compare([1] * 5, [0] * 5, 'abcde', rounds=200)
        self.assertEqual((r['difference'], r['p'], r['ci95']), (1, 2 / 32, [1, 1]))
        same = m.compare([0.1, 0.2, 0.3], [0.1, 0.2, 0.3], 'abc', rounds=200)
        self.assertEqual((same['difference'], same['p']), (0, 1))

    def test_questions_on_one_plant_do_not_count_as_independent(self):
        a, b = [1] * 40, [0] * 40
        clustered = m.compare(a, b, [i // 10 for i in range(40)], rounds=500)
        separate = m.compare(a, b, range(40), rounds=500)
        self.assertEqual((clustered['groups'], clustered['p']), (4, 2 / 16))
        self.assertLess(separate['p'], 0.01)

    def test_group_sizes_weigh_in_and_the_seed_fixes_the_result(self):
        a, b, groups = [1, 1, 1, 0], [0, 0, 0, 1], ['x', 'x', 'x', 'y']
        r = m.compare(a, b, groups, rounds=300)
        self.assertEqual((r['difference'], r['ci95']), (0.5, [-1, 1]))
        self.assertEqual(r, m.compare(a, b, groups, rounds=300))
        with self.assertRaises(ValueError):
            m.compare([1], [1, 2], ['x'])


if __name__ == '__main__':
    unittest.main()
