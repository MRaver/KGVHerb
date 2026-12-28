"""Question group G of docs/BENCHMARK_DESIGN.md: candidates, answers, and the same in Cypher.

An answer is the set of FOUND_IN records behind it, {(InChIKey, taxon id): papers}. The
entities asked for are read off those records, and the papers are what a citation is checked
against. Every answer is computed twice: in Python from an offline plan and the ontology file,
and in Cypher on the imported snapshot; `check` compares both. That finds slips in either
one, not a badly chosen definition: a person has to read the definitions.

A question is settled when none of these changes its answer: merging stereoisomers; leaving out
records whose paper names another species only; leaving out the class labels of compounds that
NPClassifier puts in several classes at once (it calls glucose a flavone too); and putting a
plant that has no VHO class yet into the family asked about.

    counts   offline: how many candidates each type has, how many are settled, and how far a
             guess gets that names the commonest compounds or plants
    check    read-only, as kgv_reader (KGV_NEO4J_READER_PASSWORD): Cypher against Python
    examples offline: a few settled questions with their answers, for reading, not a benchmark

G1b, G1c and G5 need the chemical classes of an extended plan (vietherb_layer2.build --extended).
"""
import argparse
import collections
import csv
import heapq
import json
import os
import random
import re
import time
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

from rdflib import RDFS, Graph as RdfGraph

from vietherb_enrichment.acquire import _hashes
from vietherb_enrichment.vho_taxa import VHO_NS, rank_heuristic
from vietherb_ontology.pipeline import IntegrityError

from .feasibility import _dump, short_name
from .metrics import set_scores

ROOT = Path(__file__).resolve().parents[2]
ONTOLOGY = ROOT / 'src/VHO.owl'
PAPERS = ROOT / 'data/derived/pilot-papers-20261228.tsv'
SEED = 20261228
MAX_DEPTH = 8        # of VHO's subclass tree, with room to spare
MIN_FAMILY = 10      # plants: in a small family, naming all of them would score well
MAX_GUESS = 5        # items


@dataclass(frozen=True)
class Template:
    question: str       # Vietnamese wording, a draft for the user to review. It has to say
                        # that the answer is what this KG holds, and whose classes it uses.
    asks_for: str       # 'compounds', 'taxa' or 'number'
    sizes: tuple        # smallest and largest answer worth asking for
    about: str          # the parameter the question is about: unit of the dev/test split
    cypher: str


# Every query returns the records behind the answer: compound, taxon, papers.
IN_SNAPSHOT = "<-[:INCLUDES]-(:L2Snapshot {key:$snapshot, state:'VALIDATED'})"
RECORDS = f'''MATCH (a)<-[:EVIDENCE_FOR]-(e:Evidence)-[:CITES]->(r:Reference)
WHERE EXISTS {{ (e){IN_SNAPSHOT} }}'''
RETURN = 'RETURN c.id AS compound, t.id AS taxon, collect(DISTINCT r.id) AS papers'
OF_TAXON = "MATCH (t:Taxon {id:$taxon})<-[:OBJECT]-(a:Assertion {type:'FOUND_IN'})-[:SUBJECT]->(c:Compound)"
OF_COMPOUND = "MATCH (c:Compound {id:$compound})<-[:SUBJECT]-(a:Assertion {type:'FOUND_IN'})-[:OBJECT]->(t:Taxon)"


def _below(variable):
    """The VHO class $vho is `variable` or an ancestor of it, by the triples of layer 1."""
    return f'''MATCH (:RdfTerm {{key:{variable}.termKey}})
  ((child:RdfTerm)<-[:SUBJECT]-(s:RdfTriple)-[:OBJECT]->(parent:RdfTerm)
   WHERE EXISTS {{ (s)-[:PREDICATE]->(:RdfTerm {{iri:'{RDFS.subClassOf}'}}) }}
     AND EXISTS {{ (s)<-[:ASSERTS]-(:ImportSnapshot {{state:'VALIDATED'}}) }}){{0,{MAX_DEPTH}}}
  (:RdfTerm {{iri:$vho}})'''


def _stated(variable):
    return f'EXISTS {{ ({variable})<-[:EVIDENCE_FOR]-(:Evidence){IN_SNAPSHOT} }}'


