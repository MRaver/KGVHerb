"""Group V, type V3: which compounds does a paper report in a plant? Drawn, read and made into questions.

    draw       offline: 40 papers about pilot plants whose title and abstract name every compound
               that LOTUS records for the paper and the plant, so that a system with the texts and a
               system with the graph can both answer. Writes <id>.csv for the reader and <id>-key.csv
    page       serves the sheet on this computer (127.0.0.1). For every compound that the text names
               the reader says whether the paper found it in the plant, and adds the ones that the
               program did not recognise. Which compounds LOTUS records is not shown
    questions  a finished sheet and its key -> a question file for vietherb_benchmark.evaluate

The answer is what the reader found in the text, not the list of LOTUS. A compound that the reader could
not decide on is in `ignore`: it counts neither for nor against a system. How to read:
docs/annotation/SOURCE_LABEL_GUIDE.md.
"""
import argparse
import collections
import csv
import json
import random
import webbrowser
from http.server import HTTPServer
from pathlib import Path

from vietherb_enrichment.book_sheet import SHEET as PILOT, read_table
from vietherb_enrichment.pilot_pool import SHEET_COLUMNS
from vietherb_ontology.pipeline import IntegrityError

from . import text_pairs as tp
from .evaluate import write_lines
from .feasibility import MIN_ABSTRACT, SEED, plain, written
from .label_page import handler, labels_only, read, translated, write

PAGE = Path(__file__).with_name('text_lists.html')
SHEET = ('item', 'plant', 'plant_in_text', 'doi', 'title', 'abstract', 'named', 'labels', 'more', 'checked', 'note')
KEY = ('item', 'plant_id', 'paper_id', 'compounds', 'recorded', 'subject')
SIZE, PER_PLANT = 40, 2
QUESTION = 'Theo tiêu đề và tóm tắt của bài báo có DOI {}, những chất nào được tìm thấy trong cây {}?'


def draw(places, size=SIZE, per_plant=PER_PLANT, seed=SEED):
    """places: (plant, DOI). A seeded choice in random order."""
    used, chosen = collections.Counter(), []
    places = sorted(places)
    for plant, doi in random.Random(seed).sample(places, len(places)):
        if len(chosen) < size and used[plant] < per_plant and doi not in {d for _, d in chosen}:
            chosen.append((plant, doi))
            used[plant] += 1
    if len(chosen) < size:
        raise IntegrityError(f'Only {len(chosen)} of {size} papers, with at most {per_plant} for a plant')
    return chosen


def in_order(found, text):
    """{name: compound}, as the text names them. found: {compound: name}"""
    text = ''.join(c for c in plain(text) if c.isalnum())
    key = {c: ''.join(x for x in plain(n) if x.isalnum()) for c, n in found.items()}
    return {found[c]: c for c in sorted(found, key=lambda c: (text.find(key[c]), found[c]))}


def make(pool, chosen, recorded, paper_ids):
    """(rows for the reader, rows of the key)"""
    sheet, key = [], []
    for i, (plant, doi) in enumerate(chosen, start=1):
        title, abstract = pool.texts[doi]
        names = in_order(pool.asked(f'{title}. {abstract}'), f'{title}. {abstract}')
        sheet.append({**dict.fromkeys(SHEET, ''), 'item': str(i), 'plant': pool.name[plant],
                      'plant_in_text': pool.other_names(plant, doi), 'doi': doi, 'title': title, 'abstract': abstract,
                      'named': json.dumps(list(names), ensure_ascii=False), 'labels': '{}'})
        key.append({'item': str(i), 'plant_id': plant, 'paper_id': paper_ids[doi],
                    'compounds': json.dumps(names, ensure_ascii=False),
                    'recorded': json.dumps(sorted(recorded[plant, doi])), 'subject': pool.twins.get(plant, plant)})
    return sheet, key


def lines(text):
    return list(dict.fromkeys(' '.join(x.split()) for x in text.splitlines() if x.strip()))


def finished(row):
    return row['checked'] == 'x' and json.loads(row['labels']).keys() == set(json.loads(row['named']))


