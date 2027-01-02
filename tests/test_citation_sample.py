import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from vietherb_benchmark import citation_sample as cs
from vietherb_ontology.pipeline import IntegrityError

PAIRS = {k: {(f'10.1/{k}{i}', f'Croton {k}'): 'Q1' for i in range(20)} for k in cs.KINDS}
SIZES = {'other': 5, 'own': 8}


def labels(key, wrong, unclear=()):
    """The first `wrong[kind]` pairs of a kind are "không", the next `unclear[kind]` "không rõ"."""
    out, unclear = {}, dict(unclear)
    for kind in cs.KINDS:
        rows = [r for r in key if r['kind'] == kind]
        for i, r in enumerate(rows):
            out[r['doi'], r['plant']] = (cs.NO if i < wrong[kind] else
                                         cs.UNCLEAR if i < wrong[kind] + unclear.get(kind, 0) else cs.YES)
    return out


class DrawTests(unittest.TestCase):
    def test_sizes_and_kinds(self):
        key = cs.draw(PAIRS, SIZES, {})
        self.assertEqual({k: sum(r['kind'] == k for r in key) for k in cs.KINDS}, SIZES)
        self.assertEqual([r['item'] for r in key], [str(i) for i in range(1, 14)])
        self.assertEqual(key, cs.draw({k: dict(reversed(v.items())) for k, v in PAIRS.items()}, SIZES, {}))

    def test_a_pair_read_before_stays_in_the_sample_without_an_item(self):
        first = cs.draw(PAIRS, SIZES, {})
        seen = {(first[2]['doi'], first[2]['plant']): cs.NO}
        again = cs.draw(PAIRS, SIZES, seen)
        self.assertEqual([(r['doi'], r['kind']) for r in again], [(r['doi'], r['kind']) for r in first])
        self.assertEqual([r['item'] for r in again], ['1', '2', '', *map(str, range(3, 13))])

    def test_a_paper_with_two_items_is_one_pair_and_two_kinds_are_refused(self):
        lines = ['qid\torganism_name\treference\tdoi\tkind', 'Q1\tCroton tiglium\tQ8\t10.1/a\town', 'Q1\tCroton tiglium\tQ9\t10.1/a\town',
                 'Q1\tCroton tiglium\tQ7\t10.1/b\tnone']
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'pairs.tsv'
            path.write_text('\n'.join(lines), encoding='utf-8')
            self.assertEqual(cs.read_pairs(path), {'other': {}, 'own': {('10.1/a', 'Croton tiglium'): 'Q1'}})
            path.write_text('\n'.join([*lines, 'Q1\tCroton tiglium\tQ6\t10.1/a\tother']), encoding='utf-8')
            with self.assertRaises(IntegrityError):
                cs.read_pairs(path)


class ScoreTests(unittest.TestCase):
    def setUp(self):
        self.key = cs.draw(PAIRS, {'other': 10, 'own': 20}, {})

    def test_weighted_by_the_size_of_the_kinds(self):
        out = cs.score(self.key, labels(self.key, {'other': 8, 'own': 1}), {'other': 1000, 'own': 9000})['unclearLeftOut']
        self.assertEqual((out['other']['percent'], out['own']['percent']), (80.0, 5.0))
        self.assertEqual((out['other']['pairs'], out['own']['pairs']), (800, 450))
        self.assertEqual(out['together']['percent'], 12.5)      # 0.1 * 80 + 0.9 * 5
        low, high = out['together']['interval']
        self.assertTrue(low < 12.5 < high)

    def test_none_wrong_still_has_an_upper_bound(self):
        out = cs.score(self.key, labels(self.key, {'other': 10, 'own': 0}), {'other': 1000, 'own': 9000})['unclearLeftOut']
        self.assertEqual(out['own']['percent'], 0.0)
        self.assertGreater(out['own']['interval'][1], 10)
        self.assertGreater(out['together']['interval'][1], out['together']['percent'])

    def test_unclear_is_counted_three_ways(self):
        out = cs.score(self.key, labels(self.key, {'other': 6, 'own': 0}, {'other': 2}), {'other': 1000, 'own': 9000})
        self.assertEqual([(out[k]['other']['wrong'], out[k]['other']['of'])
                          for k in ('unclearLeftOut', 'unclearAsWrong', 'unclearAsRight')], [(6, 8), (8, 10), (6, 10)])
        self.assertEqual(out['labels']['other'], {cs.NO: 6, cs.YES: 2, cs.UNCLEAR: 2})

    def test_a_missing_or_unknown_label_is_refused(self):
        done = labels(self.key, {'other': 1, 'own': 1})
        with self.assertRaises(IntegrityError):
            cs.score(self.key, dict(list(done.items())[1:]), {'other': 1000, 'own': 9000})
        done[next(iter(done))] = 'maybe'
        with self.assertRaises(IntegrityError):
            cs.score(self.key, done, {'other': 1000, 'own': 9000})


if __name__ == '__main__':
    unittest.main()