OF_CLASS = f'''{OF_TAXON}
WHERE EXISTS {{ MATCH (c)<-[:SUBJECT]-(k:Assertion {{type:'HAS_CHEMICAL_CLASS'}})
  -[:OBJECT]->(:ChemicalClass {{id:$class}}) WHERE {_stated('k')} }}
{RECORDS}
{RETURN}'''

TEMPLATES = {
    'G1a': Template('Theo KGVHerb, bài báo có DOI {paper} ghi nhận những chất nào trong cây {taxon}?',
                    'compounds', (2, 10), 'taxon',
                    f'{OF_TAXON}\n{RECORDS} AND r.id = $paper\n{RETURN}'),
    'G1b': Template('Theo KGVHerb, những chất nào thuộc nhóm {class} (phân loại NPClassifier) '
                    'được ghi nhận trong cây {taxon}?',
                    'compounds', (2, 10), 'taxon', OF_CLASS),
    'G1c': Template('Theo KGVHerb, những chất nào thuộc nhóm {vho} (phân loại VHO) '
                    'được ghi nhận trong cây {taxon}?',
                    'compounds', (2, 10), 'taxon', f'''{OF_TAXON}
WHERE EXISTS {{ MATCH (c)<-[:SUBJECT]-(k:Assertion {{type:'HAS_CHEMICAL_CLASS'}})-[:OBJECT]->
  (:ChemicalClass)<-[:SUBJECT]-(m:Assertion {{type:'CLASS_MAPPED_TO'}})-[:OBJECT]->(v:VhoClass)
  WHERE {_stated('k')} AND {_stated('m')}
  {_below('v')} }}
{RECORDS}
{RETURN}'''),
    'G2': Template('Theo KGVHerb, chất {compound} được ghi nhận ở những cây nào?',
                   'taxa', (2, 5), 'compound', f'{OF_COMPOUND}\n{RECORDS}\n{RETURN}'),
    'G3': Template('Theo KGVHerb, những chất nào được ghi nhận ở cả hai cây {first} và {second}?',
                   'compounds', (1, 5), 'first', f'''MATCH (x:Taxon {{id:$first}}), (y:Taxon {{id:$second}})
MATCH (x)<-[:OBJECT]-(:Assertion {{type:'FOUND_IN'}})-[:SUBJECT]->(c:Compound)
WHERE EXISTS {{ (c)<-[:SUBJECT]-(:Assertion {{type:'FOUND_IN'}})-[:OBJECT]->(y) }}
WITH DISTINCT c, x, y
MATCH (c)<-[:SUBJECT]-(a:Assertion {{type:'FOUND_IN'}})-[:OBJECT]->(t:Taxon) WHERE t IN [x, y]
{RECORDS}
WITH c, t, collect(DISTINCT r.id) AS papers
WITH c, collect({{taxon:t.id, papers:papers}}) AS rows WHERE size(rows) = 2
UNWIND rows AS row
RETURN c.id AS compound, row.taxon AS taxon, row.papers AS papers'''),
    'G4': Template('Theo KGVHerb, những cây nào thuộc họ {vho} (phân loại VHO) được ghi nhận có chất {compound}?',
                   'taxa', (2, 5), 'compound', f'''{OF_COMPOUND}
WHERE EXISTS {{ MATCH (t)<-[:SUBJECT]-(m:Assertion {{type:'MAPPED_TO'}})-[:OBJECT]->(v:VhoClass)
  WHERE {_stated('m')}
  {_below('v')} }}
{RECORDS}
{RETURN}'''),
    'G5': Template('Theo KGVHerb, có bao nhiêu chất thuộc nhóm {class} (phân loại NPClassifier) '
                   'được ghi nhận trong cây {taxon}?',
                   'number', (5, 50), 'taxon', OF_CLASS),
    'G6': Template('Theo KGVHerb, các bài báo ghi nhận chất {compound} trong cây {taxon} còn ghi nhận '
                   'những chất nào khác trong cây này?',
                   'compounds', (2, 10), 'taxon', f'''MATCH (t:Taxon {{id:$taxon}})
MATCH (t)<-[:OBJECT]-(b:Assertion {{type:'FOUND_IN'}})-[:SUBJECT]->(:Compound {{id:$compound}})
MATCH (b)<-[:EVIDENCE_FOR]-(k:Evidence)-[:CITES]->(paper:Reference)
WHERE EXISTS {{ (k){IN_SNAPSHOT} }}
WITH t, collect(DISTINCT paper) AS cited
MATCH (t)<-[:OBJECT]-(a:Assertion {{type:'FOUND_IN'}})-[:SUBJECT]->(c:Compound)
WHERE c.id <> $compound
{RECORDS} AND r IN cited
{RETURN}'''),
}


