"""Check, freeze and compare the blind book-name annotation (P2c-2).

check   : validate books.csv and the sheet, show progress per pool and what to
          do next. Read-only; run it as often as wanted while annotating.
freeze  : once both pools reached their stopping point and nothing is wrong,
          write an immutable manifest pinning the bytes of both files and the
          pilot selection. Layer 2 reads book names only through it.
compare : only after freeze: how the Wikidata candidates relate to the book
          names of the pilot taxa. Refused before, so that nobody sees
          Wikidata names while annotating.

Messages of `check` are in Vietnamese because the annotator reads them.
See docs/annotation/BOOK_NAMES_GUIDE.md for the annotation rules.
"""
import argparse
import collections
import csv
import io
import json
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from vietherb_ontology.pipeline import IntegrityError

from .acquire import _hashes
from .pilot_pool import SHEET_COLUMNS, generated_digest

ROOT = Path(__file__).resolve().parents[2]
SHEET = ROOT / 'data/annotation/book-names-sheet-v2.csv'
BOOKS = ROOT / 'data/annotation/books.csv'
BOOK_COLUMNS = ('book_id', 'title', 'authors', 'edition', 'year', 'publisher', 'isbn', 'note')
QUOTAS = {'A': 48, 'B': 32}
BOOK_ID = re.compile(r'[a-z0-9][a-z0-9-]*')
PAGE = re.compile(r'\d{1,4}([-–]\d{1,4})?(, ?\d{1,4}([-–]\d{1,4})?)*')
_TAG = re.compile(r'^(.*?)\s*\[([^\[\]]*)\]$')
_TONES = '\u0300\u0301\u0303\u0309\u0323'  # grave, acute, tilde, hook above, dot below


def tone_key(text):
    """Comparison key: NFC, case-folded, and blind to where a syllable carries its
    tone mark, so that 'hoà' == 'hòa' and 'thuỷ' == 'thủy'. Vowel quality marks
    (â, ê, ô, ơ, ư, ă) and đ stay distinct. Not a spelling normalizer: 'kỉ' and
    'kỷ' still differ."""
    out = []
    for syllable in unicodedata.normalize('NFC', text).casefold().split():
        chars = unicodedata.normalize('NFD', syllable)
        base = ''.join(c for c in chars if c not in _TONES)
        tones = sorted(f'{ord(c):x}' for c in chars if c in _TONES)
        out.append('/'.join([unicodedata.normalize('NFC', base), *tones]))
    return ' '.join(out)


def _decode(path):
    try:
        return Path(path).read_bytes().decode('utf-8-sig')
    except UnicodeDecodeError as exc:
        raise IntegrityError(f'{Path(path).name}: không phải UTF-8. Trong Excel, chọn Save As > '
                             '"CSV UTF-8 (Comma delimited)" rồi lưu lại.') from exc


def read_table(path, columns):
    """Rows with stripped values. Excel with a Vietnamese locale saves ';' or tab
    separated files under the .csv name, so the separator is taken from the header."""
    text = _decode(path)
    header = text.split('\n', 1)[0]
    delimiter = max(',;\t', key=header.count)
    reader = csv.DictReader(io.StringIO(text, newline=''), delimiter=delimiter)
    if tuple(h.strip() for h in reader.fieldnames or ()) != tuple(columns):
        raise IntegrityError(f'{Path(path).name}: tên hoặc thứ tự cột đã bị đổi')
    reader.fieldnames = list(columns)
    rows = []
    for row in reader:
        if None in row or None in row.values():
            raise IntegrityError(f'{Path(path).name}: dòng {reader.line_num} thừa hoặc thiếu ô')
        rows.append({k: unicodedata.normalize('NFC', v).strip() for k, v in row.items()})
    return rows


def check_books(books):
    errors, ids = [], set()
    for n, b in enumerate(books, start=2):
        where = f'books.csv dòng {n}'
        if not BOOK_ID.fullmatch(b['book_id']):
            errors.append(f'{where}: book_id chỉ gồm chữ thường không dấu, số và dấu "-"')
        if b['book_id'] in ids:
            errors.append(f'{where}: book_id "{b["book_id"]}" bị trùng')
        ids.add(b['book_id'])
        for field in ('title', 'authors', 'publisher'):
            if not b[field]:
                errors.append(f'{where}: thiếu {field}')
        if not re.fullmatch(r'(1[89]|20)\d\d', b['year']):
            errors.append(f'{where}: year phải là năm 4 chữ số')
    return errors


