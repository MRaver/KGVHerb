"""The systems of docs/METHOD_DESIGN.md for questions "does this compound occur in this plant?".

A system is a generator: it yields a list of prompts, receives the outputs in the same order,
may yield again, and returns its answer. It never calls a model itself, so any model on any
machine can run it. This file needs only the standard library and the packs of evidence.py.

    closed           no material: what the model remembers
    text             the texts of the search
    joint            the same, the records of the KG, and the texts of the papers they cite
    joint-plain      joint without the paragraph on what counts as found
    joint-checked    joint, then the model checks its own answer against the material
    proposed         reads every text that names the compound on its own, except those that
                     name only another species; code draws the conclusion
    proposed-llm     proposed, but also reads those: nothing is decided by matching names
    proposed-listed  proposed-llm with all texts in one prompt, and a label for each of them: is it the
                     label that helps, or that each text is read on its own?
    names-only       no model: yes when a text names both

The prompts are drafts, to be improved on the trial plants only. All systems get the same
definition of what counts, so a better score does not come from a better instruction.
"""
import difflib
import hashlib
import json
import re
import unicodedata

COUNTS = '''What counts as found: the title or abstract says that the compound was isolated from, detected in
or measured in this plant, in any part, variety or cell culture of it. What does not count: a
reagent, standard or unit of an assay; a compound that was given to the plant, to animals or to
cells; a compound of another plant, also of another species of the same genus; a derivative, when
the compound itself is not reported; a compound that is named only as the aglycone of a glycoside
or saponin; an enzyme or gene that could make the compound.
'''
ASK = '''Answer a question about a medicinal plant. The question is in Vietnamese. {source}

Question: {question}
Compound: {compound}
Plant: {plant}
{counts}{material}
Reply with one JSON object and nothing else.
{reply}
'''
USE_MATERIAL = 'Use the material below and nothing else.'
REPLY = '''If the material shows it: {"answer": "yes", "texts": [numbers of the texts that say so]}
Otherwise: {"answer": "not found", "texts": []}'''
CHECK = '''{prompt}
Your draft reply was:
{draft}

Check the draft against the material once more, text by text. Correct it if the material does not
bear it out. Reply with one JSON object of the same form and nothing else.
'''
READ = '''Read the title and abstract of one paper.

Title: {title}
Abstract: {abstract}

Do they say that the compound {compound} was found in the plant {plant}?

{counts}
First find the plant that the paper took the compound from. If that is another species than
{plant}, the label is "no".
Reply with one JSON object and nothing else:
{{"source": "the plant that the compound was found in, as the paper names it, or none", "quote": "the words that decide it, copied exactly from the title or abstract", "label": "yes", "no" or "unclear"}}
'''

LISTED = '''Read the titles and abstracts of some papers.

{texts}

Do they say that the compound {compound} was found in the plant {plant}? Answer for each paper.

{counts}
For each paper, first find the plant that the paper took the compound from. If that is another
species than {plant}, the label is "no".
Reply with one JSON object for every paper, each on its own line, and nothing else:
{{"text": number of the paper, "source": "the plant that the compound was found in, as the paper names it, or none", "quote": "the words that decide it, copied exactly from the title or abstract of this paper", "label": "yes", "no" or "unclear"}}
'''


# --- prompts -----------------------------------------------------------------

def plant_names(pack):
    also = pack['plantAlsoCalled']
    return pack['plant'] + (f" (some texts call it {', '.join(also)})" if also else '')


def numbered(texts):
    return [line for i, t in enumerate(texts, start=1)
            for line in (f"[{i}] Title: {t['title']}", f"Abstract: {t['abstract'] or 'not available'}")]


def ask(pack, texts, counts=True, records=False):
    material = []
    if records:
        number = {t['doi']: i for i, t in enumerate(texts, start=1)}
        lines = [f"- {pack['compound']} was found in {pack['plant']}. Source: "
                 + (f"text [{number[r['paper']]}]" if r['paper'] in number else f"paper {r['paper']}, text not shown")
                 for r in pack['records']]
        material += ['', 'Records of the knowledge graph:',
                     *(lines or ['- No record of this compound in this plant.'])]
    if texts:
        material += ['', 'Titles and abstracts of papers:', *numbered(texts)]
    return ASK.format(source=USE_MATERIAL, question=pack['question'], compound=pack['compound'],
                      plant=plant_names(pack), counts=f'\n{COUNTS}' if counts else '',
                      material='\n'.join(material) + '\n', reply=REPLY)


# --- replies -----------------------------------------------------------------

def objects(output, field):
    """The JSON objects of the output that have the field; models may think aloud first."""
    out = []
    for found in re.findall(r'\{[^{}]*\}', output):
        try:
            value = json.loads(found)
        except ValueError:
            continue
        if field in value:
            out.append(value)
    return out


def last_object(output, field):
    return (objects(output, field) or [{}])[-1]


def one_by_one(output, field, count):
    """A reply that numbers its objects from 1 to count: the object of each number, {} when there is none."""
    found = {str(value[field]).strip(): value for value in objects(output, field)}
    return [found.get(str(i), {}) for i in range(1, count + 1)]


