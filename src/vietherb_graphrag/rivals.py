"""Other ways to deal with wrong citations, to compare with cited.py on the same packs and records.

Most of them follow an idea of a published system. None is a copy of it: the data, the models and the
output format are those of cited.py, so that only the idea differs.

    cited-notes          after Chain-of-Note: the model writes a note on every paper, then answers itself
    cited-own            the labels of cited-listed, but the model applies the rule itself, in the same reply
    cited-own-rule       the labels of that same reply; code applies the rule
    cited-graded         after the graders of corrective RAG: is the paper relevant to the question? An item
                         goes when all of its papers are graded as not relevant
    cited-claims         after claim verification with three labels: does the paper support the record? An
                         item goes when all of its papers refute it
    cited-claims-strict  the same labels: an item stays only when a paper supports it
    cited-cascade        no prompt of its own: code decides where the names in the text leave no doubt, and
                         only the other papers are read, as in cited-read
    cited-confirm        the same, but code may only clear a paper: nothing goes before a model has read it.
                         Added when the score of cited-cascade on the official questions was known

Written on 2027-01-03, when the official results of cited.py were known (docs/METHOD_DESIGN.md, section 15).
There is one version of each prompt, written before any reply to it was seen. Standard library only.
"""
import re

from .cited import FORMS, READ, STUDIED, by_labels, called, conclude, item, kept, pairs_of
from .systems import USE_MATERIAL, last_object, numbered, one_by_one, squash

HEAD = '''Answer a question about medicinal plants. The question is in Vietnamese. {source}

Question: {question}
{studied}
Records of the knowledge graph that fit the question:
{records}

Titles and abstracts of papers:
{texts}

'''
NOTES = HEAD + '''First read the papers one by one and write a short note on each: which plants it studied, and whether
it bears out the records that cite it. Then use your notes to decide which records count, and answer.
Reply with one JSON object for every paper, each on its own line, then one with the answer, and nothing else:
{{"text": number of the paper, "note": "one or two short sentences"}}
With an answer: {{"answer": [{form}, as the records write them]}}
Otherwise: {{"answer": "not found"}}
'''
OWN = HEAD + '''First say for each of these pairs whether the paper studied the plant, in any part, variety or cell culture of it:
{pairs}

For each pair, first name the plants that the paper studied. The label is "yes" when the plant of the
pair is one of them, "other plants only" when the title and abstract show that only others were
studied, such as another species of the same genus, and "not said" when they leave it open.
Then use your labels to answer the question: leave a record out when every paper that it cites has the
label "other plants only" for its plant, and keep all other records.
Reply with one JSON object for every pair, each on its own line, then one with the answer, and nothing else:
{{"pair": number of the pair, "studied": "the plants that the paper studied, as it names them, or none", "label": "yes", "other plants only" or "not said"}}
With an answer: {{"answer": [{form}, as the records write them]}}
Otherwise: {{"answer": "not found"}}
'''
GRADE = '''You grade whether a paper that was retrieved for a question is relevant to it. The question is in Vietnamese.

Question: {question}

Title: {title}
Abstract: {abstract}

The grade is "relevant" when the paper holds information that helps to answer the question, and
"not relevant" when it does not.
Reply with one JSON object and nothing else:
{{"reason": "one short sentence", "label": "relevant" or "not relevant"}}
'''
CLAIM = '''Check a claim against the title and abstract of one paper.

Title: {title}
Abstract: {abstract}

Claim: the compound {compound} was found in the plant {plant}.

The label is "supported" when the title and abstract bear out the claim, "refuted" when they contradict
it, and "not enough information" when they do neither.
Reply with one JSON object and nothing else:
{{"reason": "one short sentence", "label": "supported", "refuted" or "not enough information"}}
'''


def head(pack):
    number = {t['doi']: i for i, t in enumerate(pack['texts'], start=1)}
    records = [f"- {r['compound']} was found in {called(pack, r['plant'])}. Source: "
               + ', '.join(f'text [{number[p]}]' if p in number else f'paper {p}, text not shown' for p in r['papers'])
               for r in pack['records']]
    return {'source': USE_MATERIAL, 'question': pack['question'], 'records': '\n'.join(records),
            'texts': '\n'.join(numbered(pack['texts'])), 'form': FORMS[pack['asksFor']]}


def notes(pack):
    output, = yield [NOTES.format(studied=STUDIED, **head(pack))]
    return conclude(output, pack)


