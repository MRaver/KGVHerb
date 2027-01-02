"""Type the names from a book into the browser, one line per species.

python -m vietherb_enrichment.book_page

Works without internet: it serves one page on this computer only (127.0.0.1) and writes every
change to the sheet and to books.csv at once. Only the annotation columns change. What it says
about a line comes from book_sheet.check_rows. No Vietnamese name from another source is shown.
"""
import argparse
import csv
import webbrowser
from http.server import HTTPServer
from pathlib import Path

from vietherb_benchmark.label_page import handler, read, write

from . import book_sheet as bs
from .pilot_pool import SHEET_COLUMNS

PAGE = Path(__file__).with_name('book_page.html')
SYNONYMS = bs.ROOT / 'data/annotation/pilot-synonyms-20261228.tsv'
TYPED = ('in_book', 'vietnamese_names', 'page', 'annotator_note')


def other_names(path=SYNONYMS):
    """{QID: other scientific names without authors}: an older book may use one of them."""
    with open(path, encoding='utf-8-sig', newline='') as fh:
        return {r['qid']: sorted({' '.join(n.split()[:2]) for n in r['other_names'].split('; ') if n}
                                 - {r['organism_name']}) for r in csv.DictReader(fh, delimiter='\t')}


def remarks(row, books):
    errors, warnings = bs.check_rows([row], {b['book_id'] for b in books})
    start = f"{row['pool']}-{row['rank']} {row['organism_name']}: "
    return {'errors': [m.removeprefix(start) for m in errors], 'warnings': [m.removeprefix(start) for m in warnings]}


class Store:
    def __init__(self, sheet=bs.SHEET, books=bs.BOOKS, names=None):
        self.sheet, self.books, self.names = sheet, books, names or {}

    def show(self):
        books = read(self.books)
        return {'books': books, 'rows': [{**r, 'other': self.names.get(r['qid'], []), **remarks(r, books)}
                                         for r in read(self.sheet)]}

    def save(self, given):
        return self.save_book(given['book']) if 'book' in given else self.save_row(given)

    def save_book(self, book):
        """Add a book, or correct one with the same book_id."""
        book = {c: str(book.get(c, '')).strip() for c in bs.BOOK_COLUMNS}
        if errors := bs.check_books([book]):
            raise ValueError('; '.join(e.removeprefix('books.csv dòng 2: ') for e in errors))
        rows = read(self.books)
        if book['book_id'] in [b['book_id'] for b in rows]:
            rows = [book if b['book_id'] == book['book_id'] else b for b in rows]
        else:
            rows.append(book)
        write(self.books, rows, bs.BOOK_COLUMNS)
        return self.show()

    def save_row(self, given):
        rows = read(self.sheet)
        [row] = [r for r in rows if r['qid'] == given['qid']]
        row.update({c: ' '.join(given[c].split()) for c in TYPED})
        if row['in_book'] not in ('', 'y', 'n', '?'):
            raise ValueError('in_book phải là y, n hoặc ?')
        known = {b['book_id'] for b in read(self.books)}
        if row['in_book'] == 'y':       # the book at hand; a line that already names its book keeps it
            named = {b.strip() for b in row['book_id'].split(';')}
            row['book_id'] = row['book_id'] if named <= known else given['book_id']
        else:
            row['book_id'] = ''
        write(self.sheet, rows, SHEET_COLUMNS)
        return {'book_id': row['book_id'], **remarks(row, read(self.books))}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--port', type=int, default=8766)
    ap.add_argument('--no-browser', action='store_true')
    args = ap.parse_args(argv)
    store = Store(names=other_names())
    with HTTPServer(('127.0.0.1', args.port), handler(args.port, PAGE, store.show, store.save)) as server:
        done = bs.progress(read(bs.SHEET))
        print(f"Đã ghi {done['annotated']}/{done['rows']} loài. Mở http://127.0.0.1:{args.port} . "
              'Giữ cửa sổ này mở trong lúc ghi.', flush=True)
        if not args.no_browser:
            webbrowser.open(f'http://127.0.0.1:{args.port}')
        server.serve_forever()


if __name__ == '__main__':
    main()
