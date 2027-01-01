"""From a question file and the answers of a system to scores. No language model is called here.

    questions  draw settled questions of group G (graph_questions) into a file, at most one per
               plant or compound and type: material for developing a method, not the benchmark.
               With --trial, only about plants that will hardly be in the pilot, so that no
               question of the test is used up. With --benchmark, group G as it was designed: about
               the 80 pilot species, and for G6 also about the other plants that are not for the trial
    run        answers of a reference system. `gold` returns the answer in the file and must
               score 1, which tests this module; `guess` names the commonest compounds or plants
               and is the floor to compare every result with; `lookup` joins the names it finds
               in the question (lookup.py), so a method has to do better than that
    score      scores of an answer file; with --against, also the paired comparison. Several files
               are several runs of the same system: each gets its scores, and the comparison
               takes the mean of the runs for each question

Both files are JSON Lines. A question has: id, type, question, parameters, subject (what it is
about: the unit of the dev/test split and of the comparison), asksFor, gold, papers ({entity:
references that state it}). asksFor is 'compounds', 'taxa', 'number', 'yes' or 'text'; gold is null
when the right answer is "no record found", which it always is for 'text'. For 'yes' the only entity in papers and citations is 'yes'.
A compound that a reader found in a text (text_lists.py) may stand in gold by its name, and `ignore`
may hold compounds that count neither for nor against an answer.
An answer has: id, answer (names or ids, a number, true, or null for "no record found") and, if
the system cites, citations ({item as written in the answer: DOIs or Wikidata ids}). `unreadable`
marks a reply of a model that had no answer in the form asked for. Such a reply is wrong on every
question: it must not pass for "no record found".
"""
import argparse
import collections
import csv
import json
import random
import re
from pathlib import Path

from vietherb_enrichment.book_sheet import SHEET as PILOT
from vietherb_layer2.model import INCHIKEY
from vietherb_ontology.pipeline import IntegrityError

from . import graph_questions as gq
from .feasibility import record_twins
from .lookup import answer_lookup, name_key, species_key
from .metrics import abstention_scores, average, citation_scores, compare, set_scores

SYNONYMS = gq.ROOT / 'data/annotation/pilot-synonyms-20261228.tsv'
PRESENCE = gq.ROOT / 'data/derived/vietnam-presence-20261228.tsv'
SKELETON = re.compile('[A-Z]{14}')      # the first block of an InChIKey
TRIAL_FROM = 101        # rank in pool B; the pilot needs 32 plants of this pool
TYPES = tuple(t for t in gq.TEMPLATES if t != 'G3')     # too easy to guess, see BENCHMARK_DESIGN


SIZES = {'G1a': 20, 'G1b': 20, 'G2': 20, 'G4': 20, 'G5': 20, 'G6': 60}      # BENCHMARK_DESIGN, section 5


# --- names -------------------------------------------------------------------

class Names:
    """What an item of an answer refers to. The name in the KG comes first, then a looser
    spelling, for a plant one of its other names. A few of these fit two entities; such an
    item counts as the one that the question asks for, if any."""

    def __init__(self, compounds, taxa, dois):
        """compounds: {InChIKey: name}; taxa: {taxon id: (its name, its other names)};
        dois: {reference id: DOI}."""
        self.first, self.second = collections.defaultdict(set), collections.defaultdict(set)
        for inchikey, name in compounds.items():
            self.first['compounds', name.casefold()].add(gq.skeleton(inchikey))
            self.second['compounds', name_key(name)].add(gq.skeleton(inchikey))
        for taxon, (name, others) in taxa.items():
            self.first['taxa', species_key(name)].add(taxon)
            for other in others:
                self.second['taxa', species_key(other)].add(taxon)
        self.references = {doi.lower(): ref for ref, doi in dois.items()}

    def entity(self, kind, item, wanted=()):
        """Skeleton or taxon id; 'unknown:...' counts as a wrong item."""
        item = item.strip()
        if kind == 'compounds' and INCHIKEY.match(item):
            return gq.skeleton(item)
        if kind == 'taxa' and re.fullmatch(r'(wikidata:)?Q[1-9]\d*', item):
            return 'wikidata:' + item.removeprefix('wikidata:')
        keys = (item.casefold(), name_key(item)) if kind == 'compounds' else (species_key(item),) * 2
        for table, key in zip((self.first, self.second), keys):
            ids = table.get((kind, key))
            if ids:
                return min(ids & set(wanted) or ids)
        return f'unknown:{keys[1] or item}'

    def reference(self, cited):
        cited = re.sub(r'^(https?://)?(dx\.)?(doi\.org/|www\.wikidata\.org/(entity|wiki)/)|^doi:\s*', '',
                       cited.strip(), flags=re.IGNORECASE)
        if re.fullmatch(r'(wikidata:)?Q[1-9]\d*', cited):
            return 'wikidata:' + cited.removeprefix('wikidata:')
        return self.references.get(cited.lower(), f'unknown:{cited}')