def ancestors(graph):
    """{VHO class IRI: itself and everything above it} from the ontology file."""
    parents = collections.defaultdict(set)
    for child, parent in graph.subject_objects(RDFS.subClassOf):
        parents[str(child)].add(str(parent))
    out = {}

    def up(node):
        if node not in out:
            out[node] = {node}.union(*(up(p) for p in parents.get(node, ())))
        return out[node]
    for node in list(parents):
        up(node)
    return out


class Facts:
    """The records of a plan, by plant and by compound. `keep(taxon id, reference id)` drops
    a record, for instance when its paper names another species only. With `merge`, a compound
    is its InChIKey skeleton: all stereoisomers count as one. With `one_label`, a chemical
    class counts only if it is the compound's only label at that level of NPClassifier. With
    `any_family`, a plant without a VHO class belongs to every family."""

    def __init__(self, plan, above, keep=None, merge=False, one_label=False, any_family=False):
        self.form = skeleton if merge else str
        entity = {e['key']: e for e in plan.entities}
        ends = {a['key']: (a['type'], entity[a['subjectKey']], entity[a['objectKey']])
                for a in plan.assertions}
        self.papers = collections.defaultdict(set)
        for e in plan.evidences:
            type_, compound, taxon = ends[e['assertionKey']]
            if type_ == 'FOUND_IN' and e['citesKey']:
                paper = entity[e['citesKey']]['id']
                if keep is None or keep(taxon['id'], paper):
                    self.papers[self.form(compound['id']), taxon['id']].add(paper)
        self.of_taxon, self.of_compound = collections.defaultdict(set), collections.defaultdict(set)
        for compound, taxon in self.papers:
            self.of_taxon[taxon].add(compound)
            self.of_compound[compound].add(taxon)
        self.name = {e['id']: e['scientificName'] for e in plan.entities
                     if e['kind'] == 'Taxon' and 'scientificName' in e}
        self.doi = {e['id']: e['doi'][0] for e in plan.entities
                    if e['kind'] == 'Reference' and e['doi']}
        self.classes = collections.defaultdict(set)        # compound -> ChemicalClass ids
        self.vho = collections.defaultdict(set)            # taxon or compound -> VHO IRIs above
        mapped = {s['id']: above.get(o['id'], {o['id']}) for t, s, o in ends.values()
                  if t in ('MAPPED_TO', 'CLASS_MAPPED_TO')}
        self.named_like_a_class = {o['id'] for t, _, o in ends.values() if t == 'CLASS_MAPPED_TO'}
        for type_, s, o in ends.values():
            if type_ == 'HAS_COMPOUND_NAME':
                self.name[self.form(s['id'])] = o['text']
            elif type_ == 'HAS_CHEMICAL_CLASS':
                self.classes[self.form(s['id'])].add(o['id'])
            elif type_ == 'MAPPED_TO':
                self.vho[s['id']] |= mapped[s['id']]
        self.in_any_family = {t for t in self.of_taxon if t not in mapped} if any_family else set()
        for compound, labels in self.classes.items():
            if one_label:
                at_level = collections.Counter(k.split(':')[1] for k in labels)
                labels = self.classes[compound] = {k for k in labels if at_level[k.split(':')[1]] == 1}
            self.vho[compound].update(*(mapped.get(k, ()) for k in labels))

    def records(self, type_, p):
        """The answer of one question, as the records behind it."""
        if type_ in ('G2', 'G4'):
            c = self.form(p['compound'])
            taxa = {t for t in self.of_compound[c]
                    if type_ == 'G2' or p['vho'] in self.vho[t] or t in self.in_any_family}
            return {(c, t): self.papers[c, t] for t in taxa}
        if type_ == 'G3':
            both = self.of_taxon[p['first']] & self.of_taxon[p['second']]
            return {(c, t): self.papers[c, t] for c in both for t in (p['first'], p['second'])}
        found = {(c, p['taxon']): self.papers[c, p['taxon']] for c in self.of_taxon[p['taxon']]}
        if type_ == 'G1a':
            return {pair: {p['paper']} for pair, papers in found.items() if p['paper'] in papers}
        if type_ == 'G1c':
            return {pair: x for pair, x in found.items() if p['vho'] in self.vho[pair[0]]}
        if type_ == 'G6':
            c = self.form(p['compound'])
            cited = self.papers.get((c, p['taxon']), set())
            return {pair: x & cited for pair, x in found.items() if pair[0] != c and x & cited}
        return {pair: x for pair, x in found.items() if p['class'] in self.classes[pair[0]]}

    def readable(self, compounds):
        """All of them have a name a person might type."""
        return all(short_name(self.name.get(c, '')) for c in compounds)

    def candidates(self):
        """{type: parameters of every question with an answer of the wanted size}.

        G2, G4 and G6 ask about compounds with a short name, G3 about two plants of one VHO
        family, G4 about families with at least MIN_FAMILY plants.
        G1c asks only about VHO classes that an NPClassifier name matches directly: a wider
        class also holds compounds whose NPClassifier class has no counterpart in VHO, and
        the answer would miss them."""
        out = {t: [] for t in TEMPLATES}
        reported = collections.defaultdict(set)     # (taxon, paper) -> compounds
        for (c, t), papers in self.papers.items():
            for r in papers:
                reported[t, r].add(c)
        out['G1a'] = [{'taxon': t, 'paper': r} for (t, r), cs in reported.items()
                      if r in self.doi and fits('G1a', len(cs))]
        out['G6'] = [{'compound': c, 'taxon': t} for (c, t), papers in self.papers.items()
                     if self.readable([c]) and fits('G6', len(set().union(*(reported[t, r] for r in papers))) - 1)]
        in_class = collections.Counter((t, k) for c, t in self.papers for k in self.classes[c]
                                       if k.startswith('npclassifier:class:'))
        in_vho = collections.Counter((t, k) for c, t in self.papers for k in self.vho[c]
                                     if k in self.named_like_a_class)
        for type_, key, size in (('G1b', 'class', in_class), ('G5', 'class', in_class),
                                 ('G1c', 'vho', in_vho)):
            out[type_] = [{'taxon': t, key: k} for (t, k), n in size.items() if fits(type_, n)]
        asked = [c for c in self.of_compound if self.readable([c])]
        out['G2'] = [{'compound': c} for c in asked if fits('G2', len(self.of_compound[c]))]
        family = {t: {v for v in self.vho[t] if v.startswith(VHO_NS)
                      and rank_heuristic(v[len(VHO_NS):]) == 'family'} for t in self.of_taxon}
        large = {v for v, n in collections.Counter(v for vs in family.values() for v in vs).items()
                 if n >= MIN_FAMILY}
        for c in asked:
            size = collections.Counter(v for t in self.of_compound[c] for v in family[t] & large)
            out['G4'] += [{'compound': c, 'vho': v} for v, n in size.items() if fits('G4', n)]
        out['G3'] = [{'first': x, 'second': y} for x, y in combinations(sorted(self.of_taxon), 2)
                     if family[x] & family[y] and fits('G3', len(self.of_taxon[x] & self.of_taxon[y]))]
        return {t: sorted(ps, key=lambda p: sorted(p.items())) for t, ps in out.items()}

    def label(self, value):
        if value.startswith(VHO_NS):
            return value[len(VHO_NS):].replace('_', ' ')
        return self.doi.get(value) or self.name.get(value) or value.rsplit(':', 1)[-1]