def row_names(row):
    """[(name, book_id, page)] of an in_book=y row.

    One book: 'Thầu dầu; Đu đủ tía', book_id 'dtl2004', page '123'.
    Several : every name carries its book, 'Thầu dầu [dtl2004]; Thầu dầu [vvc2012]',
              and book_id / page list the books and pages in the same order,
              'dtl2004; vvc2012' and '123; 456'. Raises ValueError with a message."""
    books = [b.strip() for b in row['book_id'].split(';')]
    pages = [p.strip() for p in row['page'].split(';')]
    if len(set(books)) != len(books):
        raise ValueError('book_id bị lặp')
    if len(books) != len(pages):
        raise ValueError(f'có {len(books)} sách nhưng {len(pages)} số trang')
    page_of = dict(zip(books, pages))
    out, seen = [], set()
    for part in row['vietnamese_names'].split(';'):
        part = ' '.join(part.split())
        if not part:
            continue
        tagged = _TAG.match(part)
        name, book = (tagged.group(1), tagged.group(2).strip()) if tagged else (part, None)
        if book is None:
            if len(books) > 1:
                raise ValueError(f'dùng nhiều sách nên tên "{part}" phải kèm [book_id]')
            book = books[0]
        if book not in page_of:
            raise ValueError(f'tên "{name}" ghi sách [{book}] không có ở cột book_id')
        if not name:
            raise ValueError('có tên rỗng')
        if (name, book) in seen:
            raise ValueError(f'tên "{name}" bị lặp trong cùng một sách')
        seen.add((name, book))
        out.append((name, book, page_of[book]))
    return out


def check_rows(rows, book_ids, quotas=QUOTAS):
    """(errors, warnings) for the annotation columns; errors block freeze."""
    errors, warnings = [], []
    order = {p: [r for r in rows if r['pool'] == p] for p in quotas}
    for pool, pool_rows in order.items():
        filled = [bool(r['in_book']) for r in pool_rows]
        last = max((i for i, f in enumerate(filled) if f), default=-1)
        gaps = [pool_rows[i]['rank'] for i in range(last) if not filled[i]]
        if gaps:
            errors.append(f'Pool {pool}: bỏ trống rank {", ".join(gaps[:10])}'
                          f'{"…" if len(gaps) > 10 else ""} trong khi đã ghi tới rank '
                          f'{pool_rows[last]["rank"]}. Phải đi đúng thứ tự.')
    for r in rows:
        where = f'{r["pool"]}-{r["rank"]} {r["organism_name"]}'
        extra = [c for c in ('vietnamese_names', 'book_id', 'page') if r[c]]
        mark = r['in_book']
        if not mark:
            if extra or r['annotator_note']:
                errors.append(f'{where}: đã ghi {", ".join(extra) or "annotator_note"} '
                              'nhưng in_book trống')
        elif mark not in ('y', 'n', '?'):
            errors.append(f'{where}: in_book phải là y, n hoặc ? (đang là "{mark}")')
        elif mark == 'n':
            if r['vietnamese_names'] or r['page']:
                errors.append(f'{where}: in_book = n thì không ghi tên hay số trang')
        elif mark == '?':
            if not r['annotator_note']:
                warnings.append(f'{where}: in_book = ? nên có annotator_note giải thích')
        else:
            unknown = [b for b in (x.strip() for x in r['book_id'].split(';'))
                       if b not in book_ids]
            if unknown:
                errors.append(f'{where}: book_id "{"; ".join(unknown)}" chưa khai trong books.csv'
                              if any(unknown) else f'{where}: thiếu book_id')
                continue
            bad = [p.strip() for p in r['page'].split(';') if not PAGE.fullmatch(p.strip())]
            if bad:
                errors.append(f'{where}: page "{bad[0]}" không phải số trang (ví dụ 123 hoặc '
                              '123-124). Excel hay tự đổi 12-13 thành ngày tháng; định dạng '
                              'cột page là Text rồi gõ lại.')
                continue
            try:
                names = row_names(r)
            except ValueError as exc:
                errors.append(f'{where}: {exc}')
                continue
            if not names:
                (warnings if r['annotator_note'] else errors).append(
                    f'{where}: in_book = y nhưng không có tên Việt; nếu sách thật sự không ghi '
                    'tên Việt thì nói rõ ở annotator_note')
            for name, _, _ in names:
                if ',' in name or '/' in name:
                    warnings.append(f'{where}: tên "{name}" có dấu phẩy hoặc gạch chéo; '
                                    'các tên khác nhau phải tách bằng ";"')
                elif re.search(r'\d', name):
                    warnings.append(f'{where}: tên "{name}" có chữ số')
            keys = collections.Counter((tone_key(n), b) for n, b, _ in names)
            if max(keys.values(), default=0) > 1:
                warnings.append(f'{where}: có hai tên chỉ khác nhau ở hoa thường hoặc chỗ đặt dấu')
    return errors, warnings


