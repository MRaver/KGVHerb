"""Tables of the trial run: right answers of every system and model on the 97 trial questions.

    PYTHONPATH=src python tools/graphrag_checks_20261228/score_trial.py --packs .tmp/dev-packs.jsonl
        --questions .tmp/dev-questions.jsonl --outputs .tmp/kaggle/*.jsonl [--wrong SYSTEM]

The labels come from an LLM reader (dev_pairs.tsv): the tables are for improving the method, not results.
An unreadable reply is wrong. --wrong lists the questions that a system gets wrong, without abstracts.
"""
import argparse
import glob
import json

from vietherb_graphrag.run import Path, read_lines, read_outputs, step
from vietherb_graphrag.systems import SYSTEMS

GROUPS = {'yes': lambda q: q['gold'], 'V1 no': lambda q: not q['gold'] and q['type'] == 'V1',
          'V2 no': lambda q: not q['gold'] and q['type'] == 'V2'}


def is_right(question, answer):
    return bool(answer['answer']) == bool(question['gold']) and not answer.get('unreadable')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--packs', type=Path, required=True)
    parser.add_argument('--questions', type=Path, required=True)
    parser.add_argument('--outputs', nargs='+', required=True)
    parser.add_argument('--wrong', nargs='+', choices=SYSTEMS, default=[])
    args = parser.parse_args()
    packs, questions = read_lines(args.packs), {q['id']: q for q in read_lines(args.questions)}
    for path in sorted(p for pattern in args.outputs for p in glob.glob(pattern)):
        outputs, model = read_outputs(Path(path))
        print(f"\n{model}: {len(outputs)} replies\n{'':14}" + ''.join(f'{g:>9}' for g in GROUPS) + f"{'all':>9}{'cited':>9}{'unread.':>9}")
        right = {}
        for system in SYSTEMS:
            answers, missing = step(system, packs, outputs)
            if missing:
                print(f'{system:14} {len(missing)} prompts without a reply')
                continue
            right[system] = {a['id']: is_right(questions[a['id']], a) for a in answers}
            cells = []
            for group in (*GROUPS.values(), lambda q: True):
                ids = [i for i, q in questions.items() if group(q)]
                cells.append(f'{sum(right[system][i] for i in ids)}/{len(ids)}')
            # of the right "yes" answers, those that cite the paper of the label
            found = [a for a in answers if right[system][a['id']] and a['answer']]
            cited = sum(bool(set(a['citations']['yes']) & set(questions[a['id']]['papers']['yes'])) for a in found)
            cells += [f'{cited}/{len(found)}', str(sum(bool(a.get('unreadable')) for a in answers))]
            print(f'{system:14}' + ''.join(f'{c:>9}' for c in cells))
        for system in args.wrong:
            for i, ok in right.get(system, {}).items():
                if not ok:
                    others = [s for s in right if s != system and right[s][i]]
                    q = questions[i]
                    print(json.dumps([system, i, 'yes' if q['gold'] else 'no', q['names']['compound'],
                                      q['names']['taxon'], 'right: ' + ' '.join(others)], ensure_ascii=False))


if __name__ == '__main__':
    main()
