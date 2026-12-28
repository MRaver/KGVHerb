"""Guarded Neo4j writer for layer-2 plans: write in batches, export, compare, publish.

Same rules as the layer-1 writer (docs/KG_LAYER1_IMPORTER.md): only vietherb-test,
disabled by default, one writer at a time, no DDL, no delete, no automatic
recovery. A snapshot becomes VALIDATED only after a strict round-trip; readers
must use VALIDATED snapshots only. An interrupted import stays LOADING and can be
continued with the same run ID and plan.

Maps are stored as canonical JSON strings (qualifiersJson, locatorJson), because
Neo4j properties cannot hold maps; absent values (confidence, citesKey) are
absent properties. VHO is never modified: the writer only checks that every
VhoClass it stores is a term of a VALIDATED layer-1 snapshot.
"""
import hashlib
import platform
import subprocess
import sys
from pathlib import Path

import neo4j
from neo4j import unit_of_work

from vietherb_ontology.neo4j_io import TX_TIMEOUT_SECONDS, bounded, rows
from vietherb_ontology.pipeline import IntegrityError, canonical, digest
from vietherb_ontology.target import inspect_target, require_target
from vietherb_ontology.writer import utc_now

from .model import ALL_KINDS, ALL_TYPES, ENTITY_KINDS, EXTENDED_KINDS, verify_plan

MAPPING_VERSION = 'layer2-writer-v1'
MAX_ROWS = 500
MAX_BYTES = 4 * 1024 * 1024
# The final transaction reads the whole snapshot back (about 160,000 rows for the
# 300-taxon plan), so it gets a longer guard than a single write batch.
FINISH_TIMEOUT_SECONDS = 600.0

REQUIRED = {'l2_run_id': ('L2Run', 'id'), **{
    f'l2_{label.lower()}_key': (label, 'key')
    for label in (*ENTITY_KINDS, 'Assertion', 'Evidence', 'L2Source', 'L2Snapshot')}}
EXTENDED_REQUIRED = {f'l2_{label.lower()}_key': (label, 'key') for label in EXTENDED_KINDS}


def required_for(plan):
    """The constraints this plan needs: the extended ones only for kinds it holds."""
    kinds = {e['kind'] for e in plan.entities}
    return {**REQUIRED, **{name: (label, prop) for name, (label, prop) in EXTENDED_REQUIRED.items()
                           if label in kinds}}


def constraints_script(required=REQUIRED):
    """DDL for the user to run; this package never executes it."""
    return ''.join(f'CREATE CONSTRAINT {name} IF NOT EXISTS FOR (n:{label}) '
                   f'REQUIRE n.{prop} IS UNIQUE;\n'
                   for name, (label, prop) in sorted(required.items()))


# Slotted runtime and index hints for every MERGE: see neo4j_io.TRIPLES (the
# pipelined runtime hung above 128 rows on 2026.10.2; HANDOFF 5c).
SLOTTED = 'CYPHER runtime=slotted\n'
# Labels below come from constants in model.py, never from data.
NODES = {label: SLOTTED + f'''UNWIND $rows AS row
MERGE (n:{label} {{key:row.key}}) ON CREATE SET n += row
RETURN properties(n) AS payload''' for label in (*ALL_KINDS, 'L2Source')}
ASSERTIONS = {t: SLOTTED + f'''UNWIND $rows AS row
MATCH (s:{s} {{key:row.subjectKey}}) USING INDEX s:{s}(key)
MATCH (o:{o} {{key:row.objectKey}}) USING INDEX o:{o}(key)
MERGE (a:Assertion {{key:row.key}}) ON CREATE SET a += row
MERGE (a)-[:SUBJECT]->(s)
MERGE (a)-[:OBJECT]->(o)
RETURN properties(a) AS payload''' for t, (s, o, _) in ALL_TYPES.items()}
EVIDENCES = SLOTTED + '''MATCH (snap:L2Snapshot {key:$key})
UNWIND $rows AS row
MATCH (a:Assertion {key:row.assertionKey}) USING INDEX a:Assertion(key)
MATCH (src:L2Source {key:row.sourceKey}) USING INDEX src:L2Source(key)
MERGE (e:Evidence {key:row.key}) ON CREATE SET e += row
MERGE (e)-[:EVIDENCE_FOR]->(a)
MERGE (e)-[:FROM_SOURCE]->(src)
MERGE (snap)-[:INCLUDES]->(e)
RETURN properties(e) AS payload'''
CITES = SLOTTED + '''UNWIND $rows AS row
MATCH (e:Evidence {key:row.key}) USING INDEX e:Evidence(key)
MATCH (r:Reference {key:row.citesKey}) USING INDEX r:Reference(key)
MERGE (e)-[:CITES]->(r)
RETURN properties(e) AS payload'''

