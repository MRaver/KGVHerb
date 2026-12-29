"""Runs the systems with a model behind a chat server until every question has an answer.

The server is one that speaks the common chat API at <url>/v1/chat/completions, such as
`llama-server` of llama.cpp with an open model. Needs only the standard library, the packs and
run.py, systems.py, lists.py and cited.py of this folder, so it can run next to the model on
another machine (notebook.py).

    python -m vietherb_graphrag.ask --packs P --outputs O --answers A --model NAME
        --systems text joint proposed [--settings '{"temperature": 0, "max_tokens": 400}']

--outputs is the file that run.py describes. Every reply is written as soon as it comes, so a run
that was cut off goes on where it stopped. NAME must tell the model, its file and its settings: a
file holds the replies of one model with one setting.
"""
import argparse
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .run import SYSTEMS, read_lines, read_outputs, step, write_lines

SETTINGS = {'temperature': 0, 'seed': 0, 'max_tokens': 400}


def reply(url, prompt, settings, timeout=900):
    """The output of one prompt, with what a report needs: why the model stopped, tokens, time."""
    body = {'messages': [{'role': 'user', 'content': prompt}], **settings}
    request = urllib.request.Request(f'{url}/v1/chat/completions', json.dumps(body).encode('utf-8'),
                                     {'Content-Type': 'application/json'})
    start = time.monotonic()
    with urllib.request.urlopen(request, timeout=timeout) as response:
        found = json.load(response)
    choice, usage = found['choices'][0], found.get('usage') or {}
    return {'output': choice['message'].get('content') or '', 'stopped': choice.get('finish_reason'),
            'tokensIn': usage.get('prompt_tokens'), 'tokensOut': usage.get('completion_tokens'),
            'thoughts': choice['message'].get('reasoning_content') or '',
            'seconds': round(time.monotonic() - start, 1)}


def run(systems, packs, path, model, ask, workers=1, say=print):
    """{system: answers}. ask: prompt -> what reply() returns."""
    while True:
        outputs, found = read_outputs(path)
        if found not in (None, model):
            raise ValueError(f'{path} holds replies of {found}, not of {model}')
        answers, pending = {}, {}
        for system in systems:
            answers[system], missing = step(system, packs, outputs)
            pending |= missing
        if not pending:
            return answers
        say(f'{len(pending)} prompts, {sum(map(len, pending.values()))} characters')
        with path.open('a', encoding='utf-8', newline='\n') as fh, ThreadPoolExecutor(workers) as pool:
            for key, row in zip(pending, pool.map(ask, pending.values())):
                fh.write(json.dumps({'key': key, 'model': model, **row}, ensure_ascii=False) + '\n')
                fh.flush()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--packs', type=Path, required=True)
    parser.add_argument('--outputs', type=Path, required=True)
    parser.add_argument('--answers', type=Path, required=True, help='files <answers>-<system>.jsonl')
    parser.add_argument('--systems', nargs='+', choices=SYSTEMS, default=['text', 'joint', 'proposed'])
    parser.add_argument('--model', required=True)
    parser.add_argument('--url', default='http://127.0.0.1:8080')
    parser.add_argument('--settings', type=json.loads, default={}, help=f'JSON, added to {SETTINGS}')
    parser.add_argument('--workers', type=int, default=1, help='prompts at the same time')
    args = parser.parse_args(argv)
    settings = SETTINGS | args.settings
    answers = run(args.systems, read_lines(args.packs), args.outputs, args.model,
                  lambda prompt: reply(args.url, prompt, settings), args.workers)
    for system, rows in answers.items():
        write_lines(f'{args.answers}-{system}.jsonl', rows, 'w')
    print(json.dumps({'model': args.model, 'answers': {s: len(rows) for s, rows in answers.items()}}))


if __name__ == '__main__':
    main()
