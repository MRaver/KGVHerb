import contextlib
import csv
import io
import itertools
import json
import tempfile
import unittest
from pathlib import Path

from vietherb_enrichment import book_sheet as bs
from vietherb_enrichment.pilot_pool import SHEET_COLUMNS, generated_digest
from vietherb_layer2 import adapters, build
from vietherb_layer2.model import Builder, verify_plan
from vietherb_ontology.pipeline import IntegrityError

# Invented book and annotations: nothing below is a real record.
BOOK = {'book_id': 'demo1', 'title': 'Sách giả', 'authors': 'Tác giả X', 'edition': 'Lần 2',
        'year': '2004', 'publisher': 'NXB Y', 'isbn': '', 'note': ''}
BOOK2 = {**BOOK, 'book_id': 'demo2', 'title': 'Sách giả 2', 'edition': '', 'year': '2012'}
QUOTAS = {'A': 2, 'B': 1}


def row(pool, rank, qid, name, **annotation):
    generated = {'pool': pool, 'rank': str(rank), 'qid': qid, 'organism_name': name,
                 'family': 'F', 'genus': name.split()[0], 'gbif_id': '1', 'vho_link': 'family',
                 'lotus_references': '9', 'lotus_structures': '9'}
    return {**dict.fromkeys(SHEET_COLUMNS, ''), **generated, **annotation}


def yes(names='Tên một', book='demo1', page='12', note=''):
    return {'in_book': 'y', 'vietnamese_names': names, 'book_id': book, 'page': page,
            'annotator_note': note}


def sheet(*annotations):
    taxa = [('A', 1, 'Q1', 'Aa bb'), ('A', 2, 'Q2', 'Cc dd'), ('A', 3, 'Q3', 'Ee ff'),
            ('A', 4, 'Q4', 'Gg hh'), ('B', 1, 'Q5', 'Ii jj'), ('B', 2, 'Q6', 'Kk ll')]
    return [row(*t, **a) for t, a in itertools.zip_longest(taxa, annotations, fillvalue={})]


DONE = (yes('Tên một; Tên hai'), {'in_book': 'n'}, yes('Tên ba', page='30-31'), {},
        yes('Tên một [demo1]; Tên bốn [demo2]', 'demo1; demo2', '40; 7', 'sách ghi tên khác'), {})


class TextTests(unittest.TestCase):
    def test_tone_key_ignores_tone_placement_only(self):
        for a, b in (('hoà', 'Hòa'), ('thuỷ  sinh', 'thủy sinh'), ('Khoẻ', 'khỏe')):
            self.assertEqual(bs.tone_key(a), bs.tone_key(b))
        for a, b in (('kỷ', 'kỉ'), ('thầu dầu', 'thâu dâu'), ('đu đủ', 'du dủ'), ('má', 'mà'),
                     ('bạc hà', 'bác hà'), ('sen', 'sên')):
            self.assertNotEqual(bs.tone_key(a), bs.tone_key(b))

    def test_decomposed_text_gives_the_same_key(self):
        import unicodedata
        self.assertEqual(bs.tone_key(unicodedata.normalize('NFD', 'thầu dầu')),
                         bs.tone_key('thầu dầu'))


class ReadTableTests(unittest.TestCase):
    def read(self, data):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'books.csv'
            path.write_bytes(data)
            return bs.read_table(path, bs.BOOK_COLUMNS)

    def text(self, sep=','):
        return '\r\n'.join([sep.join(bs.BOOK_COLUMNS), sep.join(BOOK.values())]) + '\r\n'

    def test_separators_that_excel_writes(self):
        for sep in ',;\t':
            self.assertEqual(self.read(b'\xef\xbb\xbf' + self.text(sep).encode('utf-8')), [BOOK])

    def test_refused_files(self):
        cases = {'cp1258': 'Sách giả'.encode('utf-16'),
                 'header': self.text().replace('title', 'tieu_de').encode('utf-8'),
                 'extra cell': (self.text().rstrip() + ',x\r\n').encode('utf-8'),
                 'missing cell': ','.join(bs.BOOK_COLUMNS).encode() + b'\r\nx,y\r\n'}
        for name, data in cases.items():
            with self.subTest(name), self.assertRaises(IntegrityError):
                self.read(data)


