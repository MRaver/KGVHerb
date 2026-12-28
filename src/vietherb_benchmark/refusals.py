"""Group V asks about pairs that a text names; type K1 asks the same question about pairs that no text names.

The right answer is "no record found". It does not say that the plant lacks the compound. The
wording is that of group V, so a system cannot tell the two types apart by it. A pair fits when

    the compound is recorded for a plant of the same family, in a paper whose text names both:
    so its name is one that texts use, and the question is not absurd;
    the KG has no record of the pair, in any stereo form, nor for a plant whose records are nearly
    the same (the same species under another name);
    no text about the plant names the compound, not even inside a longer name. A text is about the
    plant when it names the plant or when the KG cites it for the plant.

Questions are about the pilot species, one for each plant and each compound.

python -m vietherb_benchmark.refusals --questions nhan/nhom-k1.jsonl
"""
import argparse
import collections
import random
from pathlib import Path

from vietherb_ontology.pipeline import IntegrityError

from . import text_pairs as tp
from .evaluate import load_pilot, write_lines
from .feasibility import SEED, names_compound

SIZE = 30


def silent_pairs(pool, plants):
    """{(compound, plant): name of the compound}, for these plants."""
    about, group = collections.defaultdict(set), collections.defaultdict(set)
    for (_, t), dois in pool.papers.items():
        about[t] |= dois & pool.texts.keys()
    for doi, text in pool.texts.items():
        for t in pool.plants('. '.join(text)):
            about[t].add(doi)
    for t in pool.name:
        group[pool.twins.get(t, t)].add(t)
    recorded = [p for p, kind in pool.kind.items() if kind == 'recorded']
    out = {}
    for (compound, partner), close in tp.silent_partners(recorded, pool.papers, pool.close).items():
        name = min(pool.together[compound, partner].values())
        for t in close:
            if (t in plants and t not in pool.unclear and (compound, t) not in out
                    and not any((compound, same) in pool.papers for same in group[pool.twins.get(t, t)])
                    and not any(names_compound('. '.join(pool.texts[d]), name) for d in about[t])):
                out[compound, t] = name
    return out


def draw(pairs, size=SIZE, seed=SEED):
    used, chosen = set(), []
    for compound, plant in random.Random(seed).sample(sorted(pairs), len(pairs)):
        if len(chosen) < size and not used & {compound, plant}:
            used |= {compound, plant}
            chosen.append((compound, plant, pairs[compound, plant]))
    if len(chosen) < size:
        raise IntegrityError(f'Only {len(chosen)} of {size} questions')
    return chosen


def as_questions(chosen, pool):
    return [{'id': f'K1-{i:03}', 'type': 'K1', 'question': tp.QUESTION.format(name, pool.name[plant]),
             'parameters': {'compound': compound, 'taxon': plant}, 'names': {'compound': name, 'taxon': pool.name[plant]},
             'subject': pool.twins.get(plant, plant), 'asksFor': 'yes', 'gold': None, 'papers': {}}
            for i, (compound, plant, name) in enumerate(chosen, start=1)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--questions', type=Path, required=True, help='new file, JSON Lines')
    args = ap.parse_args(argv)
    pool = tp._pool(None)
    pairs = silent_pairs(pool, load_pilot())
    out = as_questions(draw(pairs), pool)
    write_lines(args.questions, out)
    print(f"{len(out)} questions from {len(pairs)} pairs ({len({t for _, t in pairs})} plants, {len({c for c, _ in pairs})} compounds)")


if __name__ == '__main__':
    main()