def skeleton(inchikey):
    """The first InChIKey block: the same for all stereoisomers."""
    return inchikey[:14]


def fits(type_, size):
    low, high = TEMPLATES[type_].sizes
    return low <= size <= high


def answer(type_, records):
    """What the question asks for, read off its records."""
    asks = TEMPLATES[type_].asks_for
    if asks == 'taxa':
        return sorted({t for _, t in records})
    compounds = sorted({c for c, _ in records})
    return len(compounds) if asks == 'number' else compounds


def settled(type_, p, facts, others):
    """The question has the same answer in every Facts of `others`. Two stereoisomers in one
    answer make it unsettled, because merging them makes the answer shorter."""
    def seen(source):
        found = answer(type_, source.records(type_, p))
        return sorted(map(skeleton, found)) if TEMPLATES[type_].asks_for == 'compounds' else found
    expected = seen(facts)
    return all(seen(other) == expected for other in others)


def guess(type_, p, facts, k):
    """An answer that looks nothing up: within the class or family the question names, the k
    compounds that most plants have, or the k plants with most compounds."""
    if TEMPLATES[type_].asks_for == 'taxa':
        scope, table = facts.of_taxon, facts.vho
    else:
        scope, table = facts.of_compound, facts.vho if 'vho' in p else facts.classes
    wanted = p.get('vho') or p.get('class')
    pool = (x for x in scope if wanted is None or wanted in table[x])
    return heapq.nsmallest(k, pool, key=lambda x: (-len(scope[x]), x))


