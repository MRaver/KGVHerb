import math
import unittest

from vietherb_benchmark.bm25 import Bm25, words

TEXTS = {'a': 'rutin in croton', 'b': 'rutin rutin and quercetin of euphorbia peplus', 'c': 'croton oil'}


class Bm25Tests(unittest.TestCase):
    def test_words(self):
        self.assertEqual(words('β-Amyrin, chất nào (2)?'), ['beta', 'amyrin', 'chất', 'nào', '2'])

    def test_scores_follow_the_formula(self):
        # rutin: n = 2 of N = 3 texts; lengths 3, 7, 2, mean 4; k1 = 1.2, b = 0.75
        idf = math.log(1 + (3 - 2 + 0.5) / (2 + 0.5))
        a = idf * 1 * 2.2 / (1 + 1.2 * (0.25 + 0.75 * 3 / 4))
        b = idf * 2 * 2.2 / (2 + 1.2 * (0.25 + 0.75 * 7 / 4))
        found = Bm25(TEXTS).search('Rutin?')
        self.assertEqual([d for d, _ in found], ['b', 'a'])
        self.assertAlmostEqual(found[0][1], b)
        self.assertAlmostEqual(found[1][1], a)

    def test_the_text_with_both_words_comes_first(self):
        found = Bm25(TEXTS).search('rutin trong cây croton', k=2)
        self.assertEqual([d for d, _ in found], ['a', 'c'])
        self.assertEqual(Bm25(TEXTS).search('aspirin'), [])

    def test_ties_and_empty_collections(self):
        self.assertEqual([d for d, _ in Bm25({'y': 'rutin', 'x': 'rutin'}).search('rutin')], ['x', 'y'])
        self.assertEqual(Bm25({}).search('rutin'), [])
        self.assertEqual(Bm25({'x': ''}).search('rutin'), [])


if __name__ == '__main__':
    unittest.main()
