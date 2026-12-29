"""The page for rewriting the template questions: what a question must keep, and what is written."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from vietherb_benchmark import question_page as qp
from vietherb_benchmark.label_page import read, write
from vietherb_ontology.pipeline import IntegrityError

LABELS = {'t': 'Zea mays', 'c': '(+-)-Rutin', 'p': '10.1/A', 'k': 'Flavonols'}
QUESTIONS = [
    {'id': 'G1b-001', 'type': 'G1b', 'question': 'Nhóm Flavonols trong cây Zea mays?', 'asksFor': 'compounds',
     'parameters': {'taxon': 't', 'class': 'k'}, 'gold': ['x', 'y']},
    {'id': 'G5-001', 'type': 'G5', 'question': 'Bao nhiêu chất nhóm Flavonols trong cây Zea mays?', 'asksFor': 'number',
     'parameters': {'taxon': 't', 'class': 'k'}, 'gold': 7},
    {'id': 'G6-001', 'type': 'G6', 'question': 'Chất (+-)-Rutin trong cây Zea mays, còn chất nào khác?', 'asksFor': 'compounds',
     'parameters': {'taxon': 't', 'compound': 'c'}, 'gold': ['x']},
]


class QuestionPageTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name, 'g.csv')
        self.rows = qp.make_rows(QUESTIONS, SimpleNamespace(label=LABELS.get))
        write(self.path, self.rows, qp.COLUMNS)

    def type(self, id_, question, note=''):
        return qp.save(self.path, {'id': id_, 'question': question, 'note': note})

    def test_the_sheet_holds_the_names_and_not_the_answer(self):
        self.assertEqual([json.loads(r['names']) for r in self.rows], [['Zea mays'], ['Zea mays'], ['Zea mays', '(+-)-Rutin']])
        self.assertEqual([json.loads(r['groups']) for r in self.rows], [['Flavonols'], ['Flavonols'], []])
        self.assertEqual([r['size'] for r in self.rows], [2, 1, 1])
        self.assertNotIn('7', self.path.read_text(encoding='utf-8-sig'))

    def test_only_the_question_and_the_note_are_written(self):
        before = read(self.path)
        self.assertEqual(self.type('G6-001', ' Bài nào thấy  (+-)-rutin ở\nzea mays, còn thấy gì nữa? ', ' x '), {'errors': [], 'warnings': []})
        after = read(self.path)
        self.assertEqual(after[2], {**before[2], 'question': 'Bài nào thấy (+-)-rutin ở zea mays, còn thấy gì nữa?', 'note': 'x'})
        self.assertEqual(after[:2], before[:2])

    def test_a_lost_name_is_an_error_and_a_lost_group_a_warning(self):
        got = self.type('G1b-001', 'Zea có flavonol nào?')
        self.assertEqual((len(got['errors']), len(got['warnings'])), (1, 1))
        self.assertIn('Zea mays', got['errors'][0])
        got = self.type('G1b-001', 'Zea mays có flavonol nào?')
        self.assertEqual((len(got['errors']), len(got['warnings'])), (0, 1))

    def test_the_template_itself_is_not_a_new_question(self):
        self.assertEqual(self.type('G1b-001', QUESTIONS[0]['question'].upper())['errors'], ['vẫn là câu mẫu'])
        self.assertEqual(self.type('G1b-001', ''), {'errors': [], 'warnings': []})

    def test_many_questions_of_one_pattern_are_pointed_out(self):
        rows = [{**self.rows[0], 'id': f'G1b-{i:03}', 'names': json.dumps([name]), 'question': ''}
                for i, name in enumerate(('Zea mays', 'Morus alba', 'Zea', 'Salvia plebeia', 'Croton'))]
        write(self.path, rows, qp.COLUMNS)
        got = [self.type(r['id'], f'Trong {json.loads(r["names"])[0]} có Flavonols nào?') for r in rows]
        self.assertEqual([len(g['warnings']) for g in got], [0, 0, 0, 1, 1])
        self.assertIn('cùng khuôn với 3 câu khác (G1b-000, G1b-001, G1b-002', got[3]['warnings'][0])
        self.assertEqual(self.type('G1b-004', 'Croton chứa Flavonols gì vậy?'), {'errors': [], 'warnings': []})
        self.assertTrue(all(map(qp.finished, read(self.path))))     # a warning does not stop anybody

    def test_nothing_is_written_for_an_unknown_question(self):
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            self.type('G9-001', 'Zea mays?')
        self.assertEqual(self.path.read_bytes(), before)

    def test_the_questions_get_their_new_wording_when_all_are_done(self):
        self.type('G1b-001', 'Zea mays có flavonol nào?')
        self.type('G5-001', 'Đếm giúp flavonols ở Zea mays')
        with self.assertRaisesRegex(IntegrityError, '1 questions are not finished: G6-001'):
            qp.apply(QUESTIONS, read(self.path))
        self.type('G6-001', 'Bài thấy (+-)-Rutin ở Zea mays còn thấy gì?')
        got = qp.apply(QUESTIONS, read(self.path))
        self.assertEqual(got[1], {**QUESTIONS[1], 'question': 'Đếm giúp flavonols ở Zea mays', 'template': QUESTIONS[1]['question']})
        with self.assertRaisesRegex(IntegrityError, 'other questions'):
            qp.apply(QUESTIONS[::-1], read(self.path))


if __name__ == '__main__':
    unittest.main()
