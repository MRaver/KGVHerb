"""Rolled-back diagnostics for the triple-batch hang. NEVER commits.

Each experiment opens one explicit transaction on vietherb-test, writes the
terms it needs plus a throw-away snapshot, PROFILEs the production TRIPLES
query on a batch of N rows, then rolls everything back. Results are printed
as one JSON line per experiment (flushed) so evidence survives a Ctrl+C.

Credentials come only from NEO4J_USERNAME / NEO4J_PASSWORD.
"""
import argparse
import json
import os
import sys
import time
from uuid import uuid4

from .import_plan import build_plan, verify_plan
from .neo4j_io import TERMS, TRIPLES_BODY
from .pipeline import BASELINE_SHA256, IntegrityError, plan_batches
from .target import TEST_DATABASE, require_target

SIZES = (1, 2, 5, 20, 100, 500)
RUNTIMES = ('pipelined', 'slotted')


def flatten(plan, depth=0, out=None):
    """Operator list from a driver plan/profile dict (depth-first)."""
    out = [] if out is None else out
    if not plan:
        return out
    args = plan.get('args', {}) or {}
    out.append({'depth': depth, 'operator': plan.get('operatorType'),
                'rows': plan.get('rows'), 'dbHits': plan.get('dbHits'),
                'estimatedRows': args.get('EstimatedRows'),
                'details': str(args.get('Details', ''))[:240]})
    for child in plan.get('children', []) or []:
        flatten(child, depth + 1, out)
    return out


def error_info(exc):
    # Type and server status code only: never raw driver/server messages (may
    # echo params). IntegrityError messages are our own fixed strings.
    info = {'errorType': type(exc).__name__, 'code': getattr(exc, 'code', None)}
    if isinstance(exc, IntegrityError):
        info['message'] = str(exc)
    return info


def experiment(driver, terms_by_key, triples, size, runtime, timeout):
    batch = triples[:size]
    needed = sorted({t[k] for t in batch for k in ('subjectKey', 'predicateKey', 'objectKey')})
    term_rows = [terms_by_key[k] for k in needed]
    key, owner = 'diag-' + uuid4().hex, 'diag-owner'
    result = {'size': size, 'runtime': runtime, 'terms': len(term_rows), 'committed': False}
    with driver.session(database=TEST_DATABASE) as session:
        tx = session.begin_transaction(timeout=timeout)
        try:
            tx.run(TERMS, rows=term_rows).consume()
            tx.run("CREATE (:ImportSnapshot {key:$key, state:'LOADING', owner:$owner})",
                   key=key, owner=owner).consume()
            start = time.perf_counter()
            try:
                summary = tx.run(f'CYPHER runtime={runtime} PROFILE ' + TRIPLES_BODY,
                                 rows=batch, key=key, owner=owner).consume()
                result.update(status='ok', seconds=round(time.perf_counter() - start, 4),
                              profile=flatten(summary.profile))
            except Exception as exc:  # timeout or planner/runtime error
                result.update(status='error', seconds=round(time.perf_counter() - start, 4),
                              **error_info(exc))
        finally:
            try:
                tx.rollback()
            except Exception as exc:
                result['rollbackNote'] = error_info(exc)
    return result


def explain_full_batch(driver, triples, runtime):
    """Plan only (EXPLAIN never executes) for the real 500-row batch shape."""
    with driver.session(database=TEST_DATABASE) as session:
        tx = session.begin_transaction(timeout=30)
        try:
            summary = tx.run(f'CYPHER runtime={runtime} EXPLAIN ' + TRIPLES_BODY,
                             rows=triples[:500], key='diag-explain', owner='diag-owner').consume()
            return {'explain': runtime, 'plan': flatten(summary.plan)}
        except Exception as exc:
            return {'explain': runtime, **error_info(exc)}
        finally:
            tx.rollback()


def emit(record, stream=sys.stdout):
    stream.write(json.dumps(record, ensure_ascii=False, default=str) + '\n')
    stream.flush()


def run(argv=None, *, driver_factory=None, stream=sys.stdout):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', required=True)
    parser.add_argument('--timeout', type=float, default=20.0)
    parser.add_argument('--sizes', type=int, nargs='+', default=list(SIZES),
                        help='batch prefix sizes, ascending (default: %(default)s)')
    parser.add_argument('--runtimes', nargs='+', choices=RUNTIMES, default=list(RUNTIMES))
    parser.add_argument('--skip-explain', action='store_true')
    args = parser.parse_args(argv)
    if any(s <= 0 or s > 500 for s in args.sizes) or args.sizes != sorted(args.sizes):
        raise IntegrityError('Sizes must be ascending integers in 1..500')
    require_target(args.database)
    plan = build_plan('src/VHO.owl', expected_sha256=BASELINE_SHA256)
    _, _, terms, triples = verify_plan(plan)
    terms_by_key = {t['key']: t for t in terms}
    # Exactly the production first triple batch (the one that hung twice).
    triples = plan_batches(triples, plan.max_rows, plan.max_bytes)[0]
    username, password = os.environ.get('NEO4J_USERNAME'), os.environ.get('NEO4J_PASSWORD')
    if not username or not password:
        raise IntegrityError('Neo4j environment credentials required; never pass them on CLI')
    if driver_factory is None:
        from neo4j import GraphDatabase
        driver_factory = GraphDatabase.driver
    with driver_factory('bolt://127.0.0.1:7687', auth=(username, password),
                        connection_timeout=5) as driver:
        if not args.skip_explain:
            for runtime in args.runtimes:
                emit(explain_full_batch(driver, triples, runtime), stream)
        for runtime in args.runtimes:
            for size in args.sizes:
                result = experiment(driver, terms_by_key, triples, size, runtime, args.timeout)
                emit(result, stream)
                if result.get('status') != 'ok':
                    break  # larger batches of this runtime would only hang longer
    emit({'done': True, 'committed': False}, stream)


def main():
    try:
        run()
    except Exception as exc:
        emit({'passed': False, **error_info(exc)})
        raise SystemExit(1) from None


if __name__ == '__main__':
    main()