def guess_score(type_, questions, facts):
    """Mean F1 of the best such guess over all questions of a type, k from 1 to MAX_GUESS. For
    numbers: the share of questions that the commonest number answers."""
    gold = [answer(type_, facts.records(type_, p)) for p in questions]
    if not gold:
        return None
    if TEMPLATES[type_].asks_for == 'number':
        return round(max(collections.Counter(gold).values()) / len(gold), 2)
    guesses = [guess(type_, p, facts, MAX_GUESS) for p in questions]
    return round(max(sum(set_scores(g, x[:k])['f1'] for g, x in zip(gold, guesses)) / len(gold)
                     for k in range(1, MAX_GUESS + 1)), 2)


def require_snapshot(session, key):
    found = session.execute_read(lambda tx: [r['state'] for r in tx.run(
        'MATCH (s:L2Snapshot {key:$key}) RETURN s.state AS state', key=key)])
    if found != ['VALIDATED']:
        raise IntegrityError('The database has no VALIDATED snapshot of this plan')


def ask_database(session, type_, params, snapshot):
    rows = session.execute_read(lambda tx: [dict(r) for r in tx.run(
        TEMPLATES[type_].cypher, snapshot=snapshot, **params)])
    records = {(r['compound'], r['taxon']): set(r['papers']) for r in rows}
    if len(records) != len(rows):
        raise IntegrityError('The query returned a record twice')
    return records


def sample(candidates, per_type, seed=SEED):
    rng = random.Random(seed)
    return {t: rng.sample(ps, min(per_type, len(ps))) for t, ps in candidates.items()}


def check(facts, session, snapshot, chosen):
    """Per type: questions asked, those whose records differ, and the slowest query."""
    out = {}
    for type_, questions in chosen.items():
        differ, slowest = [], 0.0
        for p in questions:
            start = time.perf_counter()
            got = ask_database(session, type_, p, snapshot)
            slowest = max(slowest, time.perf_counter() - start)
            if got != facts.records(type_, p):
                differ.append(p)
        out[type_] = {'asked': len(questions), 'different': len(differ), 'examples': differ[:3],
                      'slowestSeconds': round(slowest, 3)}
    return out


def local_id(entity_id):
    return entity_id.split(':', 1)[1]


def papers_naming_the_species(path=PAPERS):
    """{(taxon QID, paper QID)}: the title or abstract names the species, by the automatic
    check of docs/PAPER_SPECIES_CHECK.md."""
    with open(path, encoding='utf-8', newline='') as fh:
        return {(r['qid'], r['reference']) for r in csv.DictReader(fh, delimiter='\t')
                if r['kind'] == 'own'}


def load(extended, limits=None):
    """(plan, Facts, the other Facts a settled question must agree with) of the sheet species,
    or of the first `limits` = (A, B) rows of each pool."""
    from vietherb_layer2.build import build_plan
    csv.field_size_limit(1 << 30)
    with open(ROOT / 'data/annotation/book-names-sheet-v2.csv', encoding='utf-8-sig', newline='') as fh:
        rows = [r for r in csv.DictReader(fh)
                if limits is None or int(r['rank']) <= dict(zip('AB', limits))[r['pool']]]
    plan, _ = build_plan(sorted((r['qid'] for r in rows), key=lambda q: int(q[1:])), extended=extended)
    above, named = ancestors(RdfGraph().parse(ONTOLOGY)), papers_naming_the_species()
    supported = Facts(plan, above, lambda taxon, paper: (local_id(taxon), local_id(paper)) in named)
    return plan, Facts(plan, above), (supported, *(Facts(plan, above, **{change: True})
                                                   for change in ('merge', 'one_label', 'any_family')))


def add_names(facts):
    """Compound names for a plan without them: G2 and G4 ask about named compounds only."""
    from vietherb_enrichment.wikidata_names import _csv, _lotus_inputs
    from vietherb_layer2.build import LOTUS_MANIFEST

    from .feasibility import compound_fields
    paths, _ = _lotus_inputs(LOTUS_MANIFEST)
    names, _ = compound_fields(_csv(paths['metadata']), set(facts.of_compound))
    facts.name.update({c: n for c, n in names.items() if n})


