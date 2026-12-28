"""Review-gated layer-2 import. Default: offline, no driver construction.

--read-only checks the target, the layer-2 constraints and the layer-1 terms.
--execute-writes also runs rolled-back probes, imports, re-imports (idempotency),
corrupts one link inside a rolled-back transaction, and compares layer-1 counts
before and after. Nothing is ever deleted.
"""
import argparse
import csv
import json
import os
import sys
from pathlib import Path
from uuid import uuid4

from neo4j import unit_of_work

from vietherb_ontology.integration_runner import rollback_probes
from vietherb_ontology.neo4j_io import bounded, rows
from vietherb_ontology.pipeline import IntegrityError
from vietherb_ontology.target import TEST_DATABASE, inspect_target, require_target

from . import build, writer
from .model import subset, verify_plan

# More than 128 rows per type, so the smoke test goes past the batch size at which
# the pipelined runtime hung in layer 1 (HANDOFF 5c).
SMOKE_PER_TYPE = 200

LAYER1_COUNTS = '''CALL () { MATCH (n:RdfTerm) RETURN 'RdfTerm' AS item, count(n) AS n
 UNION ALL MATCH (n:RdfTriple) RETURN 'RdfTriple' AS item, count(n) AS n
 UNION ALL MATCH (n:ImportSnapshot) RETURN 'ImportSnapshot' AS item, count(n) AS n
 UNION ALL MATCH (n:ImportRun) RETURN 'ImportRun' AS item, count(n) AS n
 UNION ALL MATCH (n:SourceArtifact) RETURN 'SourceArtifact' AS item, count(n) AS n
 UNION ALL MATCH (:RdfTriple)-[r]-() RETURN 'tripleLinks' AS item, count(r) AS n
 UNION ALL MATCH (:RdfTerm)-[r]-() RETURN 'termLinks' AS item, count(r) AS n }
RETURN item, n'''
DUPLICATE_LINK = '''MATCH (:L2Snapshot {key:$key})-[:INCLUDES]->(:Evidence)-[:EVIDENCE_FOR]->(a)
WITH a LIMIT 1 MATCH (a)-[:SUBJECT]->(s) CREATE (a)-[:SUBJECT]->(s) RETURN a.key AS key'''


@bounded
def layer1_counts(tx):
    return {r['item']: r['n'] for r in rows(tx, LAYER1_COUNTS)}


def integration_suite(driver, plan, database, *, run_id, context, progress):
    """No teardown or deletes: a successful import stays in the database."""
    required = writer.required_for(plan)
    target = inspect_target(driver, database, required)
    with driver.session(database=database) as session:
        before = session.execute_read(layer1_counts)
    probes = rollback_probes(driver, database, required)
    w = writer.Layer2Writer(driver, database=database, enabled=True)
    smoke = w.smoke_test(subset(plan, SMOKE_PER_TYPE), run_id=f'smoke-{uuid4().hex}',
                         context=context)
    first = w.import_plan(plan, run_id=run_id, context=context, progress=progress)
    second = w.import_plan(plan, run_id=f'l2-again-{uuid4().hex}', context=context)
    key = writer.snapshot_key(plan)

    @unit_of_work(timeout=writer.FINISH_TIMEOUT_SECONDS)
    def revalidate(tx):
        return writer.validate_export(plan, writer.export_snapshot(tx, key))
    with driver.session(database=database) as session:
        with session.begin_transaction(timeout=writer.FINISH_TIMEOUT_SECONDS) as tx:
            try:
                if len(rows(tx, DUPLICATE_LINK, key=key)) != 1:
                    raise IntegrityError('Corruption probe did not create its link')
                corrupted = writer.validate_export(plan, writer.export_snapshot(tx, key))
            finally:
                tx.rollback()
        if corrupted['passed']:
            raise IntegrityError('Duplicate link escaped validation')
        restored = session.execute_read(revalidate)
        after = session.execute_read(layer1_counts)
    if not restored['passed']:
        raise IntegrityError('Post-rollback validation failed')
    if before != after:
        raise IntegrityError('Layer-1 counts changed')
    return {'mode': 'integration', 'databaseOperations': True, 'runId': run_id,
            'snapshotKey': key, 'target': {k: target[k] for k in
                                           ('database', 'databaseID', 'serverComponents')},
            'rollbackProbes': probes, 'smokeTest': smoke, 'validation': first,
            'idempotency': second, 'duplicateLinkRejected': True,
            'postRollbackValidation': restored, 'layer1CountsUnchanged': after}