LOOKUP_SNAPSHOT = 'MATCH (s:L2Snapshot {key:$key}) RETURN properties(s) AS snapshot'
LOOKUP_RUN = '''MATCH (r:L2Run {id:$owner}) OPTIONAL MATCH (r)-[:TARGETS]->(s)
RETURN properties(r) AS run, collect(s.key) AS targets'''
GUARD = '''MATCH (r:L2Run {id:$owner, status:'LOADING'})-[:TARGETS]->
 (s:L2Snapshot {key:$key, state:'LOADING', owner:$owner}) RETURN s.key AS key'''
INIT = '''MERGE (s:L2Snapshot {key:$key})
ON CREATE SET s.state='LOADING', s.owner=$owner, s.manifestJson=$manifest
MERGE (r:L2Run {id:$owner})
ON CREATE SET r.status='LOADING', r.identity=$identity, r.metadataJson=$metadata,
 r.startedUtc=$started
MERGE (r)-[:TARGETS]->(s) RETURN s.key AS key'''
FINISH = '''MATCH (r:L2Run {id:$owner, status:'LOADING'})-[:TARGETS]->(s:L2Snapshot {key:$key})
WHERE (s.state='LOADING' AND s.owner=$owner) OR s.state='VALIDATED'
SET s.state='VALIDATED', r.status='VALIDATED', r.validationJson=$report,
 r.finishedUtc=$finished RETURN s.key AS key'''
FAILED = '''MATCH (r:L2Run {id:$owner, status:'LOADING'})-[:TARGETS]->(s:L2Snapshot {key:$key})
SET r.status='FAILED', r.finishedUtc=$finished, r.failureCode='IMPORT_OR_VALIDATION_FAILED'
FOREACH (_ IN CASE WHEN s.state='LOADING' AND s.owner=$owner THEN [1] ELSE [] END |
 SET s.state='FAILED') RETURN s.key AS key'''
LAYER1_TERMS = '''UNWIND $rows AS row
MATCH (t:RdfTerm {key:row.termKey})
WHERE t.iri = row.id AND EXISTS {
 (t)<-[:SUBJECT]-(:RdfTriple)<-[:ASSERTS]-(:ImportSnapshot {state:'VALIDATED'}) }
RETURN t.key AS key'''

# Pattern comprehensions return one item per relationship, so duplicate links show.
EXPORT_EVIDENCES = '''MATCH (:L2Snapshot {key:$key})-[i:INCLUDES]->(e)
WITH e, count(i) AS included
RETURN labels(e) AS labels, properties(e) AS payload, included,
 [(e)-[:EVIDENCE_FOR]->(a) | a.key] AS assertions,
 [(e)-[:FROM_SOURCE]->(s) | s.key] AS sources,
 [(e)-[:CITES]->(r) | r.key] AS cites'''
EXPORT_ASSERTIONS = '''MATCH (:L2Snapshot {key:$key})-[:INCLUDES]->(:Evidence)-[:EVIDENCE_FOR]->(a)
WITH DISTINCT a
RETURN labels(a) AS labels, properties(a) AS payload,
 [(a)-[:SUBJECT]->(n) | n.key] AS subjects, [(a)-[:OBJECT]->(n) | n.key] AS objects'''
