"""The page for typing names from a book: what it writes and what it says about a line."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import test_book_sheet
from test_book_sheet import BOOK, sheet, yes
from vietherb_benchmark.label_page import read
from vietherb_enrichment import book_page
from vietherb_enrichment import book_sheet as bs
from vietherb_enrichment.pilot_pool import SHEET_COLUMNS, generated_digest


class BookPageTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path, self.books = Path(folder.name, 'sheet.csv'), Path(folder.name, 'books.csv')
        test_book_sheet.FreezeTests.dump(self.path, SHEET_COLUMNS, sheet())
        test_book_sheet.FreezeTests.dump(self.books, bs.BOOK_COLUMNS, [])
        self.store = book_page.Store(self.path, self.books, {'Q1': ['Xx yy']})

    def type(self, qid='Q1', book='demo1', **typed):
        return self.store.save({'qid': qid, **dict.fromkeys(book_page.TYPED, ''), 'book_id': book, **typed})

    def test_a_line_is_written_with_the_book_at_hand(self):
        self.store.save({'book': BOOK})
        got = self.type(in_book='y', vietnamese_names=' Tên  một; Tên hai ', page='12')
        self.assertEqual(got, {'book_id': 'demo1', 'errors': [], 'warnings': []})
        rows = read(self.path)
        self.assertEqual(rows[0], {**sheet()[0], **yes('Tên một; Tên hai')})
        self.assertEqual(rows[1:], sheet()[1:])
        self.assertEqual(generated_digest(rows), generated_digest(sheet()))
        self.assertEqual(self.type(in_book='y', vietnamese_names='Tên', page='3', book='demo2')['book_id'], 'demo1')
        self.assertEqual(self.type(in_book='n')['book_id'], '')

    def test_the_page_number_may_come_before_the_answer(self):
        got = self.type(page='12')
        self.assertEqual(len(got['errors']), 1)
        self.assertEqual(read(self.path)[0]['page'], '12')

    def test_what_is_wrong_with_a_line_is_said_without_its_name(self):
        self.store.save({'book': BOOK})
        self.assertEqual(self.type(in_book='y', vietnamese_names='Tên', book='x')['errors'],
                         ['book_id "x" chưa khai trong books.csv'])
        self.assertTrue(self.type(in_book='y', vietnamese_names='Tên')['errors'] == ['thiếu số trang (page)'])
        self.assertEqual(len(self.type(in_book='?')['warnings']), 1)

    def test_nothing_is_written_for_an_unknown_mark_or_species(self):
        before = self.path.read_bytes()
        for given in ({'in_book': 'x'}, {'qid': 'Q9'}):
            with self.assertRaises(ValueError):
                self.type(**given)
        self.assertEqual(self.path.read_bytes(), before)

    def test_books_are_added_corrected_and_checked(self):
        self.store.save({'book': BOOK})
        self.store.save({'book': {**BOOK, 'book_id': 'demo2'}})
        got = self.store.save({'book': {**BOOK, 'year': ' 2005 '}})
        self.assertEqual([(b['book_id'], b['year']) for b in got['books']], [('demo1', '2005'), ('demo2', '2004')])
        self.assertEqual(bs.read_table(self.books, bs.BOOK_COLUMNS), got['books'])
        with self.assertRaises(ValueError) as caught:
            self.store.save({'book': {**BOOK, 'year': '05'}})
        self.assertEqual(str(caught.exception), 'year phải là năm 4 chữ số')

    def test_only_scientific_names_are_shown_next_to_a_species(self):
        rows = self.store.show()['rows']
        self.assertEqual((rows[0]['other'], rows[1]['other']), (['Xx yy'], []))
        names = book_page.other_names()
        self.assertTrue(all(n.isascii() or '×' in n or 'ë' in n for names_ in names.values() for n in names_), 'a name with diacritics')
        self.assertNotIn('Euphorbia hirta', names['Q36177'])


if __name__ == '__main__':
    unittest.main()