def _progress(done, total):
    if done == total or done % 20 == 0:
        print(f'batch {done}/{total}', file=sys.stderr, flush=True)


def run(argv=None, *, driver_factory=None, plan_factory=build.build_plan):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--database', required=True)
    parser.add_argument('--sheet', type=Path,
                        default=build.ROOT / 'data/annotation/book-names-sheet-v2.csv')
    parser.add_argument('--gbif-snapshot', default=build.GBIF_SNAPSHOT)
    parser.add_argument('--book-snapshot', help='frozen book annotation; its pilot replaces --sheet')
    parser.add_argument('--extended', action='store_true', help=build.EXTENDED_HELP)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--read-only', action='store_true')
    mode.add_argument('--execute-writes', action='store_true')
    parser.add_argument('--confirm-database')
    parser.add_argument('--exclusive-writer', action='store_true')
    parser.add_argument('--run-id', help='continue an interrupted import with its run ID')
    args = parser.parse_args(argv)
    require_target(args.database)
    if args.execute_writes and (args.confirm_database != TEST_DATABASE or not args.exclusive_writer):
        raise IntegrityError('Writes require exact database confirmation and exclusive writer')
    connect = args.read_only or args.execute_writes
    username, password = os.environ.get('NEO4J_USERNAME'), os.environ.get('NEO4J_PASSWORD')
    if connect and (not username or not password):
        raise IntegrityError('Neo4j environment credentials required; never pass them on CLI')
    qids, books, pilot_source = build.select_pilot(args.sheet, args.book_snapshot)
    # Passed only when asked for, so that the default call stays what it was.
    options = {'extended': True} if args.extended else {}
    plan, _ = plan_factory(qids, gbif_snapshot=args.gbif_snapshot, books=books, **options)
    verify_plan(plan)
    context = {'pilotSheet': pilot_source, 'pilotTaxa': len(qids),
               'gbifSnapshot': args.gbif_snapshot, **options}
    offline = {'fingerprint': plan.fingerprint, 'snapshotKey': writer.snapshot_key(plan),
               'counts': plan.counts(), 'batches': len(writer.write_steps(plan)), **context}
    if not connect:
        return {'mode': 'offline', 'connectionOpened': False, 'databaseOperations': False,
                'targetDatabase': args.database, 'plan': offline}
    if driver_factory is None:
        from neo4j import GraphDatabase
        driver_factory = GraphDatabase.driver
    # Fixed local endpoint, never accepts a credential-bearing URI.
    with driver_factory('bolt://127.0.0.1:7687', auth=(username, password),
                        connection_timeout=5) as driver:
        if args.read_only:
            target = inspect_target(driver, args.database, writer.required_for(plan))
            with driver.session(database=args.database) as session:
                session.execute_read(bounded(writer.check_layer1), plan)
                counts = session.execute_read(layer1_counts)
            return {'mode': 'read-only', 'databaseOperations': False, 'plan': offline,
                    'target': {k: target[k] for k in ('database', 'databaseID', 'serverComponents')},
                    'layer1Counts': counts, 'vhoClassesFoundInLayer1': True}
        run_id = args.run_id or f'l2-{uuid4().hex}'
        print(f'run id: {run_id}', file=sys.stderr, flush=True)
        return {'plan': offline, **integration_suite(driver, plan, args.database, run_id=run_id,
                                                     context=context, progress=_progress)}


def main():
    csv.field_size_limit(1 << 30)
    try:
        print(json.dumps(run(), ensure_ascii=False, indent=2, default=str))
    except Exception as exc:
        # Driver messages may contain auth parameters, so only our own text is shown.
        detail = str(exc) if type(exc) is IntegrityError else 'see the Neo4j log'
        print(json.dumps({'passed': False, 'errorType': type(exc).__name__, 'detail': detail,
                          'note': 'Runner stopped; no automatic cleanup or retry'}))
        raise SystemExit(1) from None


if __name__ == '__main__':
    main()
