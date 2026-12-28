"""Compare layer 2 as stored in vietherb-test with the raw source files.

Read-only: connects as kgv_reader (password from KGV_NEO4J_READER_PASSWORD) and only
runs MATCH queries. Imports nothing from src/, and follows relationships instead of the
key properties, so a mistake shared by the plan builder, the writer and its validator
would show up here. Writes compare_db_with_raw.json next to this file.

What each assertion type is compared with:
  FOUND_IN              raw LOTUS export (triplet, reference, manual_validation)
  HAS_IDENTIFIER        raw LOTUS metadata export (organism_taxonomy_gbifid)
  HAS_VERNACULAR_NAME   raw Wikidata responses, and the derived name table for the category
  SAME_TAXON_AS         derived GBIF table (not the raw responses)
  MAPPED_TO             derived GBIF table, and the layer-1 terms in the same database
Vernacular names are compared but never printed: the book annotation is blind to them.
"""
import collections
import csv
import gzip
import json
import os
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from neo4j import READ_ACCESS, GraphDatabase

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / 'data'
LOTUS = DATA / 'raw/lotus/260413'
SNAPSHOT = "MATCH (:L2Snapshot {state:'VALIDATED'})-[:INCLUDES]->(e:Evidence)-[:EVIDENCE_FOR]->"
QUERIES = {
    'snapshots': 'MATCH (s:L2Snapshot) RETURN s.key AS key, s.state AS state',
    'labels': 'MATCH (n) UNWIND labels(n) AS l RETURN l, count(*) AS n ORDER BY l',
    'relationships': 'MATCH ()-[r]->() RETURN type(r) AS t, count(*) AS n ORDER BY t',
    'degrees': '''MATCH (e:Evidence) WITH e, count {(e)-[:EVIDENCE_FOR]->()} AS a,
 count {(e)-[:FROM_SOURCE]->()} AS s, count {(e)<-[:INCLUDES]-()} AS i,
 count {(e)-[:CITES]->()} AS c RETURN a, s, i, c, count(*) AS n''',
    'assertionDegrees': '''MATCH (a:Assertion) WITH a, count {(a)-[:SUBJECT]->()} AS s,
 count {(a)-[:OBJECT]->()} AS o RETURN s, o, count(*) AS n''',
    'foundIn': SNAPSHOT + '''(a:Assertion {type:'FOUND_IN'})
MATCH (a)-[:SUBJECT]->(c:Compound) MATCH (a)-[:OBJECT]->(t:Taxon) MATCH (e)-[:CITES]->(r:Reference)
RETURN c.id AS c, t.id AS t, r.id AS r, e.status AS status, t.scientificName AS name''',
    'dois': 'MATCH (r:Reference) RETURN r.id AS r, r.doi AS doi',
    'identifiers': SNAPSHOT + '''(a:Assertion {type:'HAS_IDENTIFIER'})
MATCH (a)-[:SUBJECT]->(t:Taxon) MATCH (a)-[:OBJECT]->(x:ExternalId)
RETURN t.id AS t, x.scheme AS scheme, x.value AS value''',
    'names': SNAPSHOT + '''(a:Assertion {type:'HAS_VERNACULAR_NAME'})
MATCH (a)-[:SUBJECT]->(t:Taxon) MATCH (a)-[:OBJECT]->(v:VernacularName)
RETURN t.id AS t, v.text AS text, v.lang AS lang''',
    'sameTaxon': SNAPSHOT + '''(a:Assertion {type:'SAME_TAXON_AS'})
MATCH (a)-[:SUBJECT]->(t:Taxon) MATCH (a)-[:OBJECT]->(x:Taxon) RETURN t.id AS t, x.id AS x''',
    'mappedTo': SNAPSHOT + '''(a:Assertion {type:'MAPPED_TO'})
MATCH (a)-[:SUBJECT]->(t:Taxon) MATCH (a)-[:OBJECT]->(v:VhoClass)
RETURN t.id AS t, v.id AS iri, a.qualifiersJson AS q,
 count {MATCH (term:RdfTerm {iri:v.id})<-[:SUBJECT]-(:RdfTriple)
        <-[:ASSERTS]-(:ImportSnapshot {state:'VALIDATED'})} AS triples''',
}


def table(path):
    with open(path, encoding='utf-8-sig', newline='') as fh:
        return list(csv.DictReader(fh, delimiter='\t' if path.suffix == '.tsv' else ','))


def raw_rows(name, organisms, columns):
    """Chosen columns of the raw export rows whose organism is in the pilot."""
    with gzip.open(LOTUS / name, 'rt', encoding='utf-8', newline='') as fh:
        reader = csv.reader(fh)
        header = next(reader)
        at = [header.index(c) for c in columns]
        org = header.index('organism_wikidata')
        return [[row[i] for i in at] for row in reader if qid(row[org]) in organisms]


def qid(uri):
    return uri.rsplit('/', 1)[-1]


def compare(raw, stored):
    return {'raw': len(raw), 'database': len(stored), 'onlyInRaw': len(raw - stored),
            'onlyInDatabase': len(stored - raw)}


