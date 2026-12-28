"""How far does a system without a language model get on group G?

Every settled question whose answer has short names is put to the lookup system of
vietherb_benchmark.lookup, which only finds the names in the question and joins their records.
G1a to G5 name everything the answer depends on; G6 also needs the papers of a record.

    $env:PYTHONPATH='src'; .\\venv\\Scripts\\python.exe -B tools/benchmark_checks_20261228/lookup_scores.py
"""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from vietherb_benchmark import evaluate as ev
from vietherb_benchmark import graph_questions as gq
from vietherb_benchmark.lookup import answer_lookup


def scores(limits):
    _, facts, others = gq.load(True, limits)
    questions = []
    for type_, candidates in facts.candidates().items():
        good = gq.with_short_names(type_, [p for p in candidates if gq.settled(type_, p, facts, others)], facts)
        questions += [ev.as_question(f'{type_}-{i}', type_, p, p[gq.TEMPLATES[type_].about], facts)
                      for i, p in enumerate(good)]
    replies = answer_lookup(questions, facts, ev.other_names())
    scored = ev.score_all(questions, replies, ev.load_names(facts))
    wrong = {}
    for q, reply, s in zip(questions, replies, scored):
        if s['outcome'] != 'correct' and q['type'] != 'G6':
            wrong.setdefault(q['type'], []).append({'question': q['question'], 'gold': q['gold'],
                                                    'answer': reply['answer']})
    return {'types': {t: {k: row[k] for k in ('questions', 'f1', 'precision', 'recall')}
                      for t, row in ev.summarize(scored, questions).items() if t != 'all'},
            'notExact': {t: {'questions': len(x), 'examples': x[:3]} for t, x in wrong.items()}}


if __name__ == '__main__':
    with ProcessPoolExecutor(2) as pool:
        result = dict(zip(('first80', 'all300'), pool.map(scores, ((48, 32), None))))
    text = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    Path(__file__).with_suffix('.json').write_text(text, encoding='utf-8', newline='\n')
    print(text)