def with_short_names(type_, questions, facts):
    """Those whose answer lists no compound without a short name."""
    if TEMPLATES[type_].asks_for != 'compounds':
        return questions
    return [p for p in questions if facts.readable(answer(type_, facts.records(type_, p)))]


def summary(candidates, facts, others):
    """Per type: candidates, those that are settled, those of them with short names only in
    the answer, how many plants or compounds the last ones are about, what a guess scores on
    them, and the mean size of the answers of all candidates and of the last ones."""
    def mean_size(type_, questions):
        sizes = [x if isinstance(x, int) else len(x)
                 for x in (answer(type_, facts.records(type_, p)) for p in questions)]
        return round(sum(sizes) / len(sizes), 1) if sizes else None
    out = {}
    for type_, questions in candidates.items():
        kept = [p for p in questions if settled(type_, p, facts, others)]
        good = with_short_names(type_, kept, facts)
        out[type_] = {'candidates': len(questions), 'settled': len(kept),
                      'settledWithShortNames': len(good),
                      'subjects': len({p[TEMPLATES[type_].about] for p in good}),
                      'guessScore': guess_score(type_, good, facts),
                      'meanAnswerSize': [mean_size(type_, questions), mean_size(type_, good)]}
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('counts', 'check', 'examples'))
    parser.add_argument('--id', help='also write the result to data/profiles/<id>.json')
    parser.add_argument('--first', nargs=2, type=int, metavar=('A', 'B'),
                        help='only the first rows of each pool, e.g. 48 32')
    parser.add_argument('--per-type', type=int, default=40)
    parser.add_argument('--extended-snapshot', action='store_true',
                        help='check: the database holds the extended plan')
    args = parser.parse_args(argv)
    if args.id and not re.fullmatch('[a-z0-9-]+', args.id):
        raise IntegrityError('Id must be lowercase letters, digits and dashes')
    if args.command == 'check' and args.first:
        raise IntegrityError('A snapshot is checked against its whole plan')
    plan, facts, others = load(args.command != 'check' or args.extended_snapshot, args.first)
    if args.command == 'check' and not args.extended_snapshot:
        add_names(facts)
    candidates = facts.candidates()
    if args.command == 'counts':
        result = {'types': summary(candidates, facts, others)}
    elif args.command == 'examples':
        result = {'seed': SEED, 'questions': []}
        good = {t: with_short_names(t, [p for p in ps if settled(t, p, facts, others)], facts)
                for t, ps in candidates.items()}
        for type_, questions in sample(good, args.per_type).items():
            for p in questions:
                records = facts.records(type_, p)
                found = answer(type_, records)
                result['questions'].append({
                    'type': type_, 'parameters': p,
                    'question': TEMPLATES[type_].question.format(**{k: facts.label(v) for k, v in p.items()}),
                    'answer': found if isinstance(found, int) else [facts.label(x) for x in found],
                    'papers': sorted({facts.label(r) for papers in records.values() for r in papers})})
    else:
        from neo4j import READ_ACCESS, GraphDatabase

        from vietherb_layer2.writer import snapshot_key
        password = os.environ.get('KGV_NEO4J_READER_PASSWORD')
        if not password:
            raise IntegrityError('KGV_NEO4J_READER_PASSWORD is not set')
        # Without chemical classes G1b, G1c and G5 have no candidates.
        chosen = {t: ps for t, ps in sample(candidates, args.per_type).items() if ps}
        key = snapshot_key(plan)
        with GraphDatabase.driver('bolt://127.0.0.1:7687', auth=('kgv_reader', password),
                                  connection_timeout=5) as driver, \
                driver.session(database='vietherb-test', default_access_mode=READ_ACCESS) as session:
            require_snapshot(session, key)
            result = {'snapshot': key, 'seed': SEED, 'types': check(facts, session, key, chosen)}
    result = {'inputs': {'layer2Plan': plan.fingerprint, 'firstRanksOfEachPool': args.first,
                         'ontologySha256': _hashes(ONTOLOGY)['sha256'],
                         'pilotPapersSha256': _hashes(PAPERS)['sha256']}, **result}
    if args.id:
        _dump(ROOT / 'data/profiles' / f'{args.id}.json', result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