EXPORT_ENTITIES = '''MATCH (:L2Snapshot {key:$key})-[:INCLUDES]->(e:Evidence)
CALL (e) { MATCH (e)-[:EVIDENCE_FOR]->(:Assertion)-[:SUBJECT|OBJECT]->(n) RETURN n
 UNION MATCH (e)-[:CITES]->(n) RETURN n }
WITH DISTINCT n RETURN labels(n) AS labels, properties(n) AS payload'''
EXPORT_SOURCES = '''MATCH (:L2Snapshot {key:$key})-[:INCLUDES]->(:Evidence)-[:FROM_SOURCE]->(n)
WITH DISTINCT n RETURN labels(n) AS labels, properties(n) AS payload'''


def to_rows(plan):
    """Plan records as flat property maps: (entities, sources, assertions, evidences)."""
    assertions = [{**{k: v for k, v in a.items() if k != 'qualifiers'},
                   'qualifiersJson': canonical(a['qualifiers'])} for a in plan.assertions]
    evidences = [{**{k: v for k, v in e.items() if k != 'locator' and v is not None},
                  'locatorJson': canonical(e['locator'])} for e in plan.evidences]
    return list(plan.entities), list(plan.sources), assertions, evidences


def batches(records, max_rows=MAX_ROWS, max_bytes=MAX_BYTES):
    batch, size = [], 0
    for record in records:
        n = len(canonical(record).encode('utf-8')) + 1
        if n > max_bytes:
            raise IntegrityError('Single row exceeds batch byte limit')
        if batch and (len(batch) == max_rows or size + n > max_bytes):
            yield batch
            batch, size = [], 0
        batch.append(record)
        size += n
    if batch:
        yield batch


def write_steps(plan):
    """Ordered (query, rows) pairs: nodes first, then what points at them."""
    entities, sources, assertions, evidences = to_rows(plan)
    groups = [(NODES[k], [e for e in entities if e['kind'] == k]) for k in ALL_KINDS]
    groups.append((NODES['L2Source'], sources))
    groups += [(ASSERTIONS[t], [a for a in assertions if a['type'] == t]) for t in ALL_TYPES]
    groups.append((EVIDENCES, evidences))
    groups.append((CITES, [e for e in evidences if 'citesKey' in e]))
    return [(query, batch) for query, records in groups for batch in batches(records)]


def write_batch(tx, key, owner, query, batch):
    if rows(tx, GUARD, key=key, owner=owner) != [{'key': key}]:
        raise IntegrityError('Snapshot state/ownership mismatch')
    stored = [r['payload'] for r in rows(tx, query, key=key, rows=batch)]
    by_key = {r['key']: r for r in batch}
    if len(stored) != len(batch) or any(by_key.get(s.get('key')) != s for s in stored):
        raise IntegrityError('Payload mismatch or missing MATCH rows')


def export_snapshot(tx, key):
    return {'entities': rows(tx, EXPORT_ENTITIES, key=key),
            'sources': rows(tx, EXPORT_SOURCES, key=key),
            'assertions': rows(tx, EXPORT_ASSERTIONS, key=key),
            'evidences': rows(tx, EXPORT_EVIDENCES, key=key)}


