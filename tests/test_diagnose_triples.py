"""Offline doubles for the rolled-back diagnostics; not proof of server behavior."""
import io
import json
import os
import unittest
from unittest.mock import patch

from vietherb_ontology import diagnose_triples as diag
from vietherb_ontology.pipeline import IntegrityError


class FakeSummary:
    def __init__(self):
        self.profile = {'operatorType': 'ProduceResults', 'rows': 1, 'dbHits': 0,
                        'args': {'Details': 'x'}, 'children': [
                            {'operatorType': 'MultiNodeIndexSeek', 'rows': 1, 'dbHits': 6,
                             'args': {}, 'children': []}]}
        self.plan = self.profile


class FakeResult:
    def __init__(self, summary):
        self.summary = summary

    def consume(self):
        return self.summary


class FakeTx:
    def __init__(self, log, fail_on):
        self.log, self.fail_on = log, fail_on

    def run(self, query, **params):
        self.log.append(('run', query.split('\n')[0][:60], len(params.get('rows', []) or [])))
        if self.fail_on(query, params):
            raise TimeoutError('simulated server timeout')
        return FakeResult(FakeSummary())

    def rollback(self):
        self.log.append(('rollback',))

    def commit(self):  # must never be called
        self.log.append(('COMMIT',))


class FakeSession:
    def __init__(self, log, fail_on):
        self.log, self.fail_on = log, fail_on

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def begin_transaction(self, timeout=None):
        self.log.append(('begin', timeout))
        return FakeTx(self.log, self.fail_on)


class FakeDriver:
    def __init__(self, log, fail_on):
        self.log, self.fail_on = log, fail_on

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def session(self, database):
        self.log.append(('session', database))
        return FakeSession(self.log, self.fail_on)


def run_with(fail_on):
    log, out = [], io.StringIO()
    factory = lambda uri, auth, connection_timeout: FakeDriver(log, fail_on)
    env = {'NEO4J_USERNAME': 'u', 'NEO4J_PASSWORD': 'p'}
    with patch.dict(os.environ, env):
        diag.run(['--database', 'vietherb-test', '--timeout', '7'],
                 driver_factory=factory, stream=out)
    records = [json.loads(line) for line in out.getvalue().splitlines()]
    return log, records


class DiagnoseTriplesTests(unittest.TestCase):
    def test_never_commits_and_always_rolls_back(self):
        log, records = run_with(lambda q, p: False)
        begins = [e for e in log if e[0] == 'begin']
        rollbacks = [e for e in log if e[0] == 'rollback']
        self.assertEqual(len(begins), len(rollbacks))
        self.assertNotIn(('COMMIT',), log)
        self.assertTrue(all(db == 'vietherb-test' for kind, *rest in log if kind == 'session'
                            for db in rest))
        self.assertEqual(records[-1], {'done': True, 'committed': False})
        runs = [r for r in records if 'size' in r]
        self.assertEqual([(r['runtime'], r['size']) for r in runs],
                         [(rt, s) for rt in diag.RUNTIMES for s in diag.SIZES])
        self.assertTrue(all(r['status'] == 'ok' and r['committed'] is False for r in runs))

    def test_profile_prefix_and_timeout_are_used(self):
        log, _ = run_with(lambda q, p: False)
        self.assertIn(('begin', 7.0), log)
        profiled = [e for e in log if e[0] == 'run' and 'PROFILE' in e[1]]
        self.assertTrue(profiled)
        self.assertTrue(all(e[1].startswith('CYPHER runtime=') for e in profiled))

    def test_stops_growing_batch_after_failure_and_still_rolls_back(self):
        fail = lambda q, p: 'PROFILE' in q and len(p.get('rows', [])) >= 5
        log, records = run_with(fail)
        runs = [r for r in records if 'size' in r]
        for runtime in diag.RUNTIMES:
            sizes = [r['size'] for r in runs if r['runtime'] == runtime]
            self.assertEqual(sizes, [1, 2, 5])
        failed = [r for r in runs if r['status'] == 'error']
        self.assertTrue(all(r['errorType'] == 'TimeoutError' for r in failed))
        self.assertNotIn('simulated', json.dumps(records))  # no raw messages
        self.assertEqual(len([e for e in log if e[0] == 'begin']),
                         len([e for e in log if e[0] == 'rollback']))

    def test_uses_production_first_batch(self):
        log, records = run_with(lambda q, p: False)
        sizes = [e[2] for e in log if e[0] == 'run' and 'PROFILE' in e[1]]
        self.assertEqual(max(sizes), 500)

    def test_rejects_other_databases_and_missing_credentials(self):
        with self.assertRaises(IntegrityError):
            diag.run(['--database', 'neo4j'], driver_factory=lambda *a, **k: None)
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(IntegrityError):
                diag.run(['--database', 'vietherb-test'], driver_factory=lambda *a, **k: None)

    def test_custom_sizes_and_runtime_selection(self):
        log, out = [], io.StringIO()
        factory = lambda uri, auth, connection_timeout: FakeDriver(log, lambda q, p: False)
        with patch.dict(os.environ, {'NEO4J_USERNAME': 'u', 'NEO4J_PASSWORD': 'p'}):
            diag.run(['--database', 'vietherb-test', '--sizes', '102', '103',
                      '--runtimes', 'pipelined', '--skip-explain'],
                     driver_factory=factory, stream=out)
        records = [json.loads(line) for line in out.getvalue().splitlines()]
        self.assertEqual([(r['runtime'], r['size']) for r in records if 'size' in r],
                         [('pipelined', 102), ('pipelined', 103)])
        self.assertFalse(any('explain' in r for r in records))
        self.assertNotIn(('COMMIT',), log)

    def test_rejects_invalid_sizes(self):
        with patch.dict(os.environ, {'NEO4J_USERNAME': 'u', 'NEO4J_PASSWORD': 'p'}):
            for sizes in (['103', '102'], ['0'], ['501']):
                with self.assertRaises(IntegrityError):
                    diag.run(['--database', 'vietherb-test', '--sizes', *sizes],
                             driver_factory=lambda *a, **k: None)

    def test_error_info_reports_own_messages_only(self):
        own = diag.error_info(IntegrityError('Neo4j environment credentials required'))
        self.assertEqual(own['message'], 'Neo4j environment credentials required')
        foreign = diag.error_info(RuntimeError('secret-param-echo'))
        self.assertNotIn('message', foreign)
        self.assertNotIn('secret-param-echo', json.dumps(foreign))

    def test_flatten_profile_tree(self):
        ops = diag.flatten(FakeSummary().profile)
        self.assertEqual([o['operator'] for o in ops], ['ProduceResults', 'MultiNodeIndexSeek'])
        self.assertEqual(ops[1]['depth'], 1)


if __name__ == '__main__':
    unittest.main()