def other_names(path=SYNONYMS):
    """{taxon id: its names in GBIF and NCBI} of the sheet species."""
    with open(path, encoding='utf-8-sig', newline='') as fh:
        return {f"wikidata:{r['qid']}": r['other_names'].split('; ') if r['other_names'] else []
                for r in csv.DictReader(fh, delimiter='\t')}


def load_names(facts):
    others = other_names()
    return Names({c: facts.name[c] for c in facts.of_compound if c in facts.name},
                 {t: (facts.name[t], others.get(t, ())) for t in facts.of_taxon}, facts.doi)


# --- questions ---------------------------------------------------------------

def twin_groups(plan):
    """{taxon id: one id for the whole group} of plants whose records are nearly the same."""
    ids = {e['scientificName']: e['id'] for e in plan.entities
           if e['kind'] == 'Taxon' and e['id'].startswith('wikidata:') and 'scientificName' in e}
    group = {}
    for pair in record_twins(plan)['pairs']:
        a, b = (ids[name] for name in pair['taxa'])
        merged = group.get(a, {a}) | group.get(b, {b})
        group.update(dict.fromkeys(merged, merged))
    return {t: min(members) for t, members in group.items()}


def trial_plants(rows, twins):
    """The plants that will hardly be in the pilot: of pool A those that no source finds in
    Vietnam, of pool B the last ranks. rows: vietnam_presence; twins: {plant: its group}. A
    group with a plant outside stays outside as a whole."""
    out = {f"wikidata:{r['qid']}" for r in rows
           if (r['in_vietnam'] == 'absent' if r['row'][0] == 'A' else int(r['row'][2:]) >= TRIAL_FROM)}
    outside = {group for plant, group in twins.items() if plant not in out}
    return {t for t in out if twins.get(t) not in outside}


def load_trial_plants(twins):
    with open(PRESENCE, encoding='utf-8', newline='') as fh:
        return trial_plants(csv.DictReader(fh, delimiter='\t'), twins)


def subject(type_, p, twins):
    named = p[gq.TEMPLATES[type_].about]
    return gq.skeleton(named) if INCHIKEY.match(named) else twins.get(named, named)


def draw(facts, others, twins, per_type, types=TYPES, exclude=(), seed=gq.SEED, plants=None):
    """Settled questions whose answers have short names, in random order; at most one per
    subject and type, none about a subject in `exclude` (the subjects of another split). With
    `plants`, every record behind an answer is about one of them."""
    rng, out = random.Random(seed), []
    for type_, candidates in facts.candidates().items():
        if type_ not in types:
            continue
        good = gq.with_short_names(type_, [p for p in candidates if gq.settled(type_, p, facts, others)], facts)
        if plants is not None:
            good = [p for p in good if all(t in plants for _, t in facts.records(type_, p))]
        used, chosen = set(exclude), []
        for p in rng.sample(good, len(good)):
            about = subject(type_, p, twins)
            if about not in used and len(chosen) < per_type:
                used.add(about)
                chosen.append(as_question(f'{type_}-{len(chosen) + 1:03}', type_, p, about, facts))
        out += chosen
    return out


