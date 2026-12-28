"""Compares what the systems say about single papers with the labels a person gave them.

    python -m vietherb_graphrag.compare_labels --sheet .tmp/doc-thu-sheet.csv --packs .tmp/trial50-packs.jsonl
        --outputs .tmp/kaggle50/*.jsonl [--skip 1] [--wrong SYSTEM]

One row of the sheet is one paper and the question "does it say that the compound was found in the
plant?". A system says yes to that when it cites this paper in its answer. Its answer to the whole
question is not compared: another paper of the pack may say yes where this one does not.
Rows without an answer, `không rõ` and the items of --skip (discussed with the reader) are left out,
and their number is printed. `closed` cites nothing and `text` never sees records.
"""
import argparse
import csv
import glob
import json
from pathlib import Path

from .run import read_lines, read_outputs, step
from .systems import SYSTEMS

LABELS = {'có': True, 'không': False}


def read_sheet(path, skip=()):
    """({pack id: (doi, label)}, {why a row is left out: how many})"""
    with open(path, encoding='utf-8-sig', newline='') as fh:
        rows = list(csv.DictReader(fh))
    labels, left = {}, {}
    for r in rows:
        why = ('skipped' if int(r['item']) in skip else 'not answered' if not r['answer'].strip()
               else None if r['answer'].strip() in LABELS else r['answer'].strip())
        if why:
            left[why] = left.get(why, 0) + 1
        else:
            labels[f"T-{int(r['item']):03}"] = (r['doi'], LABELS[r['answer'].strip()])
    return labels, left


def compare(labels, answers):
    """{pack id: (label of the person, does the answer cite the paper?)}; None = unreadable reply"""
    out = {}
    for a in answers:
        if a['id'] in labels:
            doi, label = labels[a['id']]
            cited = doi in a.get('citations', {}).get('yes', [])
            out[a['id']] = label, None if a.get('unreadable') else cited
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--sheet', type=Path, required=True)
    parser.add_argument('--packs', type=Path, required=True)
    parser.add_argument('--outputs', nargs='+', required=True)
    parser.add_argument('--skip', nargs='*', type=int, default=[])
    parser.add_argument('--wrong', nargs='+', choices=SYSTEMS, default=[])
    args = parser.parse_args(argv)
    labels, left = read_sheet(args.sheet, args.skip)
    packs = {p['id']: p for p in read_lines(args.packs) if p['id'] in labels}
    print(f'{len(labels)} papers with a label; left out: {left}')
    for path in sorted(p for pattern in args.outputs for p in glob.glob(pattern)):
        outputs, model = read_outputs(Path(path))
        print(f"\n{model}\n{'':14}{'says yes':>10}{'says no':>10}{'all':>8}")
        for system in SYSTEMS:
            if system == 'closed':
                continue
            answers, missing = step(system, packs.values(), outputs)
            if missing:
                print(f'{system:14} {len(missing)} prompts without a reply')
                continue
            pairs = compare(labels, answers)
            cells = [[label == cited for label, cited in pairs.values() if label in group]
                     for group in ((True,), (False,), (True, False))]
            print(f'{system:14}' + ''.join(f'{sum(c)}/{len(c)}'.rjust(w) for c, w in zip(cells, (10, 10, 8))))
            for i, (label, cited) in pairs.items():
                if system in args.wrong and label != cited:
                    print('   ', json.dumps([i, labels[i][0], 'person: ' + ('yes' if label else 'no'),
                                             packs[i]['compound'], packs[i]['plant']], ensure_ascii=False))


if __name__ == '__main__':
    main()