def save(path, given):
    rows = read(path)
    [row] = [r for r in rows if r['item'] == given['item']]
    named, labels = json.loads(row['named']), given['labels']
    if not labels.keys() <= set(named) or not set(labels.values()) <= set(tp.LABELS):
        raise ValueError('Chất hoặc nhãn lạ')
    row.update(labels=json.dumps({n: labels[n] for n in named if n in labels}, ensure_ascii=False),
               more='\n'.join(lines(given['more'])), note='\n'.join(lines(given['note'])), checked='x' if given['checked'] else '')
    write(path, rows, SHEET)
    labels_only(path, rows)
    return {'finished': finished(row)}


def as_questions(rows, key):
    """Every paper must be read. A paper in which the reader found nothing gives no question."""
    key = {r['item']: r for r in key}
    if key.keys() != {r['item'] for r in rows}:
        raise IntegrityError('The sheet and the key do not hold the same papers')
    if left := [r['item'] for r in rows if not finished(r)]:
        raise IntegrityError(f"{len(left)} papers are not finished: {', '.join(left[:10])}")
    out = []
    for row in rows:
        k, labels = key[row['item']], json.loads(row['labels'])
        compound = json.loads(k['compounds'])
        gold = [compound[n] for n, label in labels.items() if label == 'có'] + lines(row['more'])
        if gold:
            out.append({'id': f'V3-{len(out) + 1:03}', 'type': 'V3', 'question': QUESTION.format(row['doi'], row['plant']),
                        'parameters': {'taxon': k['plant_id'], 'paper': k['paper_id']}, 'subject': k['subject'],
                        'asksFor': 'compounds', 'gold': gold, 'papers': {x: [k['paper_id']] for x in gold},
                        'ignore': [compound[n] for n, label in labels.items() if label == 'không rõ']})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('command', choices=('draw', 'page', 'questions'))
    ap.add_argument('--sheet', type=Path, required=True, help='draw: new file, with <name>-key.csv beside it')
    ap.add_argument('--shown', nargs='+', type=Path, default=[], help='draw: sheets of text_pairs with texts to leave out')
    ap.add_argument('--translation', type=Path, help='page')
    ap.add_argument('--questions', type=Path, help='questions: new file')
    ap.add_argument('--port', type=int, default=8769)
    ap.add_argument('--no-browser', action='store_true')
    args = ap.parse_args(argv)
    key_path = args.sheet.with_name(f'{args.sheet.stem}-key.csv')
    if args.command == 'questions':
        out = as_questions(read(args.sheet), read(key_path))
        write_lines(args.questions, out)
        print(f'{len(out)} questions')
        return
    if args.command == 'page':
        rows = read(args.sheet)
        pairs = translated(rows, args.translation)
        show = lambda: [{**r, 'pairs': pairs.get(r['item']), 'finished': finished(r),
                         'patterns': {n: written(n) for n in json.loads(r['named'])}} for r in read(args.sheet)]
        with HTTPServer(('127.0.0.1', args.port), handler(args.port, PAGE, show, lambda given: save(args.sheet, given))) as server:
            print(f'{len(rows)} bài, đã đọc xong {sum(map(finished, rows))}. Mở http://127.0.0.1:{args.port}', flush=True)
            if not args.no_browser:
                webbrowser.open(f'http://127.0.0.1:{args.port}')
            server.serve_forever()
    if args.sheet.exists() or key_path.exists():
        raise IntegrityError(f'{args.sheet.name} exists; choose another name')
    csv.field_size_limit(1 << 30)
    pool = tp._pool(None)
    pilot = {f"wikidata:{r['qid']}" for r in read_table(PILOT, SHEET_COLUMNS)}
    shown = tp._examples() | {r['doi'] for p in args.shown for r in read_table(p, tp.SHEET)}
    recorded = tp.complete_lists(pool.together, pool.papers)
    places = [(t, d) for t, d in recorded if t in pilot and d not in shown and len(pool.texts[d][1]) >= MIN_ABSTRACT]
    _, facts, _ = tp.gq.load(True)
    sheet, key = make(pool, draw(places), recorded, {doi.lower(): ref for ref, doi in facts.doi.items()})
    write(args.sheet, sheet, SHEET)
    write(key_path, key, KEY)
    named = [len(json.loads(r['named'])) for r in sheet]
    print(json.dumps({'papersToChooseFrom': len(places), 'plants': len({t for t, _ in places}), 'drawn': len(sheet),
                      'plantsDrawn': len({r['plant'] for r in sheet}), 'compoundsNamed': sum(named), 'most': max(named)}))


if __name__ == '__main__':
    main()