def load_pilot():
    with open(PILOT, encoding='utf-8-sig', newline='') as fh:
        return {f"wikidata:{r['qid']}" for r in csv.DictReader(fh)}


def draw_benchmark(facts, others, twins, pilot, trial, sizes=SIZES):
    """`sizes` questions of each type about the pilot. A type that has fewer is filled up with
    questions about the other plants that are not for the trial, on other subjects."""
    out, most = [], max(sizes.values())
    own = draw(facts, others, twins, most, sizes, plants=pilot)
    rest = draw(facts, others, twins, most, sizes, exclude={q['subject'] for q in own}, plants=facts.of_taxon.keys() - trial)
    for type_, n in sizes.items():
        chosen = [q for q in [*own, *rest] if q['type'] == type_][:n]
        out += [{**q, 'id': f'{type_}-{i:03}'} for i, q in enumerate(chosen, start=1)]
    return out


def as_question(id_, type_, p, about, facts):
    t, records = gq.TEMPLATES[type_], facts.records(type_, p)
    papers = collections.defaultdict(set)
    for (compound, taxon), refs in records.items():
        papers[taxon if t.asks_for == 'taxa' else gq.skeleton(compound)] |= refs
    return {'id': id_, 'type': type_, 'question': t.question.format(**{k: facts.label(v) for k, v in p.items()}),
            'parameters': p, 'subject': about, 'asksFor': t.asks_for, 'gold': gq.answer(type_, records),
            'papers': {k: sorted(v) for k, v in sorted(papers.items())}}


# --- reference systems -------------------------------------------------------

def answer_gold(questions):
    def citations(q):
        if not isinstance(q['gold'], list):
            return {}
        return {x: q['papers'][gq.skeleton(x) if q['asksFor'] == 'compounds' else x] for x in q['gold']}
    return [{'id': q['id'], 'answer': q['gold'], 'citations': citations(q)} for q in questions]


def answer_guess(questions, facts):
    """The best guess for each type on these very questions, so no guess of this kind does
    better: the k commonest entities, or the commonest number. Where no question of a type has
    an answer, the best guess is none."""
    out = []
    for type_ in dict.fromkeys(q['type'] for q in questions):
        mine = [q for q in questions if q['type'] == type_]
        if all(q['gold'] is None for q in mine):
            out += [{'id': q['id'], 'answer': None} for q in mine]
            continue
        if mine[0]['asksFor'] == 'number':
            best = collections.Counter(q['gold'] for q in mine).most_common(1)[0][0]
            out += [{'id': q['id'], 'answer': best} for q in mine]
            continue
        guesses = [gq.guess(type_, q['parameters'], facts, gq.MAX_GUESS) for q in mine]
        k = max(range(1, gq.MAX_GUESS + 1),
                key=lambda n: sum(set_scores(q['gold'], g[:n])['f1'] for q, g in zip(mine, guesses)))
        out += [{'id': q['id'], 'answer': g[:k]} for q, g in zip(mine, guesses)]
    return out


# --- scores ------------------------------------------------------------------

