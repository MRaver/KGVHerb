"""Runs the systems over a question file with any language model, one step at a time.

    pack   questions -> packs of evidence (evidence.py). Needs the data of this repository
    step   packs and the outputs so far -> the prompts that still need an output, and an answer
           file for every system that needs no more

Give the prompts of --pending to the model, append its replies to --outputs, and call `step`
again until nothing is pending. `step` needs only the packs, so it also works on another machine.
    pending   JSON Lines {"key", "prompt"}
    outputs   JSON Lines {"key", "output", "model"}; one file for each model and its settings
The key is the SHA-256 of the prompt: no prompt is run twice, and every answer can be traced to
the exact text that the model saw. The answers are scored by vietherb_benchmark.evaluate.

Packs and prompts contain abstracts, which are not redistributed: keep them in .tmp.
"""
import argparse
import json
from pathlib import Path

from . import cited, lists, rivals, systems
from .systems import drive, key

SYSTEMS = systems.SYSTEMS | lists.SYSTEMS | cited.SYSTEMS | rivals.SYSTEMS      # each kind has packs of its own


def read_lines(path):
    with open(path, encoding='utf-8') as fh:
        return [json.loads(line) for line in fh if line.strip()]


def write_lines(path, rows, mode='x'):
    with open(path, mode, encoding='utf-8', newline='\n') as fh:
        fh.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in rows)


def read_outputs(path):
    """({key: output}, the model). A key that comes twice must have the same output."""
    rows = read_lines(path) if path.exists() else []
    models, outputs = {r['model'] for r in rows}, {}
    for r in rows:
        if outputs.setdefault(r['key'], r['output']) != r['output']:
            raise ValueError(f"Two different outputs for the prompt {r['key'][:12]}")
    if len(models) > 1:
        raise ValueError(f'One file for each model, found {sorted(models)}')
    return outputs, next(iter(models), None)


def step(system, packs, outputs):
    """(answers, {key: prompt} still to be run)"""
    answers, pending = [], {}
    for pack in packs:
        answer, missing = drive(SYSTEMS[system], pack, outputs)
        pending.update((key(p), p) for p in missing)
        if not missing:
            answers.append({'id': pack['id'], **answer})
    return answers, pending


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('pack', 'step'))
    parser.add_argument('--packs', type=Path, required=True)
    parser.add_argument('--questions', type=Path, help='pack: written by text_pairs')
    parser.add_argument('--systems', nargs='+', choices=SYSTEMS, default=['text', 'joint', 'proposed'])
    parser.add_argument('--outputs', type=Path, help='step: replies of the model, may not exist yet')
    parser.add_argument('--pending', type=Path, help='step: where the missing prompts go')
    parser.add_argument('--answers', type=Path, help='step: files <answers>-<system>.jsonl')
    args = parser.parse_args(argv)
    if args.command == 'pack':
        from vietherb_benchmark.text_pairs import _pool

        from .evidence import Evidence
        evidence = Evidence(_pool(None))
        packs = [evidence.pack(q) for q in read_lines(args.questions)]
        write_lines(args.packs, packs)
        print(json.dumps({'packs': len(packs), 'texts': sum(len(p['texts']) for p in packs)}))
        return
    if not (args.outputs and args.pending and args.answers):
        parser.error('step needs --outputs, --pending and --answers')
    packs, (outputs, model) = read_lines(args.packs), read_outputs(args.outputs)
    pending, done = {}, {}
    for system in args.systems:
        answers, missing = step(system, packs, outputs)
        pending |= missing
        done[system] = 'done' if not missing else f'{len(missing)} prompts to run'
        if not missing:
            write_lines(f'{args.answers}-{system}.jsonl', answers)
    write_lines(args.pending, ({'key': k, 'prompt': p} for k, p in pending.items()), 'w')
    print(json.dumps({'model': model, 'systems': done, 'pending': len(pending),
                      'characters': sum(map(len, pending.values()))}, indent=2))


if __name__ == '__main__':
    main()