class RowTests(unittest.TestCase):
    def errors(self, *annotations, books=('demo1', 'demo2')):
        return bs.check_rows(sheet(*annotations), set(books), QUOTAS)

    def test_names_of_one_and_of_several_books(self):
        self.assertEqual(bs.row_names(yes(' Tên  một ;Tên hai; ')),
                         [('Tên một', 'demo1', '12'), ('Tên hai', 'demo1', '12')])
        self.assertEqual(bs.row_names(yes('Tên một [demo1]; Tên một [demo2]', 'demo1; demo2',
                                          '4; 7')),
                         [('Tên một', 'demo1', '4'), ('Tên một', 'demo2', '7')])

    def test_ambiguous_book_marks_are_refused(self):
        for a in (yes('Tên một', 'demo1; demo2', '4; 7'),           # which book?
                  yes('Tên một [demo1]', 'demo1; demo2', '4'),      # one page missing
                  yes('Tên một [demo3]', 'demo1; demo2', '4; 7'),
                  yes('Tên một; Tên một'), yes('[demo1]'), yes('Tên', 'demo1; demo1', '4; 7')):
            with self.subTest(a), self.assertRaises(ValueError):
                bs.row_names(a)

    def test_clean_rows(self):
        self.assertEqual(self.errors(*DONE), ([], []))
        self.assertEqual(self.errors({}), ([], []))

    def test_errors(self):
        cases = {
            'gap': (yes(), {}, yes()),
            'names without in_book': (dict(yes(), in_book=''),),
            'unknown mark': (dict(yes(), in_book='x'),),
            'n with a name': (dict(yes(), in_book='n'),),
            'no book': (yes(book=''),),
            'undeclared book': (yes(book='other'),),
            'no page': (yes(page=''),),
            'page turned into a date by Excel': (yes(page='13-Dec'),),
            'no name and no reason': (yes(names=''),),
        }
        for name, annotations in cases.items():
            with self.subTest(name):
                errors, _ = self.errors(*annotations)
                self.assertEqual(len(errors), 1, errors)
                self.assertTrue(errors[0].startswith(('A-1 ', 'Pool A')))

    def test_warnings_do_not_block(self):
        cases = {'undecided without note': {'in_book': '?'},
                 'book has no Vietnamese name': yes(names='', note='sách chỉ ghi tên Latin'),
                 'comma between names': yes('Tên một, Tên hai'),
                 'digit': yes('Tên 1'),
                 'same name twice but for tone placement': yes('Hoà; Hòa')}
        for name, annotation in cases.items():
            with self.subTest(name):
                errors, warnings = self.errors(annotation)
                self.assertEqual((errors, len(warnings)), ([], 1))

    def test_books(self):
        self.assertEqual(bs.check_books([BOOK, BOOK2]), [])
        for bad in ([BOOK, BOOK], [{**BOOK, 'book_id': 'Sách 1'}], [{**BOOK, 'year': '04'}],
                    [{**BOOK, 'authors': ''}]):
            self.assertEqual(len(bs.check_books(bad)), 1)

    def test_progress_and_selection_stop_at_the_quota(self):
        rows = sheet(*DONE)
        state = bs.progress(rows, QUOTAS)
        self.assertTrue(state['A']['finished'] and state['B']['finished'])
        self.assertEqual([r['qid'] for r in bs.select_pilot(rows, QUOTAS)], ['Q1', 'Q3', 'Q5'])
        state = bs.progress(sheet(yes()), QUOTAS)
        self.assertEqual((state['A']['next'], state['B']['next']), ('A-2 Cc dd', 'B-1 Ii jj'))
        no = {'in_book': 'n'}
        short = bs.progress(sheet(yes(), no, no, no, no, no), QUOTAS)  # pool used up below quota
        self.assertTrue(short['A']['finished'] and not short['A']['quotaReached'])

    def test_pool_b_makes_up_for_what_pool_a_lacks(self):
        no = {'in_book': 'n'}
        for a, b in (([yes()] * 48, 32), ([no] * 5 + [yes()] * 48 + [{}], 32), ([yes()] * 30 + [no], 50),
                     ([no], 80), ([yes()] * 47 + [{}], None), ([{}], None)):
            rows = [row('A', i, f'Q{i}', 'Aa bb', **x) for i, x in enumerate(a, start=1)]
            self.assertEqual(bs.quotas_of(rows), {'A': 48, 'B': b})
        state = bs.progress(sheet(yes(), {}, {}, {}, yes()))
        self.assertEqual((state['B']['quota'], state['B']['quotaReached'], state['B']['next']), (None, False, 'B-2 Kk ll'))

    def test_check_does_not_say_stop_in_pool_b_while_pool_a_is_unfinished(self):
        from unittest import mock
        out = io.StringIO()
        with mock.patch.object(bs, 'load', lambda: (sheet(yes(), {}, {}, {}, yes()), [], [], [])), \
                contextlib.redirect_stdout(out):
            self.assertEqual(bs.main(['check']), 0)
        self.assertIn('Pool B: đã ghi 1/2 dòng (y 1, n 0, ? 0); ghi xong pool A mới biết cần bao nhiêu dòng y; '
                      'ghi tiếp B-2', out.getvalue())