def score_one(question, reply, names):
    """f1 is 0 for a question that has an answer and got none. For numbers and yes questions it
    is 1 or 0. `outcome` is for abstention_scores: a list is correct when it is complete and
    has nothing else in it."""
    kind, gold, answer = question['asksFor'], question['gold'], reply.get('answer')
    out = dict.fromkeys(('precision', 'recall', 'citationPrecision', 'citationRecall'))
    out.update(id=question['id'], type=question['type'], subject=question['subject'], f1=0.0, unknown=0,
               unreadable=bool(reply.get('unreadable')))
    if out['unreadable']:
        return {**out, 'outcome': 'wrong', 'f1': None if gold is None else 0.0}
    if answer is None or answer == []:
        return {**out, 'outcome': 'abstained', 'f1': None if gold is None else 0.0}
    if kind in ('number', 'yes', 'text'):
        right = gold is not None and type(answer) is type(gold) and answer == gold
        out['f1'] = None if gold is None else float(right)
        if kind == 'yes' and right and 'citations' in reply:
            c = citation_scores(*({'yes': {names.reference(r) for r in refs.get('yes', ())}}
                                  for refs in (reply['citations'], question['papers'])))
            out.update(citationPrecision=c['precision'], citationRecall=c['recall'])
    else:
        if type(answer) is int:             # a count where names were asked for
            return {**out, 'outcome': 'wrong', 'f1': None if gold is None else 0.0}
        if not isinstance(answer, list):
            raise IntegrityError(f"{question['id']}: the answer must be a list")
        def meant(x):
            return x if kind == 'taxa' or SKELETON.fullmatch(x) else names.entity(kind, x)
        wanted, ignored = set(map(meant, gold or ())), set(map(meant, question.get('ignore', ())))
        items = {item: names.entity(kind, item, wanted | ignored) for item in answer}
        found = set(items.values()) - ignored
        out['unknown'] = sum(x.startswith('unknown:') for x in found - wanted)
        right = gold is not None
        if right:
            s = set_scores(wanted, found)
            out.update(precision=s['precision'], recall=s['recall'], f1=s['f1'])
            right = s['exact']
            if 'citations' in reply:
                cited = {x: set() for x in found}
                for item, refs in reply['citations'].items():
                    entity = items.get(item) or names.entity(kind, item, wanted)
                    if entity in cited:
                        cited[entity] |= {names.reference(r) for r in refs}
                c = citation_scores(cited, {meant(x): refs for x, refs in question['papers'].items()})
                out.update(citationPrecision=c['precision'], citationRecall=c['recall'])
        else:
            out['f1'] = None
    return {**out, 'outcome': 'correct' if right else 'wrong'}


def score_all(questions, replies, names):
    """Scores per question, in the order of `questions`. Every question needs one reply."""
    by_id = {r['id']: r for r in replies}
    if len(by_id) != len(replies) or set(by_id) != {q['id'] for q in questions}:
        raise IntegrityError('The answer file must hold every question exactly once')
    return [score_one(q, by_id[q['id']], names) for q in questions]


def summarize(scores, questions):
    """Means per type and for all. A mean is over the questions that have the score; how many
    these are is given for citations, because a system may cite only sometimes."""
    answerable = {q['id']: q['gold'] is not None for q in questions}
    out = {}
    for type_ in (*dict.fromkeys(s['type'] for s in scores), 'all'):
        mine = [s for s in scores if type_ in (s['type'], 'all')]
        row = {'questions': len(mine)}
        for field in ('f1', 'precision', 'recall', 'citationPrecision', 'citationRecall'):
            row[field], n = average(mine, field)
            if field == 'citationPrecision':
                row['withCitations'] = n
        row['unknownItems'] = sum(s['unknown'] for s in mine)
        row['unreadable'] = sum(s['unreadable'] for s in mine)
        row['abstention'] = abstention_scores((answerable[s['id']], s['outcome']) for s in mine)
        out[type_] = {k: round(v, 3) if isinstance(v, float) else v for k, v in row.items()}
    return out


def points(score):
    """F1; for a question without an answer 1 when the system said so, else 0."""
    if 'points' in score:       # from over_runs
        return score['points']
    return float(score['outcome'] == 'abstained') if score['f1'] is None else score['f1']


def over_runs(runs):
    """The scores of several runs of one system -> one row per question, with the mean of its points.
    A model does not repeat itself exactly, not even at temperature 0."""
    if len({tuple(s['id'] for s in run) for run in runs}) != 1:
        raise IntegrityError('Every run must be scored on the same questions')
    return [{**rows[0], 'points': sum(map(points, rows)) / len(rows)} for rows in zip(*runs)]