def quotas_of(rows):
    """Pool A ends at 48 rows with in_book = y or with its last row; what it lacks is added to
    the 32 of pool B, so that both give 80. None for B while A is unfinished: not known yet."""
    marks = [r['in_book'] for r in rows if r['pool'] == 'A']
    lacking = max(QUOTAS['A'] - marks.count('y'), 0)
    return {'A': QUOTAS['A'], 'B': None if lacking and not all(marks) else QUOTAS['B'] + lacking}


def progress(rows, quotas=None):
    """Per pool: counts, whether to stop, and the next row to annotate."""
    out, quotas = {}, quotas or quotas_of(rows)
    for pool, quota in quotas.items():
        pool_rows = [r for r in rows if r['pool'] == pool]
        marks = collections.Counter(r['in_book'] for r in pool_rows if r['in_book'])
        nxt = next((r for r in pool_rows if not r['in_book']), None)
        reached = quota is not None and marks['y'] >= quota
        out[pool] = {'rows': len(pool_rows), 'annotated': sum(marks.values()), 'y': marks['y'],
                     'n': marks['n'], '?': marks['?'], 'quota': quota,
                     'finished': reached or nxt is None, 'quotaReached': reached,
                     'next': None if reached or nxt is None else
                     f'{pool}-{nxt["rank"]} {nxt["organism_name"]}'}
    return out


def select_pilot(rows, quotas=None):
    """The first quota rows with in_book = y of each pool, by rank."""
    out, quotas = [], quotas or quotas_of(rows)
    for pool, quota in quotas.items():
        out += [r for r in rows if r['pool'] == pool and r['in_book'] == 'y'][:quota]
    return out


def load(sheet=SHEET, books=BOOKS):
    """(rows, books, errors, warnings); in_book is lower-cased."""
    book_rows = read_table(books, BOOK_COLUMNS)
    rows = read_table(sheet, SHEET_COLUMNS)
    for r in rows:
        r['in_book'] = r['in_book'].lower()
    meta = json.loads(Path(sheet).with_suffix('.meta.json').read_text(encoding='utf-8'))
    errors = check_books(book_rows)
    if generated_digest(rows) != meta.get('generatedColumnsSha256'):
        errors.append('Các cột sinh tự động (pool … lotus_structures) hoặc thứ tự dòng đã bị đổi. '
                      'Khôi phục chúng từ git rồi mới ghi tiếp.')
    row_errors, warnings = check_rows(rows, {b['book_id'] for b in book_rows})
    return rows, book_rows, errors + row_errors, warnings


def freeze(snapshot_id, sheet=SHEET, books=BOOKS, manifest_dir=ROOT / 'data/manifests',
           now=lambda: datetime.now(timezone.utc)):
    if not re.fullmatch(r'book-names-[0-9]{8}[a-z]?', snapshot_id):
        raise IntegrityError('Mã snapshot phải có dạng book-names-YYYYMMDD')
    out = Path(manifest_dir) / f'{snapshot_id}.json'
    if out.exists():
        raise IntegrityError('Snapshot đã có và không được ghi đè; dùng mã khác')
    rows, book_rows, errors, warnings = load(sheet, books)
    if errors:
        raise IntegrityError(f'Còn {len(errors)} lỗi trong bảng; chạy lệnh check để xem')
    state = progress(rows)
    if not all(p['finished'] for p in state.values()):
        raise IntegrityError('Chưa ghi tới điểm dừng của cả hai pool')
    pilot = select_pilot(rows)
    used = {b for r in pilot for _, b, _ in row_names(r)}
    manifest = {
        'snapshot': snapshot_id, 'source': 'reference-book', 'frozenUtc': now().isoformat(),
        'license': 'not stated by this project; only names and page numbers were recorded',
        'files': {Path(p).name: _hashes(p)['sha256'] for p in (sheet, books)},
        'annotators': 1, 'selectionRule': ' '.join(select_pilot.__doc__.split()),
        'quotaRule': ' '.join(quotas_of.__doc__.split()), 'quotas': quotas_of(rows), 'progress': state, 'warnings': len(warnings),
        'books': [b for b in book_rows if b['book_id'] in used],
        'pilotQids': [r['qid'] for r in pilot]}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n',
                   encoding='utf-8', newline='\n')
    return manifest


def load_frozen(manifest_path, annotation_dir=ROOT / 'data/annotation'):
    """(manifest, pilot rows), after checking that both files are still the frozen bytes."""
    manifest = json.loads(Path(manifest_path).read_text(encoding='utf-8'))
    paths = {name: Path(annotation_dir) / name for name in manifest['files']}
    for name, path in paths.items():
        if _hashes(path)['sha256'] != manifest['files'][name]:
            raise IntegrityError(f'{name} đã đổi sau khi freeze; cần freeze lại bằng mã mới')
    sheet = next(p for n, p in paths.items() if n != BOOKS.name)
    rows, _, errors, _ = load(sheet, paths[BOOKS.name])
    pilot = select_pilot(rows, manifest['quotas'])
    if errors or [r['qid'] for r in pilot] != manifest['pilotQids']:
        raise IntegrityError('Frozen sheet no longer gives the frozen pilot')
    return manifest, pilot


