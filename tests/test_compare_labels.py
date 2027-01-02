import tempfile
import unittest
from pathlib import Path

from vietherb_graphrag.compare_labels import compare, read_sheet

SHEET = '''\ufeffitem,compound,plant,plant_in_text,doi,title,abstract,answer,note
1,A,P,P,10.1/a,t,x,có,
2,B,P,P,10.1/b,t,x,không,"two
lines"
3,C,P,P,10.1/c,t,x,không rõ,
4,D,P,P,10.1/d,t,x,,
5,E,P,P,10.1/e,t,x,có,
'''


class CompareLabels(unittest.TestCase):
    def setUp(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'sheet.csv'
            path.write_text(SHEET, encoding='utf-8')
            self.labels, self.left = read_sheet(path, skip=(1,))

    def test_only_clear_labels_are_compared(self):
        self.assertEqual(self.labels, {'T-002': ('10.1/b', False), 'T-005': ('10.1/e', True)})
        self.assertEqual(self.left, {'skipped': 1, 'không rõ': 1, 'not answered': 1})

    def test_the_paper_counts_not_the_answer(self):
        answers = [{'id': 'T-001', 'answer': None},
                   {'id': 'T-002', 'answer': True, 'citations': {'yes': ['10.1/z']}},      # yes, by another paper
                   {'id': 'T-005', 'answer': True, 'citations': {'yes': ['10.1/z', '10.1/e']}}]
        self.assertEqual(compare(self.labels, answers), {'T-002': (False, False), 'T-005': (True, True)})

    def test_an_unreadable_reply_agrees_with_nothing(self):
        found = compare(self.labels, [{'id': 'T-002', 'answer': None, 'unreadable': True},
                                      {'id': 'T-005', 'answer': None}])
        self.assertEqual(found, {'T-002': (False, None), 'T-005': (True, False)})


if __name__ == '__main__':
    unittest.main()
