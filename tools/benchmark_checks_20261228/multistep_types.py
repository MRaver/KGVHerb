"""Question types for group G that need more than the names in the question, and why only one
of them (G6 of graph_questions) is used.

    papers   the papers that record C in T: in which other plants do they record it?
    genus    which other plants of T's genus have C? (genera with at least MIN_FAMILY plants)
    family   the same for T's VHO family
    without  which compounds of class N does T1 have that T2 does not? (one VHO family, sharing
             at least one compound of N)

For each: settled questions with short names whose answer is not simply everything recorded for
the names in the question, what they are about, and the F1 of two shortcuts: naming the commonest
things (guess), and ignoring the extra condition (everything).

    $env:PYTHONPATH='src'; .\\venv\\Scripts\\python.exe -B tools/benchmark_checks_20261228/multistep_types.py
"""
import collections
import json
from concurrent.futures import ProcessPoolExecutor
from itertools import permutations
from pathlib import Path

from vietherb_benchmark import graph_questions as gq
from vietherb_benchmark.metrics import set_scores
from vietherb_enrichment.vho_taxa import VHO_NS, rank_heuristic

SIZES = {'papers': (2, 5), 'genus': (2, 5), 'family': (2, 5), 'without': (2, 10)}


class View:
    """The answers of the four types under one definition of the facts (graph_questions.Facts)."""

    def __init__(self, facts):
        self.facts = facts
        self.of_paper = collections.defaultdict(set)      # (compound, paper) -> plants
        for (c, t), papers in facts.papers.items():
            for r in papers:
                self.of_paper[c, r].add(t)
        self.family = {t: {v for v in facts.vho[t] if v.startswith(VHO_NS)
                           and rank_heuristic(v[len(VHO_NS):]) == 'family'} for t in list(facts.of_taxon)}
        self.genus = {t: facts.name[t].split()[0] for t in facts.of_taxon}

    def answer(self, kind, p):
        f = self.facts
        if kind == 'without':
            class_, first, second = p
            return {c for c in f.of_taxon.get(first, ()) if class_ in f.classes.get(c, ())} - f.of_taxon.get(second, set())
        c, t = f.form(p[0]), p[1]
        if kind == 'papers':
            return set().union(*(self.of_paper[c, r] for r in f.papers.get((c, t), ()))) - {t}
        others = f.of_compound.get(c, set()) - {t}
        if kind == 'genus':
            return {x for x in others if self.genus[x] == f.name[t].split()[0]}
        return {x for x in others if self.family[x] & self.family.get(t, set()) or {x, t} & f.in_any_family}


def measure(limits):
    _, facts, others = gq.load(True, limits)
    view, *rest = (View(f) for f in (facts, *others))
    members = {'genus': collections.Counter(view.genus.values()),
               'family': collections.Counter(v for vs in view.family.values() for v in vs)}
    pairs = sorted((c, t) for c, t in facts.papers if facts.readable([c]))
    in_class = {t: collections.defaultdict(set) for t in facts.of_taxon}
    for t, table in in_class.items():
        for c in facts.of_taxon[t]:
            for k in facts.classes[c]:
                if k.startswith('npclassifier:class:'):
                    table[k].add(c)
    candidates = {
        'papers': pairs,
        'genus': [(c, t) for c, t in pairs if members['genus'][view.genus[t]] >= gq.MIN_FAMILY],
        'family': [(c, t) for c, t in pairs if any(members['family'][v] >= gq.MIN_FAMILY for v in view.family[t])],
        'without': [(k, a, b) for a, b in permutations(sorted(facts.of_taxon), 2) if view.family[a] & view.family[b]
                    for k, mine in in_class[a].items() if mine & facts.of_taxon[b]]}
    by_size = sorted(facts.of_taxon, key=lambda t: (-len(facts.of_taxon[t]), t))
    by_spread = sorted(facts.of_compound, key=lambda c: (-len(facts.of_compound[c]), c))
    out = {}
    for kind, ps in candidates.items():
        lists_compounds = kind == 'without'

        def seen(source, p):
            found = source.answer(kind, p)
            return sorted(map(gq.skeleton, found)) if lists_compounds else sorted(found)

        def everything(p):
            return in_class[p[1]][p[0]] if lists_compounds else facts.of_compound[p[0]] - {p[1]}

        def commonest(p):
            if lists_compounds:
                return [c for c in by_spread if p[0] in facts.classes[c]]
            near = {'genus': lambda t: view.genus[t] == view.genus[p[1]],
                    'family': lambda t: view.family[t] & view.family[p[1]]}.get(kind, lambda t: True)
            return [t for t in by_size if t != p[1] and near(t)]

        low, high = SIZES[kind]
        kept = [p for p in ps if low <= len(view.answer(kind, p)) <= high
                and view.answer(kind, p) != everything(p)
                and (not lists_compounds or facts.readable(view.answer(kind, p)))
                and all(seen(other, p) == seen(view, p) for other in rest)]
        gold = [view.answer(kind, p) for p in kept]
        guesses = [commonest(p)[:gq.MAX_GUESS] for p in kept]

        def mean_f1(answers):
            return round(sum(set_scores(g, a)['f1'] for g, a in zip(gold, answers)) / len(gold), 2) if gold else None
        out[kind] = {'questions': len(kept), 'plants': len({p[1] for p in kept}),
                     'guess': max((mean_f1([g[:k] for g in guesses]) for k in range(1, gq.MAX_GUESS + 1)),
                                  key=lambda x: x or 0),
                     'everything': mean_f1([everything(p) for p in kept])}
    return out


if __name__ == '__main__':
    with ProcessPoolExecutor(2) as pool:
        result = dict(zip(('first80', 'all300'), pool.map(measure, ((48, 32), None))))
    text = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    Path(__file__).with_suffix('.json').write_text(text, encoding='utf-8', newline='\n')
    print(text)
