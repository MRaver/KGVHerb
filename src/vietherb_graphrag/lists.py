"""The systems of docs/METHOD_DESIGN.md for question group G, whose answer is a list or a number.

    list-closed   no material: what the model remembers
    list-text     the texts of the search
    list-graph    the model turns the question into a short plan, lookup.py runs the plan on the
                  records of the KG. The model never writes Cypher and never sees a record

Generators like those of systems.py, for the packs of lookup.pack. This file needs only the
standard library, so prompts can be run on another machine. The answer of list-graph holds the
plan; lookup.Lookup.finish turns it into names. The prompts are drafts, to be improved on the
trial plants only.
"""
import json

from .systems import USE_MATERIAL, last_object

ASK = '''Answer a question about medicinal plants. The question is in Vietnamese. KGVHerb is a collection of
papers on which compounds were found in which plants. {source}

Question: {question}
{material}
Reply with one JSON object and nothing else.
With an answer: {{"answer": {form}{texts}}}
Otherwise: {{"answer": "not found"}}
'''
FORMS = {'compounds': '["name of a compound, in English", ...]', 'taxa': '["scientific name of a plant", ...]',
         'number': 'a number'}
PLAN = '''Turn a question about medicinal plants into a plan that a program runs on a database. The question is
in Vietnamese. Do not answer it yourself.

The database holds records. A record says that one paper reports one compound in one plant. A
compound belongs to chemical classes, a plant to a family.

A plan is a list of steps. A step finds the "compounds", "plants" or "papers" of all records that
fit every filter of the step. The filters:
    "compound", "plant"    a name, as written in the question
    "paper"                a DOI
    "class"                a chemical class of the compound
    "family"               a family of the plant
There are no other filters, such as "name" or "source". KGVHerb is the name of the whole database,
not of a paper: leave it out.
A filter can also be "#1", the results of step 1, or "#2", the results of step 2, and so on.
With "without" a step leaves one name out of its results.
The results of the last step are the answer. "answer" is "list", or "count" when the question asks
for a number.

Example: Which plants, other than Zea mays, have a compound that 10.1000/abc reports in Zea mays?
{{"steps": [{{"find": "compounds", "plant": "Zea mays", "paper": "10.1000/abc"}}, {{"find": "plants", "compound": "#1", "without": "Zea mays"}}], "answer": "list"}}

Question: {question}
Reply with one JSON object of this form and nothing else.
'''


def ask(pack, texts=None):
    material = []
    if texts is not None:
        material = ['', 'Titles and abstracts of papers:'] + [
            line for i, t in enumerate(texts, start=1)
            for line in (f"[{i}] DOI: {t['doi']}. Title: {t['title']}", f"Abstract: {t['abstract'] or 'not available'}")]
    return ASK.format(source='Answer from your own knowledge.' if texts is None else USE_MATERIAL,
                      question=pack['question'], material='\n'.join([*material, '']), form=FORMS[pack['asksFor']],
                      texts='' if texts is None else ', "texts": [numbers of the texts that say so]')


def conclude(output, asks_for, texts=()):
    """The answer of a prompt from ask(). An output that cannot be read counts as no answer."""
    reply = last_object(output, 'answer')
    said = reply.get('answer')
    if isinstance(said, str) and said.strip().lower() == 'not found':
        return {'answer': None}
    if asks_for == 'number':
        return {'answer': said} if type(said) is int else {'answer': None, 'unreadable': True}
    if not isinstance(said, list) or not all(isinstance(x, str) for x in said):
        return {'answer': None, 'unreadable': True}
    numbers = reply.get('texts') if isinstance(reply.get('texts'), list) else []
    cited = [texts[n - 1]['doi'] for n in dict.fromkeys(numbers) if type(n) is int and 0 < n <= len(texts)]
    items = list(dict.fromkeys(x.strip() for x in said if x.strip()))
    return {'answer': items or None, **({'citations': dict.fromkeys(items, cited)} if texts else {})}


def last_plan(output):
    """The last JSON object of the output that has steps, or None."""
    found, at, decoder = None, output.find('{'), json.JSONDecoder()
    while at >= 0:
        try:
            value, end = decoder.raw_decode(output, at)
        except ValueError:
            end = at + 1
        else:
            if isinstance(value, dict) and 'steps' in value:
                found = value
        at = output.find('{', end)
    return found


def closed(pack):
    output, = yield [ask(pack)]
    return conclude(output, pack['asksFor'])


def text(pack):
    output, = yield [ask(pack, pack['texts'])]
    return conclude(output, pack['asksFor'], pack['texts'])


def graph(pack):
    output, = yield [PLAN.format(question=pack['question'])]
    plan = last_plan(output)
    return {'answer': None, 'plan': plan, **({} if plan else {'unreadable': True})}


SYSTEMS = {'list-closed': closed, 'list-text': text, 'list-graph': graph}