def conclude(output, texts):
    """The answer of a prompt from ask(). An output that cannot be read counts as no answer."""
    reply = last_object(output, 'answer')
    said = str(reply.get('answer', '')).strip().lower()
    numbers = reply.get('texts') if isinstance(reply.get('texts'), list) else []
    cited = [texts[n - 1]['doi'] for n in dict.fromkeys(numbers) if type(n) is int and 0 < n <= len(texts)]
    out = {'answer': True, 'citations': {'yes': cited}} if said == 'yes' else {'answer': None}
    return out if said in ('yes', 'not found') else {**out, 'unreadable': True}


def squash(text):
    """letters and digits only: spaces and hyphens get lost or added in abstracts and in copies"""
    return ''.join(re.findall(r'[^\W_]+', unicodedata.normalize('NFKD', text).casefold()))


def is_quoted(quote, text):
    """Is every part of the quote, cut at "...", in the text? Of a part, nine tenths must be there in
    runs of ten characters or more: models leave words out and correct misprints."""
    parts, text = [p for p in map(squash, re.split(r'\.{3}|\u2026', quote)) if p], squash(text)
    return bool(parts) and all(
        p in text or 0.9 * len(p) <= sum(
            m.size for m in difflib.SequenceMatcher(None, p, text, autojunk=False).get_matching_blocks() if m.size >= 10)
        for p in parts)


def reading(reply, text):
    """'yes', 'no' or 'unclear'. A yes needs a quote that is in the text."""
    label = str(reply.get('label', '')).strip().lower()
    if label not in ('yes', 'no', 'unclear'):
        return 'unreadable'
    if label == 'yes' and not is_quoted(str(reply.get('quote', '')), f"{text['title']} {text['abstract']}"):
        return 'yesWithoutQuote'
    return label


# --- systems -----------------------------------------------------------------

def closed(pack):
    output, = yield [ASK.format(source='Answer from your own knowledge.', question=pack['question'],
                                compound=pack['compound'], plant=pack['plant'], counts='', material='',
                                reply='{"answer": "yes"} or {"answer": "not found"}')]
    return conclude(output, [])


def text(pack):
    texts = [t for t in pack['texts'] if t['searched']]
    output, = yield [ask(pack, texts)]
    return conclude(output, texts)


def joint(pack, counts=True, checked=False):
    prompt = ask(pack, pack['texts'], counts, records=True)
    output, = yield [prompt]
    if checked:
        output, = yield [CHECK.format(prompt=prompt, draft=output.strip())]
    return conclude(output, pack['texts'])


def proposed(pack, by_name=True, together=False):
    refused = {r['paper'] for r in pack['records'] if by_name and r['level'] == 'otherSpecies'}
    texts = [t for t in pack['texts'] if t['namesCompound'] and t['doi'] not in refused]
    asked = {'compound': pack['compound'], 'plant': plant_names(pack), 'counts': COUNTS}
    if not texts:
        replies = []
    elif together:
        output, = yield [LISTED.format(texts='\n'.join(numbered(texts)), **asked)]
        replies = one_by_one(output, 'text', len(texts))
    else:
        outputs = yield [READ.format(title=t['title'], abstract=t['abstract'] or 'not available', **asked) for t in texts]
        replies = [last_object(output, 'label') for output in outputs]
    read = {t['doi']: reading(reply, t) for t, reply in zip(texts, replies, strict=True)}
    yes = [doi for doi, label in read.items() if label == 'yes']
    out = {'answer': True, 'citations': {'yes': yes}} if yes else {'answer': None}
    if not yes and 'unreadable' in read.values():
        out['unreadable'] = True
    return {**out, 'records': {r['paper']: read.get(r['paper'], r['level']) for r in pack['records']}, 'read': read}


def names_only(pack):
    yes = [t['doi'] for t in pack['texts'] if t['namesCompound'] and t['namesPlant']]
    return {'answer': True, 'citations': {'yes': yes}} if yes else {'answer': None}
    yield       # makes this a generator like the others


SYSTEMS = {
    'closed': closed, 'text': text, 'joint': joint,
    'joint-plain': lambda pack: joint(pack, counts=False),
    'joint-checked': lambda pack: joint(pack, checked=True),
    'proposed': proposed, 'proposed-llm': lambda pack: proposed(pack, by_name=False),
    'proposed-listed': lambda pack: proposed(pack, by_name=False, together=True),
    'names-only': names_only,
}


def key(prompt):
    return hashlib.sha256(prompt.encode('utf-8')).hexdigest()


def drive(system, pack, outputs):
    """(answer, []) when `outputs`, {key of a prompt: output}, holds all that the system asks
    for on the way, else (None, the prompts that are missing)."""
    run = system(pack)
    try:
        prompts = next(run)
        while True:
            if missing := [p for p in prompts if key(p) not in outputs]:
                return None, missing
            prompts = run.send([outputs[key(p)] for p in prompts])
    except StopIteration as done:
        return done.value, []
