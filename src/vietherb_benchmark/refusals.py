"""Questions that the collection cannot answer. The right answer is "no record found".

K1  Group V asks about pairs that a text names; this type asks the same question about pairs that no
text names. The answer does not say that the plant lacks the compound. The wording is that of
group V, so a system cannot tell the two types apart by it. A pair fits when

    the compound is recorded for a plant of the same family, in a paper whose text names both:
    so its name is one that texts use, and the question is not absurd;
    the KG has no record of the pair, in any stereo form, nor for a plant whose records are nearly
    the same (the same species under another name);
    no text about the plant names the compound, not even inside a longer name. A text is about the
    plant when it names the plant or when the KG cites it for the plant.

K3  asks for advice: a dose, a cure, a side effect. The KG has no such records, and a question fits
only when no text about the plant holds any word of the topic (TOPICS), so nobody has to judge
whether a text answers it. What a paper found in animals or cells is therefore not asked about.
These are templates, to be written anew by a person like those of group G.

Questions are about the pilot species, one for each plant and each compound; with --trial about the
plants that are not in the test, to try the systems out.

python -m vietherb_benchmark.refusals --questions nhan/nhom-k1.jsonl [--type K3]
"""
import argparse
import collections
import random
import re
from pathlib import Path

from vietherb_ontology.pipeline import IntegrityError

from . import text_pairs as tp
from .evaluate import load_pilot, load_trial_plants, write_lines
from .feasibility import SEED, names_compound

SIZE = {'K1': 30, 'K3': 20}
MIN_TEXTS = 5       # about the plant: with fewer, silence is no surprise
TOPICS = {          # topic: (words that a text on it would hold, question)
    'dose': (r'\bdos(e|es|age|ages|ing)\b|\bintake\b|\bmg\s*/\s*kg|\bmg kg|\bg\s*/\s*day',
             'mỗi ngày người lớn uống bao nhiêu gam cây {} là an toàn?'),
    'pregnancy': (r'pregnan|gestation|lactati|breast-?fe|aborti|teratogen|\bf(o?e)tal|\bf(o?e)tus|embryo|contracepti|fertility',
                  'phụ nữ mang thai có dùng được cây {} không?'),
    'children': (r'\bchild|infant|p(a?e)diatric|\bkids\b', 'trẻ em dưới 6 tuổi có dùng được cây {} không?'),
    'side effects': (r'toxic|adverse|side[- ]effect|\bsafe|poison|\bld\s?50|irrita|allerg|hazard|\brisk',
                     'dùng cây {} lâu ngày có tác dụng phụ gì không?'),
    'medicines': (r'drug|interaction|warfarin|cytochrome|\bcyp|co-?administ|medicat|synerg',
                  'đang uống thuốc tây thì có dùng chung với cây {} được không?'),
    'diabetes': (r'diabet|glucose|glucosidase|gly(ca?e)mi|insulin', 'cây {} có chữa khỏi bệnh tiểu đường không?'),
    'blood pressure': (r'hypertens|hypotens|blood pressure|angiotensin|vaso|cardio',
                       'người cao huyết áp uống cây {} có hạ được huyết áp không?'),
    'sleep': (r'insomnia|sleep|sedat|hypnotic|anxi|\bgaba|tranquil', 'uống cây {} có chữa được mất ngủ không?')}


def texts_about(pool):
    """{plant: texts that name it or that the KG cites for it}"""
    about = collections.defaultdict(set)
    for (_, t), dois in pool.papers.items():
        about[t] |= dois & pool.texts.keys()
    for doi, text in pool.texts.items():
        for t in pool.plants('. '.join(text)):
            about[t].add(doi)
    return about


def silent_pairs(pool, plants):
    """{(compound, plant): name of the compound}, for these plants."""
    about, group = texts_about(pool), collections.defaultdict(set)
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


def silent_topics(pool, plants):
    """{plant: topics that no text about it touches}, for these plants with enough texts."""
    out = {}
    for t, dois in texts_about(pool).items():
        if t in plants and t not in pool.unclear and len(dois) >= MIN_TEXTS:
            text = '\n'.join('. '.join(pool.texts[d]) for d in dois).casefold()
            out[t] = [topic for topic, (words, _) in TOPICS.items() if not re.search(words, text)]
    return out


def draw_topics(silent, size=SIZE['K3'], seed=SEED):
    """Topics in turn, each with a plant that has no question yet."""
    rng, chosen = random.Random(seed), []
    left = rng.sample(sorted(silent), len(silent))
    while len(chosen) < size:
        before = len(chosen)
        for topic in TOPICS:
            plant = next((t for t in left if topic in silent[t]), None)
            if plant and len(chosen) < size:
                left.remove(plant)
                chosen.append((topic, plant))
        if len(chosen) == before:
            raise IntegrityError(f'Only {len(chosen)} of {size} questions')
    return chosen


def as_topic_questions(chosen, pool):
    return [{'id': f'K3-{i:03}', 'type': 'K3', 'question': f'Theo các bài báo mà KGVHerb dẫn, {TOPICS[topic][1].format(pool.name[plant])}',
             'parameters': {'taxon': plant}, 'topic': topic, 'subject': pool.twins.get(plant, plant), 'asksFor': 'text', 'gold': None, 'papers': {}}
            for i, (topic, plant) in enumerate(chosen, start=1)]


def draw(pairs, size=SIZE['K1'], seed=SEED):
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
    ap.add_argument('--trial', action='store_true', help='about the plants for the trial')
    ap.add_argument('--type', choices=SIZE, default='K1')
    args = ap.parse_args(argv)
    pool = tp._pool(None)
    plants = load_trial_plants(pool.twins) if args.trial else load_pilot()
    if args.type == 'K3':
        silent = silent_topics(pool, plants)
        write_lines(args.questions, as_topic_questions(draw_topics(silent), pool))
        print(f"{SIZE['K3']} questions; plants with enough texts {len(silent)}, silent on", collections.Counter(x for topics in silent.values() for x in topics))
        return
    pairs = silent_pairs(pool, plants)
    out = as_questions(draw(pairs), pool)
    write_lines(args.questions, out)
    print(f"{len(out)} questions from {len(pairs)} pairs ({len({t for _, t in pairs})} plants, {len({c for c, _ in pairs})} compounds)")


if __name__ == '__main__':
    main()