def own_prompt(pack, pairs):
    number = {t['doi']: i for i, t in enumerate(pack['texts'], start=1)}
    return OWN.format(studied='', pairs='\n'.join(f'{i}. text [{number[p]}] and the plant {called(pack, plant)}'
                                                  for i, (plant, p) in enumerate(pairs, start=1)), **head(pack))


def own(pack):
    output, = yield [own_prompt(pack, pairs_of(pack))]
    return conclude(output, pack)


def own_rule(pack):
    pairs = pairs_of(pack)
    output, = yield [own_prompt(pack, pairs)]
    return by_labels(pack, pairs, one_by_one(output, 'pair', len(pairs)))


def said(output, labels):
    label = str(last_object(output, 'label').get('label', '')).strip().lower()
    return label if label in labels else 'unreadable'


def graded(pack):
    """A paper without a text, or with a grade that cannot be read, keeps its items, as in by_labels."""
    texts = pack['texts']
    outputs = (yield [GRADE.format(question=pack['question'], title=t['title'], abstract=t['abstract'] or 'not available')
                      for t in texts]) if texts else []
    grades = {t['doi']: said(o, ('relevant', 'not relevant')) for t, o in zip(texts, outputs, strict=True)}
    return {**kept(pack, lambda r: any(grades.get(p) != 'not relevant' for p in r['papers'])), 'read': [list(x) for x in grades.items()]}


def claims(pack, strict=False):
    """Every record with every paper that it cites. Unlike the label of cited.py, this one is about the
    compound too, and most titles and abstracts do not name every compound that the paper reports."""
    texts = {t['doi']: t for t in pack['texts']}
    asked = [(i, p) for i, r in enumerate(pack['records']) for p in r['papers'] if p in texts]
    outputs = (yield [CLAIM.format(title=texts[p]['title'], abstract=texts[p]['abstract'] or 'not available',
                                   compound=pack['records'][i]['compound'], plant=called(pack, pack['records'][i]['plant']))
                      for i, p in asked]) if asked else []
    found = {at: said(o, ('supported', 'refuted', 'not enough information')) for at, o in zip(asked, outputs, strict=True)}
    stays = {i for i, r in enumerate(pack['records'])
             if (any(found.get((i, p)) == 'supported' for p in r['papers']) if strict else
                 any(found.get((i, p)) != 'refuted' for p in r['papers']))}
    names = dict.fromkeys(item(pack, r) for i, r in enumerate(pack['records']) if i in stays)
    return {'answer': list(names) or None, 'read': [[i, p, label] for (i, p), label in found.items()]}


def sure(pack, plant, text, level):
    """What the names alone tell about a pair: "yes" when the text names the plant and no other species of its
    genus, "other plants only" when the matching of names found other species only, else None: a model must
    read it. The text may compare the plant with a relative, or name no species at all."""
    words = f"{text['title']} {text['abstract'] or ''}"
    names = [plant, *pack['plantsAlsoCalled'].get(plant, ())]
    if level == 'otherSpecies':
        return 'other plants only'
    if not any(squash(n) in squash(words) for n in names):
        return None
    after = {word for genus in {n.split()[0] for n in names}      # also "Croton species": then a model reads it, which does no harm
             for word in re.findall(rf'\b(?:{re.escape(genus)}|{re.escape(genus[0])}\.)\s*([a-z][a-z-]{{2,}})', words)}
    return 'yes' if after <= {n.split()[1].lower() for n in names if ' ' in n} else None


def cascade(pack, confirm=False):
    texts, pairs = {t['doi']: t for t in pack['texts']}, pairs_of(pack)
    levels = {(r['plant'], p): level for r in pack['records'] for p, level in r['papers'].items()}
    known = {pair: sure(pack, pair[0], texts[pair[1]], levels[pair]) for pair in pairs}
    if confirm:
        known = {pair: label if label == 'yes' else None for pair, label in known.items()}
    rest = [pair for pair in pairs if known[pair] is None]
    outputs = iter((yield [READ.format(title=texts[p]['title'], abstract=texts[p]['abstract'] or 'not available',
                                       plant=called(pack, plant)) for plant, p in rest]) if rest else [])
    replies = [{'label': known[pair]} if known[pair] else last_object(next(outputs), 'label') for pair in pairs]
    return {**by_labels(pack, pairs, replies), 'prompts': len(rest)}


SYSTEMS = {'cited-notes': notes, 'cited-own': own, 'cited-own-rule': own_rule, 'cited-graded': graded, 'cited-claims': claims,
           'cited-claims-strict': lambda pack: claims(pack, strict=True), 'cited-cascade': cascade,
           'cited-confirm': lambda pack: cascade(pack, confirm=True)}