def main():
    pilot = {r['qid'] for r in table(DATA / 'annotation/book-names-sheet-v2.csv')}
    result, times = {'pilotTaxa': len(pilot)}, {}
    with ThreadPoolExecutor() as pool:
        frozen = pool.submit(raw_rows, '260413_frozen.csv.gz', pilot, [
            'structure_inchikey', 'organism_wikidata', 'reference_wikidata', 'manual_validation',
            'reference_doi', 'organism_name'])
        metadata = pool.submit(raw_rows, '260413_frozen_metadata.csv.gz', pilot, [
            'organism_wikidata', 'organism_taxonomy_gbifid'])
        db = {}
        with GraphDatabase.driver('bolt://127.0.0.1:7687', connection_timeout=5, auth=(
                'kgv_reader', os.environ['KGV_NEO4J_READER_PASSWORD'])) as driver:
            with driver.session(database='vietherb-test', default_access_mode=READ_ACCESS) as s:
                for name, query in QUERIES.items():
                    start = time.perf_counter()
                    db[name] = s.execute_read(lambda tx, q=query: [dict(r) for r in tx.run(q)])
                    times[name] = round(time.perf_counter() - start, 2)
        frozen, metadata = frozen.result(), metadata.result()

    result['snapshots'] = db['snapshots']
    result['labels'] = {r['l']: r['n'] for r in db['labels']}
    result['relationships'] = {r['t']: r['n'] for r in db['relationships']}
    result['evidenceDegrees'] = db['degrees']
    result['assertionDegrees'] = db['assertionDegrees']

    # Occurrences: one evidence per (compound, taxon, reference); validated if any row says Y.
    raw, dois, organism_names = {}, collections.defaultdict(set), collections.defaultdict(set)
    for inchikey, org, ref, validated, doi, name in frozen:
        key = (inchikey, qid(org), qid(ref))
        raw[key] = raw.get(key, False) or validated == 'Y'
        organism_names[qid(org)].add(name)
        if doi.strip() not in ('', 'NA'):
            dois[qid(ref)].add(doi.strip().lower())
    stored = {(r['c'], qid(r['t'].replace(':', '/')), qid(r['r'].replace(':', '/'))):
              r['status'] == 'source-validated' for r in db['foundIn']}
    found = compare(set(raw), set(stored))
    found['duplicateRows'] = len(db['foundIn']) - len(stored)
    found['statusDiffers'] = sum(raw[k] != stored[k] for k in raw.keys() & stored.keys())
    found['validatedInRaw'] = sum(raw.values())
    found['rawRows'] = len(frozen)
    found['taxa'] = len({k[1] for k in stored})
    found['taxonNameDiffers'] = sum(
        r['name'] not in organism_names[r['t'].split(':')[1]] for r in db['foundIn'])
    stored_dois = {r['r'].split(':')[1]: set(r['doi']) for r in db['dois']}
    refs = {k[2] for k in raw}
    found['referenceDoiDiffers'] = sum(stored_dois.get(r) != dois[r] for r in refs)
    found['references'] = len(refs)
    result['foundIn'] = found

    raw_ids = {(qid(o), g) for o, g in metadata if g not in ('', 'NA')}
    result['hasIdentifier'] = compare(raw_ids, {
        (r['t'].split(':')[1], r['value']) for r in db['identifiers']})

    names = {(r['t'].split(':')[1], r['text']) for r in db['names']}
    derived = {(r['qid'], unicodedata.normalize('NFC', r['value']).strip())
               for r in table(DATA / 'derived/wikidata-vi-names-20261214.tsv')
               if r['qid'] in pilot and r['category'] == 'vietnameseCandidate'}
    raw_text = set()
    for path in sorted((DATA / 'raw/wikidata').rglob('*')):
        if path.is_file():
            try:
                body = json.loads(path.read_bytes())
            except ValueError:
                continue
            if not isinstance(body, dict):
                continue
            for b in body.get('results', {}).get('bindings', []):
                values = [v['value'] for v in b.values()]
                items = [qid(v) for v in values if v.startswith('http://www.wikidata.org/entity/')]
                raw_text |= {(i, unicodedata.normalize('NFC', v).strip())
                             for i in items for v in values}
    result['hasVernacularName'] = {
        **{('derivedTable' if k == 'raw' else k.replace('Raw', 'DerivedTable')): v
           for k, v in compare(derived, names).items()},
        'notFoundInRawResponses': len(names - raw_text),
        'languages': sorted({r['lang'] for r in db['names']})}

    gbif = [r for r in table(DATA / 'derived/gbif-pilot-20261220.tsv') if r['qid'] in pilot]
    result['sameTaxonAs'] = compare(
        {(r['qid'], r['resolved_key']) for r in gbif if r['resolution'] in ('agree', 'matchOnly')},
        {(r['t'].split(':')[1], r['x'].split(':')[1]) for r in db['sameTaxon']})
    result['mappedTo'] = compare(
        {(r['qid'], r['vho_iri'], r['vho_match_rank']) for r in gbif if r['vho_iri']},
        {(r['t'].split(':')[1], r['iri'], json.loads(r['q'])['matchRank'])
         for r in db['mappedTo']})
    result['mappedTo']['classesWithoutLayer1Triples'] = sum(
        r['triples'] == 0 for r in db['mappedTo'])
    result['querySeconds'] = times
    text = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    (HERE / 'compare_db_with_raw.json').write_text(text, encoding='utf-8', newline='\n')
    print(text)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:      # driver messages can carry connection details
        code = getattr(exc, 'code', '')
        if not code:
            raise
        sys.exit(f'{type(exc).__name__} {code}')
