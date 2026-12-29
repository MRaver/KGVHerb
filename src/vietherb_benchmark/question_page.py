"""Rewrite the template questions of group G in the browser, one question at a time.

python -m vietherb_benchmark.question_page sheet --questions nhan/nhom-g-cau-mau.jsonl --sheet nhan/nhom-g.csv
python -m vietherb_benchmark.question_page page  --sheet nhan/nhom-g.csv
python -m vietherb_benchmark.question_page apply --questions nhan/nhom-g-cau-mau.jsonl --sheet nhan/nhom-g.csv --out nhan/nhom-g-viet-lai.jsonl

The person writes in their own words, so the page offers no wording of its own. The answer stays the
one of the template, so the question must keep the names it is about: a plant by its scientific name, a
compound, a DOI. A version with the Vietnamese name of the plant can then be made by replacing the
scientific name. Only the columns `question` and `note` change. The answer itself is not shown, only its
size: what the KG says about a plant must not reach the person who labels the texts of group V.
"""
import argparse
import json
import webbrowser
from http.server import HTTPServer
from pathlib import Path

from vietherb_ontology.pipeline import IntegrityError

from .label_page import handler, read, write

PAGE = Path(__file__).with_name('question_page.html')
COLUMNS = ('id', 'type', 'template', 'names', 'groups', 'size', 'question', 'note')
SAME = 3        # so many other questions of one pattern are fine


def make_rows(questions, facts):
    """names: must stay as they are. groups: a class or a family, which may be written in Vietnamese."""
    def named(q, *keys):
        return json.dumps([facts.label(q['parameters'][k]) for k in keys if k in q['parameters']], ensure_ascii=False)
    return [{'id': q['id'], 'type': q['type'], 'template': q['question'], 'names': named(q, 'taxon', 'compound', 'paper'),
             'groups': named(q, 'class', 'vho'), 'size': 1 if q['asksFor'] == 'number' else len(q['gold']),
             'question': '', 'note': ''} for q in questions]


def squash(text):
    return ' '.join(text.split())


def pattern(row):
    """The question without the names it is about."""
    text = squash(row['question']).casefold()
    for name in sorted(json.loads(row['names']) + json.loads(row['groups']), key=len, reverse=True):
        text = text.replace(squash(name).casefold(), '_')
    return text.rstrip(' ?.!')


def remarks(row, rows=()):
    """Errors: the question cannot be used. Warnings: look again. rows: the sheet, to find repeated patterns."""
    text = squash(row['question'])
    if not text:
        return {'errors': [], 'warnings': []}
    gone = {k: [n for n in json.loads(row[k]) if squash(n).casefold() not in text.casefold()] for k in ('names', 'groups')}
    errors = [f'thiếu "{n}", phải chép đúng tên này' for n in gone['names']]
    if text.casefold() == squash(row['template']).casefold():
        errors.append('vẫn là câu mẫu')
    warnings = [f'không thấy "{n}": nếu đã gọi nhóm này bằng tiếng Việt thì được' for n in gone['groups']]
    same = [r['id'] for r in rows if r['id'] != row['id'] and r['question'] and pattern(r) == pattern(row)]
    if len(same) >= SAME and not errors:
        warnings.append(f'cùng khuôn với {len(same)} câu khác ({", ".join(same[:3])}…), thử hỏi kiểu khác')
    return {'errors': errors, 'warnings': warnings}


def finished(row):
    return bool(row['question']) and not remarks(row)['errors']


def save(path, given):
    rows = read(path)
    [row] = [r for r in rows if r['id'] == given['id']]
    row['question'], row['note'] = squash(given['question']), squash(given['note'])
    write(path, rows, COLUMNS)
    return remarks(row, rows)


def apply(questions, rows):
    """The questions with their new wording. The template is kept: both are run."""
    by_id = {r['id']: r for r in rows}
    if [(q['id'], q['question']) for q in questions] != [(r['id'], r['template']) for r in rows]:
        raise IntegrityError('The sheet was made from other questions')
    if left := [r['id'] for r in rows if not finished(r)]:
        raise IntegrityError(f'{len(left)} questions are not finished: {", ".join(left[:10])}')
    return [{**q, 'question': by_id[q['id']]['question'], 'template': q['question']} for q in questions]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('command', choices=('sheet', 'page', 'apply'))
    ap.add_argument('--sheet', type=Path, required=True)
    ap.add_argument('--questions', type=Path)
    ap.add_argument('--out', type=Path)
    ap.add_argument('--port', type=int, default=8768)
    ap.add_argument('--no-browser', action='store_true')
    args = ap.parse_args(argv)
    if args.command == 'page':
        rows = read(args.sheet)
        show = lambda: [{**r, **remarks(r, now)} for now in [read(args.sheet)] for r in now]
        with HTTPServer(('127.0.0.1', args.port), handler(args.port, PAGE, show, lambda given: save(args.sheet, given))) as server:
            print(f'{len(rows)} câu, đã viết lại {sum(map(finished, rows))}. Mở http://127.0.0.1:{args.port}', flush=True)
            if not args.no_browser:
                webbrowser.open(f'http://127.0.0.1:{args.port}')
            server.serve_forever()
    from . import graph_questions as gq
    from .evaluate import read_lines, write_lines
    questions = read_lines(args.questions)
    if args.command == 'apply':
        write_lines(args.out, apply(questions, read(args.sheet)))
    else:
        if args.sheet.exists():
            raise IntegrityError(f'{args.sheet.name} exists; choose another name')
        _, facts, _ = gq.load(True)
        write(args.sheet, make_rows(questions, facts), COLUMNS)
    print('ok')


if __name__ == '__main__':
    main()
