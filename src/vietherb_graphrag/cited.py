"""Systems for list questions that the KG answers from records, some of which cite a paper on another plant.

Every system gets the same records, those that fit the question, and says which of their items it
keeps. So this measures what happens to a record with a wrong citation, not how well a system finds
records (lists.py does that).

    cited-all     no model: every item, as a program or a Cypher query on the KG returns them
    cited-plain   one prompt with the records and the texts of the papers they cite
    cited-joint   the same, and the prompt says when a record counts
    cited-listed  one prompt with all papers, but it asks for a label for every pair of plant and
                  paper; code drops an item when all of its papers studied other plants only
    cited-read    the same labels and the same rule, but each paper is read in a prompt of its own
    cited-names   no model: the same rule on the names of species that occur in the text

Generators like those of systems.py, for the packs of citations.py. This file needs only the
standard library. The prompts are drafts, to be improved on the trial plants only.
"""
import json
import re

from .systems import USE_MATERIAL, last_object, squash

STUDIED = '''
What counts as found: a record counts when the paper that it cites studied this very plant, in any
part, variety or cell culture, also when the title and abstract do not name the compound. A record
does not count when the title and abstract show that the paper studied other plants only, such as
another species of the same genus. When they leave open which plants were studied, or there is no
text, the record counts.
'''
ASK = '''Answer a question about medicinal plants. The question is in Vietnamese. {source}

Question: {question}
{studied}
Records of the knowledge graph that fit the question:
{records}

Titles and abstracts of papers:
{texts}

Reply with one JSON object and nothing else.
With an answer: {{"answer": [{form}, as the records write them]}}
Otherwise: {{"answer": "not found"}}
'''
FORMS = {'compounds': 'names of the compounds', 'taxa': 'names of the plants'}
READ = '''Read the title and abstract of one paper.

Title: {title}
Abstract: {abstract}

Did the paper study the plant {plant}, in any part, variety or cell culture of it?

First name the plants that the paper studied. The label is "yes" when {plant} is one of them, "other
plants only" when the title and abstract show that only others were studied, such as another species
of the same genus, and "not said" when they leave it open.
Reply with one JSON object and nothing else:
{{"studied": "the plants that the paper studied, as it names them, or none", "label": "yes", "other plants only" or "not said"}}
'''
LISTED = '''Read the titles and abstracts of some papers.

{texts}

Did the paper study the plant, in any part, variety or cell culture of it? Answer for each of these pairs:
{pairs}

For each pair, first name the plants that the paper studied. The label is "yes" when the plant of the
pair is one of them, "other plants only" when the title and abstract show that only others were
studied, such as another species of the same genus, and "not said" when they leave it open.
Reply with one JSON object for every pair, each on its own line, and nothing else:
{{"pair": number of the pair, "studied": "the plants that the paper studied, as it names them, or none", "label": "yes", "other plants only" or "not said"}}
'''
LABELS = 'yes', 'other plants only', 'not said'


def called(pack, plant):
    also = pack['plantsAlsoCalled'].get(plant)
    return plant + (f" (some texts call it {', '.join(also)})" if also else '')


def item(pack, record):
    """What the question asks for: the compound or the plant of the record."""
    return record['compound' if pack['asksFor'] == 'compounds' else 'plant']


def kept(pack, keep):
    return {'answer': list(dict.fromkeys(item(pack, r) for r in pack['records'] if keep(r))) or None}


def everything(pack):
    return kept(pack, lambda record: True)
    yield       # makes this a generator like the others


def by_names(pack):
    return kept(pack, lambda record: any(level != 'otherSpecies' for level in record['papers'].values()))
    yield


def conclude(output, pack):
    """The items that the reply names. Names that no record holds are counted: a system may only choose."""
    said = last_object(output, 'answer').get('answer')
    if isinstance(said, str) and said.strip().lower() == 'not found':
        return {'answer': None}
    if not isinstance(said, list) or not all(isinstance(x, str) for x in said):
        return {'answer': None, 'unreadable': True}
    named = {squash(x) for x in said}
    out = kept(pack, lambda record: squash(item(pack, record)) in named)
    others = named - {squash(item(pack, r)) for r in pack['records']}
    return {**out, **({'notInRecords': len(others)} if others else {})}


def joint(pack, studied=STUDIED):
    number = {t['doi']: i for i, t in enumerate(pack['texts'], start=1)}
    records = [f"- {r['compound']} was found in {called(pack, r['plant'])}. Source: "
               + ', '.join(f'text [{number[p]}]' if p in number else f'paper {p}, text not shown' for p in r['papers'])
               for r in pack['records']]
    texts = [f"[{i}] Title: {t['title']}\nAbstract: {t['abstract'] or 'not available'}"
             for i, t in enumerate(pack['texts'], start=1)]
    output, = yield [ASK.format(source=USE_MATERIAL, question=pack['question'], studied=studied,
                                records='\n'.join(records), texts='\n'.join(texts), form=FORMS[pack['asksFor']])]
    return conclude(output, pack)


def pairs_of(pack):
    """Every plant with every paper that a record cites for it, when there is a text."""
    shown = {t['doi'] for t in pack['texts']}
    return list(dict.fromkeys((r['plant'], p) for r in pack['records'] for p in r['papers'] if p in shown))


def by_labels(pack, pairs, replies):
    """replies: one object for each pair, empty when the model gave none. An item stays unless every
    paper is labelled "other plants only"; a label that cannot be read keeps it."""
    said = [str(reply.get('label', '')).strip().lower() for reply in replies]
    labels = {pair: x if x in LABELS else 'unreadable' for pair, x in zip(pairs, said, strict=True)}
    out = kept(pack, lambda r: any(labels.get((r['plant'], p)) != 'other plants only' for p in r['papers']))
    return {**out, 'read': [[*pair, label] for pair, label in labels.items()]}


def read(pack):
    texts, pairs = {t['doi']: t for t in pack['texts']}, pairs_of(pack)
    outputs = (yield [READ.format(title=texts[p]['title'], abstract=texts[p]['abstract'] or 'not available',
                                  plant=called(pack, plant)) for plant, p in pairs]) if pairs else []
    return by_labels(pack, pairs, [last_object(output, 'label') for output in outputs])


def listed(pack):
    number, pairs = {t['doi']: i for i, t in enumerate(pack['texts'], start=1)}, pairs_of(pack)
    output, = (yield [LISTED.format(
        texts='\n'.join(f"[{number[t['doi']]}] Title: {t['title']}\nAbstract: {t['abstract'] or 'not available'}"
                        for t in pack['texts']),
        pairs='\n'.join(f'{i}. text [{number[p]}] and the plant {called(pack, plant)}'
                        for i, (plant, p) in enumerate(pairs, start=1)))]) if pairs else ['']
    found = {}
    for text in re.findall(r'\{[^{}]*\}', output):
        try:
            reply = json.loads(text)
        except ValueError:
            continue
        found[str(reply.get('pair'))] = reply
    return by_labels(pack, pairs, [found.get(str(i), {}) for i in range(1, len(pairs) + 1)])


SYSTEMS = {'cited-all': everything, 'cited-plain': lambda pack: joint(pack, ''), 'cited-joint': joint,
           'cited-listed': listed, 'cited-read': read, 'cited-names': by_names}