def compare_systems(first, second, answerable_only=False):
    """Paired difference in points, by subject. A system that never answers does well on the
    questions without an answer, so look at the questions that have one as well."""
    if [a['id'] for a in first] != [b['id'] for b in second]:
        raise IntegrityError('The two systems must be scored on the same questions')
    pairs = [(a, b) for a, b in zip(first, second) if not answerable_only or a['f1'] is not None]
    return compare([points(a) for a, _ in pairs], [points(b) for _, b in pairs],
                   [a['subject'] for a, _ in pairs]) if pairs else None


# --- command line ------------------------------------------------------------

def read_lines(path):
    with open(path, encoding='utf-8') as fh:
        return [json.loads(line) for line in fh if line.strip()]


def write_lines(path, rows):
    path = Path(path)
    if path.exists():
        raise IntegrityError(f'{path.name} exists; choose another name')
    path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8', newline='\n')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('questions', 'run', 'score'))
    parser.add_argument('--questions', type=Path, required=True, help='JSON Lines; written by `questions`')
    parser.add_argument('--answers', type=Path, nargs='+',
                        help='JSON Lines; written by `run`, read by `score`: one file for each run of the system')
    parser.add_argument('--against', type=Path, nargs='+', help='score: the runs of a second system to compare with')
    parser.add_argument('--system', choices=('gold', 'guess', 'lookup'), help='run: which reference system')
    parser.add_argument('--per-type', type=int, default=10)
    parser.add_argument('--first', nargs=2, type=int, metavar=('A', 'B'),
                        help='only the first rows of each pool, e.g. 48 32')
    parser.add_argument('--trial', action='store_true', help='questions: only about plants outside the pilot')
    parser.add_argument('--benchmark', action='store_true', help='questions: group G of the benchmark')
    args = parser.parse_args(argv)
    if (args.trial or args.benchmark) and args.first or args.trial and args.benchmark:
        parser.error('--trial and --benchmark need all plants of the sheet, without --first, and exclude each other')
    if (args.command != 'questions' and not args.answers) or (args.command == 'run' and not args.system):
        parser.error('run needs --system and --answers; score needs --answers')
    if args.command == 'run' and len(args.answers) > 1:
        parser.error('run writes one file')
    plan, facts, others = gq.load(True, args.first)
    if args.command == 'questions':
        twins = twin_groups(plan)
        if args.benchmark:
            questions = draw_benchmark(facts, others, twins, load_pilot(), load_trial_plants(twins))
        else:
            questions = draw(facts, others, twins, args.per_type,
                             plants=load_trial_plants(twins) if args.trial else None)
        write_lines(args.questions, questions)
        result = collections.Counter(q['type'] for q in questions)
    else:
        questions = read_lines(args.questions)
    if args.command == 'run':
        replies = (answer_gold(questions) if args.system == 'gold' else answer_guess(questions, facts)
                   if args.system == 'guess' else answer_lookup(questions, facts, other_names()))
        write_lines(args.answers[0], replies)
        result = {'answers': len(replies)}
    elif args.command == 'score':
        names = load_names(facts)
        def scored(paths):
            return [score_all(questions, read_lines(p), names) for p in paths]

        def report(paths, runs):
            return [{'file': p.name, 'points': round(sum(map(points, run)) / len(run), 3), 'scores': summarize(run, questions)}
                    for p, run in zip(paths, runs)]
        runs = scored(args.answers)
        result = {'layer2Plan': plan.fingerprint, 'runs': report(args.answers, runs)}
        if args.against:
            other_runs = scored(args.against)
            first, second = over_runs(runs), over_runs(other_runs)
            result['against'] = report(args.against, other_runs)
            result['difference'] = {'all': compare_systems(first, second),
                                    'withAnAnswer': compare_systems(first, second, answerable_only=True)}
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
