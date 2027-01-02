import math
import random
import unittest

from vietherb_benchmark import citation_risk as cr


class Table(unittest.TestCase):
    rows = [('a', 'Q1', 'Croton', 'P1'), ('a', 'Q2', 'Croton', 'P1'), ('a', 'Q3', 'Vitex', 'P1'),
            ('b', 'Q1', 'Croton', 'P1'), ('a', 'Q1', 'Croton', 'P2')]

    def test_features_of_a_pair(self):
        of = cr.table(self.rows)
        got = dict(zip(cr.FEATURES, cr.features(of, 'Q1', 'P1')))
        self.assertAlmostEqual(got['organismsPerCompound'], (math.log2(3) + 0) / 2)
        self.assertAlmostEqual(got['organismsOfPaper'], math.log2(3))
        self.assertEqual((got['compoundsOfPair'], got['compoundsOfPaper']), (1, 1))
        self.assertEqual(got['congenersInPaper'], 1)        # Q2, not Q3
        self.assertEqual(got['sharedWithCongener'], 0.5)    # a, not b
        self.assertEqual(got['hasOtherPaper'], 0.5)         # a is also in P2
        self.assertEqual(got['papersOfOrganism'], 1)

    def test_an_organism_alone_in_its_paper(self):
        self.assertEqual(cr.features(cr.table([('a', 'Q1', 'Croton', 'P1')]), 'Q1', 'P1'), [0] * 8)


class Share(unittest.TestCase):
    of = cr.table(Table.rows)

    def test_each_compound_has_one_vote_shared_by_its_organisms(self):
        self.assertAlmostEqual(cr.share(self.of, 'Q1', 'P1'), (1 / 3 + 1) / 2)      # a with three organisms, b alone
        self.assertAlmostEqual(cr.share(self.of, 'Q3', 'P1'), (1 / 3) / 2)
        self.assertEqual(cr.share(self.of, 'Q1', 'P2'), 1)

    def test_the_shares_of_a_paper_add_up_to_one(self):
        rng = random.Random(3)
        of = cr.table([(f'c{rng.randrange(9)}', f'Q{rng.randrange(6)}', 'Croton', 'P') for _ in range(40)])
        self.assertAlmostEqual(sum(cr.share(of, q, 'P') for q in of.listed['P']), 1)

    def test_cuts(self):
        low, high = cr.cuts([.05, .2, .2, .9], [1, 1, 0, 0], at=(.1, .5))
        self.assertEqual((low['pairs'], low['wrong'], low['precision'], low['recall'], low['rightFlagged']), (1, 1, 100, 50, 0))
        self.assertEqual((high['pairs'], high['wrong'], high['precision'], high['recall'], high['rightFlagged']), (3, 2, 66.7, 100, 50))
        self.assertIsNone(cr.cuts([.5, .6], [1, 0], at=(.1,))[0]['precision'])

    def test_gains_follow_the_order_and_ties_count_by_chance(self):
        self.assertEqual(cr.gains([4, 3, 2, 1], [1, 1, 0, 0], read=(25, 50, 100)), [50, 100, 100])
        self.assertEqual(cr.gains([1, 1, 1, 1], [1, 0, 1, 0], read=(25, 50, 100)), [25, 50, 100])
        self.assertEqual(cr.gains([2, 1, 1, 1], [0, 1, 1, 1], read=(25, 50)), [0, 33.3])

    def test_line(self):
        out = cr.line([.1, .1, .5, 1], [1, 1, 0, 0], k=2, classes=(0, .3, 1.01))
        self.assertEqual((out['found'], out['expected']), (2, 1.6))
        self.assertEqual(out['classes'], [{'share': [0, .3], 'pairs': 2, 'found': 100, 'expected': 80},
                                          {'share': [.3, 1], 'pairs': 2, 'found': 0, 'expected': 0}])


class Law(unittest.TestCase):
    def test_finds_k(self):
        bins = {n: (round(1000 * (1 - 2 / n)), 1000) for n in (4, 5, 8, 10, 20)}
        self.assertAlmostEqual(cr.fit_law(bins), 2, places=6)

    def test_bins_with_more_records_count_more(self):
        self.assertLess(abs(cr.fit_law({4: (500, 1000), 5: (0, 1)}) - 2), 0.05)


class Regression(unittest.TestCase):
    def test_solve(self):
        self.assertEqual([round(x, 9) for x in cr.solve([[0, 2], [1, 1]], [4, 3])], [1, 2])

    def test_finds_the_slope_of_simulated_data(self):
        rng = random.Random(1)
        xs = [[rng.gauss(0, 1), rng.gauss(0, 1)] for _ in range(4000)]
        ys = [int(rng.random() < 1 / (1 + math.exp(-(1.5 * a - 0.5)))) for a, _ in xs]
        risk = cr.fit(xs, ys)
        self.assertAlmostEqual(risk.beta[0], -0.5, delta=0.15)
        self.assertAlmostEqual(risk.beta[1], 1.5, delta=0.2)
        self.assertAlmostEqual(risk.beta[2], 0, delta=0.15)
        self.assertAlmostEqual(sum(map(risk, xs)) / len(xs), sum(ys) / len(ys), places=3)     # mean risk = share

    def test_a_constant_feature_does_no_harm(self):
        risk = cr.fit([[0, 1], [1, 1], [0, 1], [1, 1]], [0, 1, 1, 0])
        self.assertAlmostEqual(risk([0, 1]), 0.5)


class Auc(unittest.TestCase):
    def test_order_and_ties(self):
        self.assertEqual(cr.auc([1, 2, 3, 4], [0, 0, 1, 1]), 1)
        self.assertEqual(cr.auc([1, 1, 1, 1], [0, 1, 0, 1]), 0.5)
        self.assertEqual(cr.auc([1, 2, 3], [0, 1, 0]), 0.5)
        self.assertEqual(cr.auc([2, 2, 1], [1, 0, 0]), 0.75)


class Folds(unittest.TestCase):
    def test_a_genus_is_never_split(self):
        groups = [f'g{i % 23}' for i in range(200)]
        parts = cr.folds(groups)
        self.assertEqual(sorted(i for p in parts for i in p), list(range(200)))
        for g in set(groups):
            self.assertEqual(sum(any(groups[i] == g for i in p) for p in parts), 1)

    def test_every_pair_gets_a_risk_from_the_other_genera(self):
        rng = random.Random(2)
        xs = [[rng.random()] for _ in range(300)]
        ys = [int(x[0] > 0.5) for x in xs]
        out = cr.crossed(xs, ys, [f'g{i % 30}' for i in range(300)])
        self.assertGreater(cr.auc(out, ys), 0.99)


if __name__ == '__main__':
    unittest.main()