def validate_export(plan, exported):
    """Compare labels, properties and every link of the export with the plan."""
    entities, sources, assertions, evidences = to_rows(plan)
    expected = {
        'entities': [{'labels': [e['kind']], 'payload': e} for e in entities],
        'sources': [{'labels': ['L2Source'], 'payload': s} for s in sources],
        'assertions': [{'labels': ['Assertion'], 'payload': a, 'subjects': [a['subjectKey']],
                        'objects': [a['objectKey']]} for a in assertions],
        'evidences': [{'labels': ['Evidence'], 'payload': e, 'included': 1,
                       'assertions': [e['assertionKey']], 'sources': [e['sourceKey']],
                       'cites': [e['citesKey']] if 'citesKey' in e else []} for e in evidences]}
    report = {'fingerprint': plan.fingerprint, 'passed': True}
    for table, records in expected.items():
        want = {r['payload']['key']: r for r in records}
        got = {r['payload'].get('key'): r for r in exported[table]}
        result = {'expected': len(want), 'exported': len(exported[table]),
                  'missing': len(want.keys() - got.keys()), 'extra': len(got.keys() - want.keys()),
                  'mismatch': sum(want[k] != got[k] for k in want.keys() & got.keys())}
        report[table] = result
        if (result['missing'] or result['extra'] or result['mismatch']
                or result['expected'] != result['exported']):
            report['passed'] = False
    return report


def snapshot_key(plan):
    return digest(['l2-snapshot-v1', MAPPING_VERSION, plan.fingerprint])


def run_metadata(database, target, context):
    root = Path(__file__).resolve().parents[2]

    def git(*args):
        return subprocess.check_output(['git', *args], cwd=root, text=True).strip()
    return {'database': database, 'databaseID': str(target['databaseID']),
            'versions': {'python': sys.version, 'driver': neo4j.__version__,
                         'os': platform.platform(), 'serverComponents': target['serverComponents']},
            'gitHead': git('rev-parse', 'HEAD'), 'gitDirty': bool(git('status', '--porcelain')),
            'settings': {'maxRows': MAX_ROWS, 'maxBytes': MAX_BYTES, 'singleWriter': True},
            'codeHashes': {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in sorted((root / 'src').rglob('*.py'))},
            'context': context}


def check_layer1(tx, plan):
    classes = [{'termKey': e['termKey'], 'id': e['id']} for e in plan.entities
               if e['kind'] == 'VhoClass']
    found = {r['key'] for r in rows(tx, LAYER1_TERMS, rows=classes)}
    if found != {c['termKey'] for c in classes}:
        raise IntegrityError('A VHO class is not a term of a VALIDATED layer-1 snapshot')


def check_identity(tx, key, owner, manifest, identity):
    """State of the snapshot (None if new); refuse anything needing human review."""
    snapshots = [r['snapshot'] for r in rows(tx, LOOKUP_SNAPSHOT, key=key)]
    runs = rows(tx, LOOKUP_RUN, owner=owner)
    if len(snapshots) > 1 or len(runs) > 1:
        raise IntegrityError('Duplicate snapshot or run')
    snap = snapshots[0] if snapshots else None
    if snap:
        if snap.get('manifestJson') != manifest:
            raise IntegrityError('Snapshot manifest mismatch')
        if snap.get('state') not in ('LOADING', 'VALIDATED'):
            raise IntegrityError('Snapshot recovery requires explicit review')
        if snap['state'] == 'LOADING' and (snap.get('owner') != owner or not runs):
            raise IntegrityError('Snapshot is being loaded by another run; continue with its run ID')
    if runs:
        run = runs[0]['run']
        if run.get('identity') != identity or runs[0]['targets'] != [key]:
            raise IntegrityError('Run ID already used for something else')
        if run.get('status') not in ('LOADING', 'VALIDATED'):
            raise IntegrityError('Terminal run; choose a new run ID')
        if not snap or (run['status'] == 'VALIDATED' and snap['state'] != 'VALIDATED'):
            raise IntegrityError('Inconsistent run/snapshot lifecycle')
    return snap['state'] if snap else None