class FreezeTests(unittest.TestCase):
    """Uses the real quotas (48 + 32) on an invented sheet."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.annotation = self.root / 'data/annotation'
        self.annotation.mkdir(parents=True)
        self.sheet = self.annotation / 'sheet.csv'
        self.books = self.annotation / 'books.csv'
        self.rows = [row(pool, rank, f'Q{base + rank}', f'Aa b{pool.lower()}x', **yes(f'Tên {pool}'))
                     for pool, size, base in (('A', 49, 100), ('B', 32, 200))
                     for rank in range(1, size + 1)]
        self.rows[0] = row('A', 1, 'Q101', 'Aa bax', in_book='n')
        self.rows[1].update(yes('Tên hai [demo1]; Tên ba [demo2]', 'demo1; demo2', '4; 7',
                                'sách ghi tên khoa học khác'))
        self.write(self.rows)
        self.dump(self.books, bs.BOOK_COLUMNS, [BOOK, BOOK2, {**BOOK, 'book_id': 'unused'}])

    @staticmethod
    def dump(path, columns, rows, sep=','):
        with open(path, 'w', encoding='utf-8-sig', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=columns, delimiter=sep)
            w.writeheader()
            w.writerows(rows)

    def write(self, rows, sep=','):
        self.dump(self.sheet, SHEET_COLUMNS, rows, sep)
        self.sheet.with_suffix('.meta.json').write_text(
            json.dumps({'generatedColumnsSha256': generated_digest(self.rows)}), encoding='utf-8')

    def freeze(self, snapshot='book-names-20270101'):
        return bs.freeze(snapshot, self.sheet, self.books, self.root / 'data/manifests')

    def test_freeze_pins_bytes_and_pilot(self):
        m = self.freeze()
        self.assertEqual(len(m['pilotQids']), 80)
        self.assertNotIn('Q101', m['pilotQids'])
        self.assertEqual([b['book_id'] for b in m['books']], ['demo1', 'demo2'])
        path = self.root / 'data/manifests/book-names-20270101.json'
        self.assertNotIn(b'\r', path.read_bytes())
        manifest, pilot = bs.load_frozen(path, self.annotation)
        self.assertEqual([r['qid'] for r in pilot], manifest['pilotQids'])
        with self.assertRaises(IntegrityError):  # never overwritten
            self.freeze()
        self.books.write_bytes(self.books.read_bytes() + b'\r\n')
        with self.assertRaises(IntegrityError):  # the frozen bytes are gone
            bs.load_frozen(path, self.annotation)

    def test_freeze_records_the_quotas_when_pool_a_falls_short(self):
        self.rows[1] = row('A', 2, 'Q102', 'Aa bax', in_book='n')
        self.write(self.rows)
        m = self.freeze()       # 47 of pool A, then all 32 rows of pool B: one too few
        self.assertEqual((m['quotas'], len(m['pilotQids'])), ({'A': 48, 'B': 33}, 79))
        self.assertIn('so that both give 80', m['quotaRule'])
        _, pilot = bs.load_frozen(self.root / 'data/manifests/book-names-20270101.json', self.annotation)
        self.assertEqual(len(pilot), 79)

    def test_freeze_is_refused_while_unfinished_wrong_or_tampered(self):
        blank = dict.fromkeys(('in_book', 'vietnamese_names', 'book_id', 'page',
                               'annotator_note'), '')
        unfinished = [*self.rows[:-1], {**self.rows[-1], **blank}]
        wrong = [*self.rows[:-1], {**self.rows[-1], 'page': ''}]
        reordered = [self.rows[1], self.rows[0], *self.rows[2:]]
        renamed = [*self.rows[:-1], {**self.rows[-1], 'organism_name': 'Zz zz'}]
        for name, rows in (('unfinished', unfinished), ('wrong', wrong),
                           ('reordered', reordered), ('renamed', renamed)):
            with self.subTest(name):
                self.write(rows)
                with self.assertRaises(IntegrityError):
                    self.freeze()
        self.write(self.rows, sep=';')  # re-saved by Excel with another separator: fine
        self.freeze()
        with self.assertRaises(IntegrityError):
            self.freeze('sheet-1')

    def test_frozen_sheet_becomes_layer2_records(self):
        self.freeze()
        qids, books, source = build.select_pilot(None, 'book-names-20270101', self.root)
        self.assertEqual((len(qids), source), (80, 'book-names-20270101'))
        b = Builder()
        stats = adapters.book_names(b, *books)
        self.assertEqual(stats, {'taxa': 80, 'entries': 81, 'entriesWithoutName': 0, 'names': 81})
        plan = verify_plan(b.build())
        self.assertEqual({s['artifact'] for s in plan.sources}, {'book:demo1', 'book:demo2'})
        self.assertEqual({(e['evidenceType'], e['status']) for e in plan.evidences},
                         {('reference-book', 'annotator-attested')})
        entity = {e['key']: e for e in plan.entities}
        by_key = {a['key']: a for a in plan.assertions}

        def facts(type_, qid):
            return [(entity[by_key[e['assertionKey']]['subjectKey']]['id'],
                     entity[by_key[e['assertionKey']]['objectKey']]['id'], e['locator'])
                    for e in plan.evidences if e['locator']['qid'] == qid
                    and by_key[e['assertionKey']]['type'] == type_]
        names = {(s, o, loc['page']) for s, o, loc in facts('HAS_VERNACULAR_NAME', 'Q102')}
        self.assertEqual(names, {('book:demo1/Q102', 'vi:Tên hai', '4'),
                                 ('book:demo2/Q102', 'vi:Tên ba', '7')})
        same = facts('SAME_TAXON_AS', 'Q102')
        self.assertEqual({(s, o) for s, o, _ in same},
                         {('book:demo1/Q102', 'wikidata:Q102'),
                          ('book:demo2/Q102', 'wikidata:Q102')})
        self.assertEqual({loc['annotatorNote'] for _, _, loc in same},
                         {'sách ghi tên khoa học khác'})
        # No scientific name is claimed for the entry as printed in the book.
        self.assertFalse(any('scientificName' in e for e in plan.entities
                             if e['id'].startswith('book:')))

    def test_without_a_snapshot_every_row_is_provisional_pilot(self):
        qids, books, source = build.select_pilot(self.sheet)
        self.assertEqual((len(qids), books, source), (81, None, 'sheet.csv'))


class CompareTests(unittest.TestCase):
    def test_counts(self):
        pilot = bs.select_pilot(sheet(*DONE), QUOTAS)
        wikidata = [
            {'qid': 'Q1', 'category': 'vietnameseCandidate', 'value': 'tên một (cây)'},
            {'qid': 'Q1', 'category': 'vietnameseCandidate', 'value': 'Tên lạ'},
            {'qid': 'Q3', 'category': 'vietnameseCandidate', 'value': 'Tên khác'},
            {'qid': 'Q5', 'category': 'asciiReview', 'value': 'Tên bốn'},
            {'qid': 'Q5', 'category': 'scientificName', 'value': 'Ii jj'},
            {'qid': 'Q2', 'category': 'vietnameseCandidate', 'value': 'ngoài pilot'}]
        r = bs.compare(pilot, wikidata)
        self.assertEqual((r['taxa'], r['taxaWithBookName'], r['taxaWithCandidate']), (3, 3, 2))
        self.assertEqual((r['bookNames'], r['candidateNames'], r['sharedNames']), (5, 3, 1))
        self.assertEqual((r['taxaWithSharedName'], r['taxaWithCandidateButNoneShared']), (1, 1))
        self.assertEqual(r['asciiReviewNamesInBook'], 1)
        self.assertAlmostEqual(r['candidatePrecisionAgainstBook'], 1 / 3)
        self.assertAlmostEqual(r['candidateRecallOfBook'], 1 / 5)


class RepositorySheetTests(unittest.TestCase):
    def test_generated_columns_of_the_working_sheet_are_untouched(self):
        """Holds before, during and after annotation."""
        rows = bs.read_table(bs.SHEET, SHEET_COLUMNS)
        meta = json.loads(bs.SHEET.with_suffix('.meta.json').read_text(encoding='utf-8'))
        self.assertEqual(generated_digest(rows), meta['generatedColumnsSha256'])

    def test_compare_needs_a_frozen_snapshot(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(bs.main(['compare', '--snapshot', 'book-names-19000101']), 2)
        self.assertIn('book-names-19000101', err.getvalue())


if __name__ == '__main__':
    unittest.main()
