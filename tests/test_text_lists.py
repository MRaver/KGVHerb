"""Papers read for every compound they report in a plant: the choice, the sheet, the questions, the score."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from test_evaluate import names
from test_graph_questions import CROTIN, Q1, QUERCETIN, RUTIN
from vietherb_benchmark import evaluate as ev
from vietherb_benchmark import text_lists as tl
from vietherb_benchmark.label_page import read, write
from vietherb_ontology.pipeline import IntegrityError

TEXT = ('Rutin and more', 'From Croton tiglium: beta-Crotin, quercetin (standard) and tiglane A.')
FOUND = {QUERCETIN[:14]: 'Quercetin', RUTIN[:14]: 'Rutin', CROTIN[:14]: 'beta-Crotin'}
POOL = SimpleNamespace(texts={'10.1/a': TEXT}, asked=lambda text: FOUND, name={Q1: 'Croton tiglium'}, twins={Q1: 'group'},
                       other_names=lambda plant, doi: '')


class DrawTests(unittest.TestCase):
    def test_a_plant_and_a_paper_do_not_fill_the_list(self):
        places = [('p1', f'd{i}') for i in range(9)] + [('p2', 'd0'), ('p2', 'd20'), ('p3', 'd30')]
        got = tl.draw(places, size=5)
        self.assertEqual(got, tl.draw(places[::-1], size=5))
        self.assertEqual(sorted(p for p, _ in got), ['p1', 'p1', 'p2', 'p2', 'p3'])
        self.assertEqual(len({d for _, d in got}), 5)
        with self.assertRaisesRegex(IntegrityError, 'Only 5 of 6'):
            tl.draw(places, size=6)


class SheetTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name, 'v3.csv')
        sheet, self.key = tl.make(POOL, [(Q1, '10.1/a')], {(Q1, '10.1/a'): {RUTIN[:14], CROTIN[:14]}}, {'10.1/a': 'wikidata:Q7'})
        write(self.path, sheet, tl.SHEET)

    def read_all(self, more='tiglane A\n\n tiglane  A \nTiglane B', **labels):
        return tl.save(self.path, {'item': '1', 'more': more, 'note': '', 'checked': True,
                                   'labels': labels or {'Rutin': 'có', 'beta-Crotin': 'không rõ', 'Quercetin': 'không'}})

    def test_the_names_stand_in_the_order_of_the_text_and_the_records_are_not_shown(self):
        [row] = read(self.path)
        self.assertEqual(json.loads(row['named']), ['Rutin', 'beta-Crotin', 'Quercetin'])
        self.assertNotIn(RUTIN[:14], self.path.read_text(encoding='utf-8-sig'))
        self.assertEqual(json.loads(self.key[0]['recorded']), sorted([RUTIN[:14], CROTIN[:14]]))

    def test_a_paper_is_finished_when_every_name_and_the_rest_are_done(self):
        self.assertEqual(self.read_all(Rutin='có'), {'finished': False})
        self.assertEqual(self.read_all(), {'finished': True})
        [row] = read(self.path)
        self.assertEqual((row['more'], row['checked']), ('tiglane A\nTiglane B', 'x'))
        [copy] = read(self.path.parent / 'chi-nhan' / 'v3.csv')
        self.assertNotIn('abstract', copy)
        self.assertEqual(copy['labels'], row['labels'])

    def test_an_odd_compound_or_label_is_not_written(self):
        before = self.path.read_bytes()
        for labels in ({'Morphine': 'có'}, {'Rutin': 'yes'}):
            with self.assertRaises(ValueError):
                self.read_all(**labels)
        self.assertEqual(self.path.read_bytes(), before)

    def test_only_a_finished_sheet_gives_questions(self):
        with self.assertRaisesRegex(IntegrityError, '1 papers are not finished'):
            tl.as_questions(read(self.path), self.key)
        self.read_all('', Rutin='không', Quercetin='không', **{'beta-Crotin': 'không rõ'})
        self.assertEqual(tl.as_questions(read(self.path), self.key), [])

    def test_a_question_is_scored_by_what_the_reader_found(self):
        self.read_all()
        [q] = tl.as_questions(read(self.path), self.key)
        self.assertEqual((q['gold'], q['ignore'], q['subject']), ([RUTIN[:14], 'tiglane A', 'Tiglane B'], [CROTIN[:14]], 'group'))
        def score(answer, **more):
            return ev.score_one(q, {'id': q['id'], 'answer': answer, **more}, names())
        got = score(['Rutin', 'Tiglane-A', 'tiglane b', 'beta-crotin'], citations={'Rutin': ['10.1/A'], 'Tiglane-A': ['10.1/a']})
        self.assertEqual((got['f1'], got['unknown'], got['outcome'], got['citationPrecision']), (1, 0, 'correct', 1))
        got = score(['Rutin', 'Quercetin', 'Morphine'])
        self.assertEqual((got['precision'], got['recall'], got['unknown']), (1 / 3, 1 / 3, 1))
        self.assertEqual(score(['beta-crotin'])['f1'], 0)


if __name__ == '__main__':
    unittest.main()
