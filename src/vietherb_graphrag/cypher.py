"""Text-to-Cypher for question group G: a flat graph, and the program that runs a model's query on it.

The flat graph holds the records of lookup.py in the shape that lists.CYPHER shows to the model:
plants joined to compounds, with the DOI on the relationship. It has no provenance nodes, so it is
a copy for this baseline only. It gets a database of its own, away from the validated layers.

    plan      offline: size and fingerprint of the flat graph, and what an administrator has to run
    load      writes the flat graph into the empty database vietherb-flat. Needs --write
    check     read-only: the database holds that graph, and the right query of every question type
              gives the answer of vietherb_benchmark.graph_questions
    finish    read-only: replies of list-cypher (queries) -> answers

The queries come from a model and are not trusted: a query with a word that may write, call a
procedure or load a file is refused, the rest runs as kgv_reader in a read transaction with a time
limit. A refused or failing query is an unreadable reply, like a plan that breaks the rules. Names
in quotes are looked up as in list-graph, so that a synonym or a capital letter costs neither
system the answer.
"""
import argparse
import collections
import json
import os
import re
from pathlib import Path

from vietherb_benchmark.graph_questions import answer
from vietherb_enrichment.vho_taxa import VHO_NS, rank_heuristic
from vietherb_ontology.pipeline import IntegrityError, digest

from .lookup import FILTERS, Lookup, UnknownName
from .run import read_lines, write_lines

DATABASE = 'vietherb-flat'
SECONDS = 30        # for a query of a model
MOST_ROWS = 10_000
BATCH = 500
SETUP = [f'CREATE DATABASE `{DATABASE}` IF NOT EXISTS WAIT;',
         f'GRANT ACCESS ON DATABASE `{DATABASE}` TO kgv_read;',
         f'GRANT MATCH {{*}} ON GRAPH `{DATABASE}` TO kgv_read;']

QUOTED = re.compile(r"'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\"|`[^`]*`|//[^\n]*|/\*.*?\*/", re.DOTALL)
REFUSED = re.compile(r'\b(?:CREATE|INSERT|MERGE|DELETE|DETACH|SET|REMOVE|DROP|ALTER|LOAD|FOREACH|USE|SHOW|'
                     r'TERMINATE|GRANT|DENY|REVOKE|CALL(?!\s*[({])|\w+(?:\s*\.\s*\w+)+\s*\()', re.IGNORECASE)

# The slotted runtime: see vietherb_ontology.neo4j_io.
WRITE = {label: f'CYPHER runtime=slotted UNWIND $rows AS row CREATE (n:{label}) SET n = row'
         for label in ('Plant', 'Compound', 'Class')}
WRITE['HAS_COMPOUND'] = '''CYPHER runtime=slotted UNWIND $rows AS row
MATCH (p:Plant {name:row.plant}) MATCH (c:Compound {name:row.compound})
CREATE (p)-[:HAS_COMPOUND {doi:row.doi}]->(c)'''
WRITE['IN_CLASS'] = '''CYPHER runtime=slotted UNWIND $rows AS row
MATCH (c:Compound {name:row.compound}) MATCH (k:Class {name:row.class})
CREATE (c)-[:IN_CLASS]->(k)'''
READ = {**{label: f'MATCH (n:{label}) RETURN properties(n) AS row' for label in ('Plant', 'Compound', 'Class')},
        'HAS_COMPOUND': 'MATCH (p:Plant)-[r:HAS_COMPOUND]->(c:Compound) '
                        'RETURN {plant:p.name, compound:c.name, doi:r.doi} AS row',
        'IN_CLASS': 'MATCH (c:Compound)-[:IN_CLASS]->(k:Class) RETURN {compound:c.name, class:k.name} AS row'}

OF_CLASS = 'MATCH (:Plant {{name:$taxon}})-[:HAS_COMPOUND]->(c:Compound)-[:IN_CLASS]->(:Class {{name:${}}}) RETURN {}'
# What a model should write; the parameters are the names in the question.
RIGHT = {
    'G1a': 'MATCH (:Plant {name:$taxon})-[:HAS_COMPOUND {doi:$paper}]->(c:Compound) RETURN DISTINCT c.name',
    'G1b': OF_CLASS.format('class', 'DISTINCT c.name'),
    'G1c': OF_CLASS.format('vho', 'DISTINCT c.name'),
    'G2': 'MATCH (:Compound {name:$compound})<-[:HAS_COMPOUND]-(p:Plant) RETURN DISTINCT p.name',
    'G3': 'MATCH (:Plant {name:$first})-[:HAS_COMPOUND]->(c:Compound)<-[:HAS_COMPOUND]-(:Plant {name:$second}) '
          'RETURN DISTINCT c.name',
    'G4': 'MATCH (:Compound {name:$compound})<-[:HAS_COMPOUND]-(p:Plant {family:$vho}) RETURN DISTINCT p.name',
    'G5': OF_CLASS.format('class', 'count(DISTINCT c)'),
    'G6': 'MATCH (p:Plant {name:$taxon})-[one:HAS_COMPOUND]->(:Compound {name:$compound}) '
          'MATCH (p)-[other:HAS_COMPOUND]->(c:Compound) WHERE other.doi = one.doi AND c.name <> $compound '
          'RETURN DISTINCT c.name'}