def compare(pilot, wikidata_rows):
    """Wikidata candidates vs names attested by the book(s), for the pilot taxa.

    Names are compared by tone_key after dropping a trailing '(…)' (Wikipedia
    disambiguator). A Wikidata name absent from the book is 'not attested here',
    not wrong: the book is one source. asciiReview values are counted apart."""
    from .wikidata_names import _PAREN
    wd = {c: collections.defaultdict(set) for c in ('vietnameseCandidate', 'asciiReview')}
    for row in wikidata_rows:
        if row['category'] in wd:
            wd[row['category']][row['qid']].add(tone_key(_PAREN.sub('', row['value'])))
    c, taxa = collections.Counter(), []
    for r in pilot:
        book = {tone_key(_PAREN.sub('', n)) for n, _, _ in row_names(r)}
        cand = wd['vietnameseCandidate'][r['qid']]
        ascii_ = wd['asciiReview'][r['qid']]
        c['taxa'] += 1
        c['taxaWithBookName'] += bool(book)
        c['taxaWithCandidate'] += bool(cand)
        c['taxaWithSharedName'] += bool(book & cand)
        c['taxaWithCandidateButNoneShared'] += bool(book and cand and not book & cand)
        c['bookNames'] += len(book)
        c['candidateNames'] += len(cand)
        c['sharedNames'] += len(book & cand)
        c['asciiReviewNamesInBook'] += len(book & ascii_)
        taxa.append({'qid': r['qid'], 'organism_name': r['organism_name'],
                     'shared': len(book & cand), 'bookOnly': len(book - cand),
                     'candidateOnly': len(cand - book)})
    ratio = lambda a, b: a / b if b else None  # noqa: E731
    return {**{k: c[k] for k in sorted(c)},
            'candidatePrecisionAgainstBook': ratio(c['sharedNames'], c['candidateNames']),
            'candidateRecallOfBook': ratio(c['sharedNames'], c['bookNames']),
            'policy': ' '.join(compare.__doc__.split()), 'perTaxon': taxa}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('check', 'freeze', 'compare'))
    parser.add_argument('--snapshot', help='freeze/compare: book-names-YYYYMMDD')
    parser.add_argument('--wikidata-snapshot', default='wikidata-vi-names-20261214')
    args = parser.parse_args(argv)
    try:
        if args.command == 'check':
            rows, _, errors, warnings = load()
            for title, items in (('LỖI', errors), ('Cảnh báo', warnings)):
                print(f'{title}: {len(items)}')
                for item in items:
                    print(f'  - {item}')
            for pool, p in progress(rows).items():
                todo = (f'ghi tiếp {p["next"]}' if p['next'] else
                        'đủ số, dừng' if p['quotaReached'] else 'hết pool')
                need = (f'cần {p["quota"]} dòng y' if p['quota'] else
                        'ghi xong pool A mới biết cần bao nhiêu dòng y')
                print(f'Pool {pool}: đã ghi {p["annotated"]}/{p["rows"]} dòng '
                      f'(y {p["y"]}, n {p["n"]}, ? {p["?"]}); {need}; {todo}')
            return 1 if errors else 0
        if not args.snapshot:
            parser.error('--snapshot is required')
        if args.command == 'freeze':
            m = freeze(args.snapshot)
            print(json.dumps({k: m[k] for k in ('snapshot', 'files', 'progress')},
                             ensure_ascii=False, indent=2))
            return 0
        _, pilot = load_frozen(ROOT / 'data/manifests' / f'{args.snapshot}.json')
        with open(ROOT / 'data/derived' / f'{args.wikidata_snapshot}.tsv', encoding='utf-8',
                  newline='') as fh:
            result = compare(pilot, csv.DictReader(fh, delimiter='\t'))
        out = ROOT / 'data/profiles' / f'{args.snapshot}-vs-{args.wikidata_snapshot}.json'
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n',
                       encoding='utf-8', newline='\n')
        print(json.dumps({k: v for k, v in result.items() if k != 'perTaxon'},
                         ensure_ascii=False, indent=2))
        return 0
    except FileNotFoundError as exc:
        print(f'Không thấy file {Path(exc.filename).name}', file=sys.stderr)
        return 2
    except IntegrityError as exc:
        print(f'Dừng: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
