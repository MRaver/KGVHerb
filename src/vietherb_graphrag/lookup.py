"""Group G on the side of the knowledge graph: packs of texts, and the program that runs a plan.

    pack     questions of vietherb_benchmark.evaluate -> packs for lists.py. A text gets in when it
             is asked about by DOI, then when it names what the question names, then by BM25
    finish   replies of list-graph (plans) -> answers with the papers behind every item

A plan is {"steps": [{"find": ..., filters}, ...], "answer": "list" or "count"}; the steps are
described in the prompt lists.PLAN. A plan that breaks these rules is an unreadable reply. A name
that the KG does not know gives no answer, and the name is kept in `problem`.
"""
import argparse
import json
from pathlib import Path

from vietherb_benchmark.lookup import Linker, name_key, species_key

from .run import read_lines, write_lines

FIND = {'compounds': 0, 'plants': 1, 'papers': 2}       # column of a record
FILTERS = {'compound': 'compounds', 'plant': 'taxa', 'paper': 'papers', 'class': 'classes', 'family': 'classes'}
SEARCHED = 10
LOOKED_AT = 300         # results of BM25 that are checked for the names


class BadPlan(ValueError):
    pass


class UnknownName(ValueError):
    pass


class Lookup:
    def __init__(self, facts, other_names=None):
        self.facts, self.link = facts, Linker(facts, other_names)

    def named(self, field, name):
        """The entities that a name of the plan may mean."""
        if field == 'paper':
            doi = name.strip().lower().removeprefix('https://doi.org/').removeprefix('doi:').strip(' .')
            found = {self.link.papers[doi]} if doi in self.link.papers else ()
        else:
            key = species_key(name) if field == 'plant' else name_key(name)
            found = self.link.index.get(tuple(key.split()), {}).get(FILTERS[field], ())
        if not found:
            raise UnknownName(f'{field}: {name}')
        return set(found)

    def step(self, step, before):
        """{entity: papers of its records}"""
        if not isinstance(step, dict) or step.get('find') not in FIND or set(step) - {'find', 'without', *FILTERS}:
            raise BadPlan(f'step {len(before) + 1}')
        allowed = {}
        for field in FILTERS.keys() & step.keys():
            value = step[field]
            if not isinstance(value, str):
                raise BadPlan(f'{field}: {value}')
            if value.startswith('#'):
                n = int(value[1:]) if value[1:].isdigit() else 0
                if not 0 < n <= len(before) or before[n - 1][0] != f'{field}s':
                    raise BadPlan(f'{field}: {value}')
                allowed[field] = set(before[n - 1][1])
            else:
                allowed[field] = self.named(field, value)
        if not allowed:
            raise BadPlan('a step without a filter')
        facts, out, column = self.facts, {}, FIND[step['find']]
        for (compound, plant), papers in facts.papers.items():
            if (compound in allowed.get('compound', (compound,)) and plant in allowed.get('plant', (plant,))
                    and ('class' not in allowed
                         or allowed['class'] & (facts.classes.get(compound, set()) | facts.vho.get(compound, set())))
                    and ('family' not in allowed or allowed['family'] & facts.vho.get(plant, set()))):
                papers = papers & allowed['paper'] if 'paper' in allowed else papers
                for x in papers if column == 2 else ((compound, plant)[column],) if papers else ():
                    out.setdefault(x, set()).update({x} if column == 2 else papers)
        if 'without' in step:
            if not isinstance(step['without'], str):
                raise BadPlan('without')
            for x in self.named(step['find'][:-1], step['without']):
                out.pop(x, None)
        return out

    def run(self, plan):
        """(kind of the last step, {entity: papers})"""
        steps = plan.get('steps')
        if not isinstance(steps, list) or not steps or plan.get('answer') not in ('list', 'count'):
            raise BadPlan('no steps, or another kind of answer')
        before = []
        for step in steps:
            before.append((step['find'] if isinstance(step, dict) and 'find' in step else None, self.step(step, before)))
        return before[-1]

    def finish(self, reply):
        """The answer of list-graph with its plan carried out."""
        if reply.get('unreadable') or 'plan' not in reply:      # the model said that no plan answers the question
            return reply
        try:
            _, found = self.run(reply['plan'])
        except BadPlan as error:
            return {**reply, 'answer': None, 'unreadable': True, 'problem': str(error)}
        except UnknownName as error:
            return {**reply, 'answer': None, 'problem': str(error)}
        if reply['plan']['answer'] == 'count':
            return {**reply, 'answer': len(found) or None}
        return {**reply, 'answer': sorted(found) or None, 'citations': {x: sorted(p) for x, p in sorted(found.items())}}


def pack(question, evidence, facts, searched=SEARCHED):
    """evidence: evidence.Evidence. The names of the question are given, as in the packs of group V."""
    pool, p = evidence.pool, question['parameters']
    asked = facts.doi[p['paper']].lower() if 'paper' in p else None
    compound = p['compound'][:14] if 'compound' in p else None
    names = ' '.join(facts.label(x) for field, x in sorted(p.items()) if field != 'paper')
    found = [doi for doi, _ in evidence.bm25.search(names, LOOKED_AT)]

    def fits(doi):
        text = evidence.text[doi]
        return ((compound is None or compound in pool.asked(text))
                and (p['taxon'] in pool.plants(text) if 'taxon' in p else bool(pool.plants(text))))
    first = [asked] if asked in evidence.text else []
    for doi in found:
        if len(first) == searched:
            break
        if doi != asked and fits(doi):
            first.append(doi)
    texts = list(dict.fromkeys(first + found))[:searched]
    return {'id': question['id'], 'question': question['question'], 'asksFor': question['asksFor'],
            'texts': [dict(zip(('doi', 'title', 'abstract'), (doi, *pool.texts[doi]))) for doi in texts]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('pack', 'finish'))
    parser.add_argument('--questions', type=Path, help='pack: written by vietherb_benchmark.evaluate questions')
    parser.add_argument('--packs', type=Path, help='pack: new file. It contains abstracts: keep it in .tmp')
    parser.add_argument('--answers', type=Path, help='finish: answers of list-graph')
    parser.add_argument('--finished', type=Path, help='finish: new file for evaluate score')
    args = parser.parse_args(argv)
    from vietherb_benchmark import graph_questions as gq
    from vietherb_benchmark.evaluate import other_names
    _, facts, _ = gq.load(True)
    if args.command == 'pack':
        from vietherb_benchmark.text_pairs import _pool

        from .evidence import Evidence
        evidence = Evidence(_pool(None))
        rows = [pack(q, evidence, facts) for q in read_lines(args.questions)]
        write_lines(args.packs, rows)
        print(json.dumps({'packs': len(rows), 'texts': sum(len(r['texts']) for r in rows)}))
    else:
        lookup = Lookup(facts, other_names())
        rows = [lookup.finish(r) for r in read_lines(args.answers)]
        write_lines(args.finished, rows)
        print(json.dumps({'answers': len(rows), 'problems': [r['problem'] for r in rows if 'problem' in r]}, ensure_ascii=False))


if __name__ == '__main__':
    main()