class BadQuery(ValueError):
    pass


def flat(facts):
    """{label or relationship type: rows}. A name stands for one entity of its label, except that
    NPClassifier and VHO classes with the same name become one."""
    def family(plant):
        found = {facts.label(v) for v in facts.vho[plant]
                 if v.startswith(VHO_NS) and rank_heuristic(v[len(VHO_NS):]) == 'family'}
        if len(found) > 1:
            raise IntegrityError(f'{plant} is in several families')
        return {'family': found.pop()} if found else {}
    classes = {c: {facts.label(k) for k in facts.classes.get(c, set()) | facts.vho.get(c, set())}
               for c in facts.of_compound}
    graph = {
        'Plant': [{'name': facts.label(t), **family(t)} for t in facts.of_taxon],
        'Compound': [{'name': facts.label(c)} for c in facts.of_compound],
        'Class': [{'name': name} for name in set().union(*classes.values())],
        'HAS_COMPOUND': [{'plant': facts.label(t), 'compound': facts.label(c), 'doi': facts.label(paper)}
                         for (c, t), papers in facts.papers.items() for paper in papers],
        'IN_CLASS': [{'compound': facts.label(c), 'class': name} for c, names in classes.items() for name in names]}
    for label in ('Plant', 'Compound'):
        if len({row['name'] for row in graph[label]}) != len(graph[label]):
            raise IntegrityError(f'Two entities share a name: {label}')
    return {kind: in_order(rows) for kind, rows in graph.items()}


def in_order(rows):
    return sorted(rows, key=lambda row: sorted(row.items()))


# --- database ----------------------------------------------------------------

def load(session, graph):
    """Writes into an empty database only. A load that breaks off leaves a database that is no
    longer empty; it is not repaired here."""
    if session.execute_read(lambda tx: tx.run('MATCH (n) RETURN count(n) AS n').single()['n']):
        raise IntegrityError(f'{DATABASE} is not empty')
    for label in ('Plant', 'Compound', 'Class'):
        session.run(f'CREATE CONSTRAINT flat_{label.lower()}_name IF NOT EXISTS '
                    f'FOR (n:{label}) REQUIRE n.name IS UNIQUE').consume()
    for kind, rows in graph.items():
        for at in range(0, len(rows), BATCH):
            session.execute_write(lambda tx: tx.run(WRITE[kind], rows=rows[at:at + BATCH]).consume())


def same(session, graph):
    """The database holds this graph and nothing else."""
    held = {kind: in_order(session.execute_read(lambda tx: [r['row'] for r in tx.run(query)]))
            for kind, query in READ.items()}
    nodes, edges = (session.execute_read(lambda tx: tx.run(q).single()['n']) for q in
                    ('MATCH (n) RETURN count(n) AS n', 'MATCH ()-[r]->() RETURN count(r) AS n'))
    return held == graph and nodes + edges == sum(map(len, graph.values()))


def runner(session):
    """query -> its rows, each a list of values; at most MOST_ROWS of them"""
    from neo4j import unit_of_work

    @unit_of_work(timeout=SECONDS)
    def run(tx, query, parameters):
        return [record.values() for record in tx.run(query, parameters).fetch(MOST_ROWS)]
    return lambda query, parameters=None: session.execute_read(run, query, parameters or {})


def check(facts, run, chosen):
    """{type: how many questions of `chosen` the right query answers as graph_questions does}"""
    out = {}
    for type_, questions in chosen.items():
        out[type_] = collections.Counter(questions=len(questions), agree=0)
        for p in questions:
            found = answer(type_, facts.records(type_, p))
            expected = found if isinstance(found, int) else sorted(map(facts.label, found))
            got = read(run(RIGHT[type_], {k: facts.label(v) for k, v in p.items()}))
            out[type_]['agree'] += (sorted(got) if isinstance(got, list) else got) == expected
    return {type_: dict(row) for type_, row in out.items()}


# --- queries of a model ------------------------------------------------------

def without_comments(query):
    return QUOTED.sub(lambda m: ' ' if m[0][0] == '/' else m[0], query)