class Layer2Writer:
    def __init__(self, driver, *, database, enabled=False):
        require_target(database)
        if type(enabled) is not bool:
            raise IntegrityError('Write enablement must be boolean')
        self.driver, self.database, self.enabled = driver, database, enabled

    def _params(self, plan, run_id, target, context):
        key = snapshot_key(plan)
        manifest = canonical({'mappingVersion': MAPPING_VERSION, 'fingerprint': plan.fingerprint,
                              'sources': list(plan.sources), 'counts': plan.counts()})
        identity = digest([key, self.database, str(target['databaseID'])])
        metadata = canonical(run_metadata(self.database, target, context))
        return key, manifest, identity, metadata

    def initialize(self, tx, plan, run_id, params):
        key, manifest, identity, metadata = params
        check_layer1(tx, plan)
        state = check_identity(tx, key, run_id, manifest, identity)
        if rows(tx, INIT, key=key, owner=run_id, manifest=manifest, identity=identity,
                metadata=metadata, started=utc_now()) != [{'key': key}]:
            raise IntegrityError('Initialization row mismatch')
        check_identity(tx, key, run_id, manifest, identity)
        return state or 'LOADING'

    def smoke_test(self, plan, *, run_id, context=None):
        """Init, write, export and compare a small plan in ONE transaction that is
        always rolled back: proves the Cypher on the real server before any commit."""
        if not self.enabled:
            raise IntegrityError('Database writes disabled')
        verify_plan(plan)
        target = inspect_target(self.driver, self.database, required_for(plan))
        params = self._params(plan, run_id, target, context or {})
        with self.driver.session(database=self.database) as session:
            with session.begin_transaction(timeout=TX_TIMEOUT_SECONDS) as tx:
                try:
                    if self.initialize(tx, plan, run_id, params) != 'LOADING':
                        raise IntegrityError('Smoke plan already exists as a snapshot')
                    for query, batch in write_steps(plan):
                        write_batch(tx, params[0], run_id, query, batch)
                    report = validate_export(plan, export_snapshot(tx, params[0]))
                finally:
                    tx.rollback()
            left = session.execute_read(lambda tx: rows(tx, LOOKUP_SNAPSHOT, key=params[0]))
        if left or not report['passed']:
            raise IntegrityError('Smoke test failed or left records behind')
        return report

    def import_plan(self, plan, *, run_id, context=None, progress=lambda done, total: None):
        if not self.enabled:
            raise IntegrityError('Database writes disabled')
        if (type(run_id) is not str or not run_id or len(run_id) > 128
                or not all(c.isascii() and (c.isalnum() or c in '-_') for c in run_id)):
            raise IntegrityError('Run ID must be a non-secret ASCII identifier')
        verify_plan(plan)
        steps = write_steps(plan)
        target = inspect_target(self.driver, self.database, required_for(plan))
        params = self._params(plan, run_id, target, context or {})
        key, manifest, identity, _ = params

        @bounded
        def initialize(tx):
            return self.initialize(tx, plan, run_id, params)

        @unit_of_work(timeout=FINISH_TIMEOUT_SECONDS)
        def finish(tx):
            check_identity(tx, key, run_id, manifest, identity)
            report = validate_export(plan, export_snapshot(tx, key))
            if not report['passed']:
                raise IntegrityError('Database strict round-trip failed')
            if rows(tx, LOOKUP_RUN, owner=run_id)[0]['run']['status'] != 'VALIDATED':
                if rows(tx, FINISH, key=key, owner=run_id, report=canonical(report),
                        finished=utc_now()) != [{'key': key}]:
                    raise IntegrityError('Publication row mismatch')
            return report

        @bounded
        def fail(tx):
            if rows(tx, FAILED, key=key, owner=run_id, finished=utc_now()) != [{'key': key}]:
                raise IntegrityError('Failure audit row mismatch')

        with self.driver.session(database=self.database) as session:
            state = session.execute_write(initialize)
            try:
                if state == 'LOADING':
                    for done, (query, batch) in enumerate(steps, start=1):
                        session.execute_write(bounded(write_batch), key, run_id, query, batch)
                        progress(done, len(steps))
                return session.execute_write(finish)
            except Exception as original:
                try:
                    session.execute_write(fail)
                except Exception:
                    original.add_note('Failure audit could not be persisted')
                raise