def refused(query):
    """The first word that may do more than read the graph, or None. Names in backticks count, text
    in quotes and comments do not. Neo4j replaces \\uXXXX before it reads a query, so that a keyword
    or the end of a string can hide in one: such a query is refused too. So is every function with
    a dot in its name (apoc, genai): this graph needs none."""
    if '\\u' in query:
        return '\\u'
    bare = QUOTED.sub(lambda m: {'`': m[0][1:-1], '/': ' '}.get(m[0][0], "''"), query)
    found = REFUSED.search(bare)
    return found and found[0]


def read(rows):
    """The answer in the first column: names, or the number when there is only that."""
    values = [v for row in rows for v in (row[0] if isinstance(row[0], list) else [row[0]])]
    values = [v.get('name') if hasattr(v, 'labels') else v for v in values]
    if len(values) == 1 and type(values[0]) is int:
        return values[0] or None
    if not all(v is None or isinstance(v, str) for v in values):
        raise BadQuery('neither names nor one number')
    if {v.strip().lower() for v in values if v} == {'not found'}:       # the query itself says it: RETURN 'not found'
        return None
    return list(dict.fromkeys(v for v in values if v)) or None


class Speller:
    """Puts the names in a query as the flat graph writes them."""

    def __init__(self, facts, other_names=None):
        self.label, self.lookup = facts.label, Lookup(facts, other_names)

    def name(self, quoted):
        if quoted[0] not in '\'"':
            return quoted
        name, meant = re.sub(r'\\(.)', r'\1', quoted[1:-1]), set()
        for field in FILTERS:
            try:
                meant |= {self.label(x) for x in self.lookup.named(field, name)}
            except UnknownName:
                pass
        return json.dumps(*meant, ensure_ascii=False) if len(meant) == 1 else quoted

    def __call__(self, query):
        """A query that changes the case of names itself is left as it is."""
        if re.search(r'\bto_?(?:lower|upper)\b|\b(?:lower|upper)\s*\(', query, re.IGNORECASE):
            return query
        return QUOTED.sub(lambda m: self.name(m[0]), query)


def finish(reply, spell, run):
    """The answer of list-cypher with its query carried out."""
    from neo4j.exceptions import Neo4jError
    if reply.get('unreadable') or 'query' not in reply:         # the model said that no query answers the question
        return reply
    query = spell(without_comments(reply['query']))      # checked and run without them
    try:
        if word := refused(query):
            raise BadQuery(f'refused: {word}')
        return {**reply, 'answer': read(run(query))}
    except BadQuery as error:
        problem = str(error)
    except Neo4jError as error:
        problem = error.code
    return {**reply, 'answer': None, 'unreadable': True, 'problem': problem}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('plan', 'load', 'check', 'finish'))
    parser.add_argument('--write', action='store_true', help='load: really write')
    parser.add_argument('--per-type', type=int, default=40, help='check: questions of each type')
    parser.add_argument('--answers', type=Path, help='finish: answers of list-cypher')
    parser.add_argument('--finished', type=Path, help='finish: new file for evaluate score')
    args = parser.parse_args(argv)
    if args.command == 'load' and not args.write:
        raise IntegrityError('load writes to Neo4j: it needs --write')
    from vietherb_benchmark import graph_questions as gq
    from vietherb_benchmark.evaluate import other_names
    _, facts, _ = gq.load(True)
    graph = flat(facts)
    result = {'database': DATABASE, 'fingerprint': digest(graph), 'rows': {k: len(v) for k, v in graph.items()}}
    if args.command == 'plan':
        result['setup'] = SETUP
    else:
        from neo4j import READ_ACCESS, WRITE_ACCESS, GraphDatabase
        writes = args.command == 'load'
        user, password = ((os.environ.get('NEO4J_USERNAME'), os.environ.get('NEO4J_PASSWORD')) if writes
                          else ('kgv_reader', os.environ.get('KGV_NEO4J_READER_PASSWORD')))
        if not user or not password:
            raise IntegrityError('The password variable of Neo4j is not set')
        with GraphDatabase.driver('bolt://127.0.0.1:7687', auth=(user, password), connection_timeout=5) as driver, \
                driver.session(database=DATABASE,
                               default_access_mode=WRITE_ACCESS if writes else READ_ACCESS) as session:
            if writes:
                load(session, graph)
            if not same(session, graph):
                raise IntegrityError(f'{DATABASE} does not hold this graph')
            result['same'] = True
            if args.command == 'check':
                result['types'] = check(facts, runner(session), gq.sample(facts.candidates(), args.per_type))
            elif args.command == 'finish':
                spell, run = Speller(facts, other_names()), runner(session)
                rows = [finish(r, spell, run) for r in read_lines(args.answers)]
                write_lines(args.finished, rows)
                result.update(answers=len(rows), problems=collections.Counter(r['problem'] for r in rows if 'problem' in r))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
