"""Layer-2 writer tests on a Python double: not proof of Neo4j/Cypher behaviour."""
import contextlib
import copy
import inspect
import io
import json
import os
import re
import unittest
from collections import Counter
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, patch

from vietherb_layer2 import integration_runner as runner
from vietherb_layer2 import writer
from vietherb_layer2.model import (ALL_KINDS, ALL_TYPES, ASSERTION_TYPES, Builder, subset,
                                   verify_plan)
from vietherb_ontology import target
from vietherb_ontology.pipeline import IntegrityError

DB = 'vietherb-test'
VHO = 'http://www.semanticweb.org/metruoi/ontologies/2017/2/VHO#euphorbia'


def small_plan(method='genus match', extended=False):
    """One assertion of every core type; FOUND_IN has two references. `extended` adds one
    assertion of every extended type."""
    b = Builder()
    lotus = b.source('lotus', 'v', 'CC-BY-4.0', 'a' * 64)
    gbif = b.source('gbif', 'v', 'CC-BY-4.0', 'b' * 64)
    t = b.taxon('wikidata', 'Q1', scientificName='Euphorbia hirta')
    g = b.taxon('gbif', '3068937')
    c = b.entity('Compound', 'AAAAAAAAAAAAAA-BBBBBBBBBB-N')
    found = b.assertion('FOUND_IN', c, t)
    for q in ('Q100', 'Q101'):
        ref = b.entity('Reference', f'wikidata:{q}', doi=['10.1/a', '10.1/b'])
        b.evidence(found, lotus, {'reference': q}, 'database-aggregation', 'source-asserted',
                   cites_key=ref)
    name = b.assertion('HAS_VERNACULAR_NAME', t, b.vernacular_name('cỏ sữa lá lớn', 'vi'))
    b.evidence(name, lotus, {'row': 1}, 'knowledge-base', 'heuristic-candidate')
    ident = b.entity('ExternalId', 'gbif:3068937', scheme='gbif', value='3068937')
    b.evidence(b.assertion('HAS_IDENTIFIER', t, ident), lotus, {'row': 2},
               'database-aggregation', 'source-asserted')
    b.evidence(b.assertion('SAME_TAXON_AS', t, g, {'backboneVersion': '2023-08-28'}), gbif,
               {'row': 3}, 'taxonomic-backbone', 'source-asserted', confidence=0.5)
    b.evidence(b.assertion('MAPPED_TO', t, b.vho_class(VHO), {'matchRank': 'genus'}), gbif,
               {'row': 4}, 'derived-mapping', 'heuristic-candidate', method=method)
    if extended:
        flavonoids = b.chemical_class('superclass', 'Flavonoids')
        for row, (type_, s, o) in enumerate((
                ('HAS_COMPOUND_NAME', c, b.entity('CompoundName', 'Quercetin', text='Quercetin')),
                ('HAS_CHEMICAL_CLASS', c, flavonoids),
                ('CLASS_MAPPED_TO', flavonoids, b.vho_class(VHO.replace('euphorbia', 'flavonoids')))),
                start=5):
            b.evidence(b.assertion(type_, s, o), lotus, {'row': row}, 'model-prediction',
                       'source-asserted')
    return b.build()


class FakeDriver:
    """Stateful, rollback-aware store dispatching on query constants."""
    STATE = ('nodes', 'links', 'snapshots', 'runs', 'targets')

    def __init__(self, plan):
        self.nodes, self.links = {}, Counter()  # key -> (label, props); (type, from, to)
        self.snapshots, self.runs, self.targets = {}, {}, {}
        self.layer1 = {e['termKey']: e['id'] for e in plan.entities if e['kind'] == 'VhoClass'}
        self.calls, self.fail_on, self.constraints = [], {}, dict(writer.REQUIRED)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def session(self, **kwargs):
        return FakeSession(self)

    def out(self, type_, key):
        return [b for (t, a, b), n in self.links.items() for _ in range(n) if (t, a) == (type_, key)]

    def merge(self, label, row, *links):
        self.nodes.setdefault(row['key'], (label, copy.deepcopy(row)))
        for link in links:
            self.links[link] = self.links[link] or 1
        return {'payload': copy.deepcopy(self.nodes[row['key']][1])}

    def known(self, label, key):
        return self.nodes.get(key, (None,))[0] == label

    def run(self, query, **p):
        self.calls.append(query)
        if query in self.fail_on:
            self.fail_on[query] -= 1
            if self.fail_on[query] < 0:
                raise RuntimeError('injected')
        key, owner = p.get('key'), p.get('owner')
        shape = [{'name': n, 'owningConstraint': n, 'entityType': 'NODE', 'labelsOrTypes': [lab],
                  'properties': [prop], 'state': 'ONLINE'}
                 for n, (lab, prop) in self.constraints.items()]
        fixed = {target.DATABASES: [{'name': DB, 'databaseID': 'id', 'type': 'standard',
                                     'currentStatus': 'online', 'access': 'read-write',
                                     'aliases': []}],
                 target.DB_INFO: [{'id': 'id', 'name': DB}],
                 target.CONSTRAINTS: [{**r, 'type': 'UNIQUENESS'} for r in shape],
                 target.INDEXES: [{**r, 'type': 'RANGE'} for r in shape],
                 target.COMPONENTS: [{'name': 'Neo4j Kernel'}],
                 runner.LAYER1_COUNTS: [{'item': 'RdfTerm', 'n': len(self.layer1)}]}
        if query in fixed:
            return fixed[query]
        if query == writer.LAYER1_TERMS:
            return [{'key': r['termKey']} for r in p['rows']
                    if self.layer1.get(r['termKey']) == r['id']]
        if query == writer.LOOKUP_SNAPSHOT:
            return [{'snapshot': dict(self.snapshots[key])}] if key in self.snapshots else []
        if query == writer.LOOKUP_RUN:
            return ([{'run': dict(self.runs[owner]), 'targets': list(self.targets[owner])}]
                    if owner in self.runs else [])
        if query == writer.INIT:
            self.snapshots.setdefault(key, {'key': key, 'state': 'LOADING', 'owner': owner,
                                            'manifestJson': p['manifest']})
            self.runs.setdefault(owner, {'id': owner, 'status': 'LOADING',
                                         'identity': p['identity'], 'metadataJson': p['metadata']})
            self.targets.setdefault(owner, [key])
            return [{'key': key}]
        if query == writer.GUARD:
            s, r = self.snapshots[key], self.runs[owner]
            ok = s['state'] == r['status'] == 'LOADING' and s['owner'] == owner
            return [{'key': key}] if ok else []
        if query in (writer.FINISH, writer.FAILED):
            s, r = self.snapshots[key], self.runs[owner]
            if r['status'] != 'LOADING':
                return []
            r['status'] = 'VALIDATED' if query == writer.FINISH else 'FAILED'
            if query == writer.FINISH or s['state'] == 'LOADING':
                s['state'] = r['status']
            return [{'key': key}]
        for label, text in writer.NODES.items():
            if query == text:
                return [self.merge(label, r) for r in p['rows']]
        for type_, text in writer.ASSERTIONS.items():
            if query == text:
                s, o, _ = ALL_TYPES[type_]
                return [self.merge('Assertion', r, ('SUBJECT', r['key'], r['subjectKey']),
                                   ('OBJECT', r['key'], r['objectKey'])) for r in p['rows']
                        if self.known(s, r['subjectKey']) and self.known(o, r['objectKey'])]
        if query == writer.EVIDENCES:
            return [self.merge('Evidence', r, ('EVIDENCE_FOR', r['key'], r['assertionKey']),
                               ('FROM_SOURCE', r['key'], r['sourceKey']),
                               ('INCLUDES', key, r['key'])) for r in p['rows']
                    if self.known('Assertion', r['assertionKey'])
                    and self.known('L2Source', r['sourceKey'])]
        if query == writer.CITES:
            return [self.merge('Evidence', r, ('CITES', r['key'], r['citesKey']))
                    for r in p['rows'] if self.known('Reference', r['citesKey'])]
        if query == runner.DUPLICATE_LINK:
            a = self.out('EVIDENCE_FOR', self.out('INCLUDES', key)[0])[0]
            self.links[('SUBJECT', a, self.out('SUBJECT', a)[0])] += 1
            return [{'key': a}]
        evidences = self.out('INCLUDES', key)
        assertions = {a for e in evidences for a in self.out('EVIDENCE_FOR', e)}

        def node(k, **extra):
            label, props = self.nodes[k]
            return {'labels': [label], 'payload': copy.deepcopy(props), **extra}
        if query == writer.EXPORT_EVIDENCES:
            return [node(e, included=n, assertions=self.out('EVIDENCE_FOR', e),
                         sources=self.out('FROM_SOURCE', e), cites=self.out('CITES', e))
                    for e, n in Counter(evidences).items()]
        if query == writer.EXPORT_ASSERTIONS:
            return [node(a, subjects=self.out('SUBJECT', a), objects=self.out('OBJECT', a))
                    for a in assertions]
        if query == writer.EXPORT_ENTITIES:
            return [node(k) for k in {n for a in assertions for t in ('SUBJECT', 'OBJECT')
                                      for n in self.out(t, a)}
                    | {r for e in evidences for r in self.out('CITES', e)}]
        if query == writer.EXPORT_SOURCES:
            return [node(k) for k in {s for e in evidences for s in self.out('FROM_SOURCE', e)}]
        raise AssertionError('Unrecognized fake query')


class FakeSession:
    def __init__(self, driver):
        self.driver = driver

    def __enter__(self):
        self.backup = None
        return self

    def __exit__(self, *args):
        pass

    def save(self):
        return {k: copy.deepcopy(getattr(self.driver, k)) for k in FakeDriver.STATE}

    def restore(self, backup):
        for k, v in backup.items():
            setattr(self.driver, k, v)

    def execute_read(self, callback, *args):
        return callback(self.driver, *args)

    def execute_write(self, callback, *args):
        backup = self.save()
        try:
            return callback(self.driver, *args)
        except Exception:
            self.restore(backup)
            raise

    @contextlib.contextmanager
    def begin_transaction(self, timeout):
        backup = self.save()
        yield Mock(run=self.driver.run, rollback=lambda: self.restore(backup))


class WriterTests(unittest.TestCase):
    def setUp(self):
        self.plan = small_plan()
        self.driver = FakeDriver(self.plan)
        self.key = writer.snapshot_key(self.plan)

    def load(self, plan=None, run_id='r1', driver=None):
        w = writer.Layer2Writer(driver or self.driver, database=DB, enabled=True)
        return w.import_plan(plan or self.plan, run_id=run_id)

    def test_import_publishes_and_replay_is_idempotent(self):
        report = self.load()
        self.assertTrue(report['passed'])
        self.assertEqual(report['evidences']['expected'], 6)
        self.assertEqual(self.driver.snapshots[self.key]['state'], 'VALIDATED')
        nodes, links = copy.deepcopy((self.driver.nodes, self.driver.links))
        self.driver.calls.clear()
        for run_id in ('r1', 'r2'):
            self.assertTrue(self.load(run_id=run_id)['passed'])
        self.assertEqual((nodes, links), (self.driver.nodes, self.driver.links))
        self.assertNotIn(writer.EVIDENCES, self.driver.calls)
        self.assertEqual(self.driver.runs['r2']['status'], 'VALIDATED')

    def test_maps_are_json_strings_and_absent_values_are_omitted(self):
        _, _, assertions, evidences = writer.to_rows(self.plan)
        for record in (*assertions, *evidences):
            for value in record.values():
                self.assertIsInstance(value, (str, float))
        self.assertEqual(sum('confidence' in e for e in evidences), 1)
        self.assertEqual(sum('citesKey' in e for e in evidences), 2)

    def test_gates_before_any_session(self):
        driver = Mock()
        for db in ('neo4j', 'system', None):
            with self.assertRaises(IntegrityError):
                writer.Layer2Writer(driver, database=db, enabled=True)
        with self.assertRaises(IntegrityError):
            writer.Layer2Writer(driver, database=DB).import_plan(self.plan, run_id='r')
        for run_id in ('', 'has space', 'x' * 129, None):
            with self.assertRaises(IntegrityError):
                self.load(run_id=run_id, driver=driver)
        altered = (replace(self.plan, fingerprint='0' * 64),
                   replace(self.plan, evidences=self.plan.evidences[1:]),
                   replace(self.plan, evidences=({**self.plan.evidences[0], 'status': 'reviewed-accepted'},
                                                 *self.plan.evidences[1:])),
                   replace(self.plan, assertions=({**self.plan.assertions[0], 'predicate': 'treats'},
                                                  *self.plan.assertions[1:])))
        for bad in altered:
            with self.assertRaises(IntegrityError):
                self.load(bad, driver=driver)
        driver.session.assert_not_called()

    def test_missing_constraint_or_layer1_class_stops_before_writing(self):
        del self.driver.constraints['l2_evidence_key']
        with self.assertRaises(IntegrityError):
            self.load()
        self.driver.constraints = dict(writer.REQUIRED)
        self.driver.layer1 = {}
        with self.assertRaises(IntegrityError):
            self.load()
        self.assertNotIn(writer.INIT, self.driver.calls)
        self.assertEqual((self.driver.nodes, self.driver.snapshots), ({}, {}))

    def test_an_extended_plan_needs_its_own_constraints(self):
        plan = small_plan(extended=True)
        self.driver.layer1 = {e['termKey']: e['id'] for e in plan.entities if e['kind'] == 'VhoClass'}
        with self.assertRaises(IntegrityError):
            self.load(plan)
        self.assertEqual((self.driver.nodes, self.driver.snapshots), ({}, {}))
        self.driver.constraints.update(writer.EXTENDED_REQUIRED)
        self.assertTrue(self.load(plan)['passed'])
        self.assertEqual({label for label, _ in self.driver.nodes.values()} & set(ALL_KINDS),
                         set(ALL_KINDS))
        # The core plan still loads next to it and shares its nodes.
        self.assertTrue(self.load(run_id='r2')['passed'])
        self.assertEqual(len(self.driver.snapshots), 2)

    def test_failure_is_recorded_and_not_retried(self):
        self.driver.fail_on = {writer.EVIDENCES: 0}
        with self.assertRaises(RuntimeError):
            self.load()
        self.assertEqual(self.driver.snapshots[self.key]['state'], 'FAILED')
        self.driver.fail_on = {}
        for run_id in ('r1', 'r2'):
            with self.assertRaises(IntegrityError):
                self.load(run_id=run_id)

    def test_interrupted_import_continues_only_with_the_same_run(self):
        self.driver.fail_on = {writer.EVIDENCES: 0, writer.FAILED: 0}  # process killed
        with self.assertRaises(RuntimeError):
            self.load()
        self.driver.fail_on = {}
        self.assertEqual(self.driver.snapshots[self.key]['state'], 'LOADING')
        with self.assertRaises(IntegrityError):
            self.load(run_id='r2')
        self.assertTrue(self.load(run_id='r1')['passed'])

    def test_run_id_cannot_serve_two_plans(self):
        self.load()
        with self.assertRaises(IntegrityError):
            self.load(small_plan('other method'))
        self.assertEqual(len(self.driver.snapshots), 1)

    def test_second_plan_shares_nodes_without_conflict(self):
        self.load()
        other = small_plan('other method')  # same claims, one evidence made differently
        self.assertTrue(self.load(other, run_id='r2')['passed'])
        self.assertTrue(self.load(run_id='r3')['passed'])
        self.assertEqual(sum(label == 'Evidence' for label, _ in self.driver.nodes.values()), 7)
        self.assertEqual(sum(label == 'Assertion' for label, _ in self.driver.nodes.values()), 5)

    def test_altered_stored_node_is_detected(self):
        self.load()
        taxon = next(e['key'] for e in self.plan.entities if e['kind'] == 'Taxon')
        self.driver.nodes[taxon][1]['scientificName'] = 'changed'
        with self.assertRaises(IntegrityError):
            self.load(run_id='r2')
        with self.assertRaises(IntegrityError):
            self.load(small_plan('other method'), run_id='r3')

    def test_validator_rejects_each_kind_of_corruption(self):
        self.load()
        good = writer.export_snapshot(self.driver, self.key)
        self.assertTrue(writer.validate_export(self.plan, good)['passed'])

        def cited(x):
            return next(e for e in x['evidences'] if e['cites'])
        corruptions = {
            'missing': lambda x: x['entities'].pop(),
            'duplicate row': lambda x: x['sources'].append(x['sources'][0]),
            'extra': lambda x: x['entities'].append({'labels': ['Taxon'], 'payload': {'key': 'x'}}),
            'property': lambda x: x['evidences'][0]['payload'].update(status='reviewed-accepted'),
            'extra property': lambda x: x['assertions'][0]['payload'].update(note='x'),
            'label': lambda x: x['entities'][0]['labels'].append('Other'),
            'double subject': lambda x: x['assertions'][0]['subjects'].append('x'),
            'wrong object': lambda x: x['assertions'][0].update(objects=['x']),
            'no source': lambda x: x['evidences'][0].update(sources=[]),
            'double include': lambda x: x['evidences'][0].update(included=2),
            'lost citation': lambda x: cited(x).update(cites=[])}
        for name, corrupt in corruptions.items():
            bad = copy.deepcopy(good)
            corrupt(bad)
            with self.subTest(name):
                self.assertFalse(writer.validate_export(self.plan, bad)['passed'])

    def test_smoke_test_leaves_nothing(self):
        w = writer.Layer2Writer(self.driver, database=DB, enabled=True)
        self.assertTrue(w.smoke_test(self.plan, run_id='smoke')['passed'])
        self.assertIn(writer.EVIDENCES, self.driver.calls)
        self.assertEqual((self.driver.nodes, self.driver.snapshots, self.driver.runs), ({}, {}, {}))

    def test_batches_respect_limits_and_lose_nothing(self):
        records = [{'key': str(i)} for i in range(1001)]
        sizes = [len(b) for b in writer.batches(records)]
        self.assertEqual(sizes, [500, 500, 1])
        self.assertEqual([r for b in writer.batches(records, max_bytes=30) for r in b], records)
        with self.assertRaises(IntegrityError):
            list(writer.batches(records, max_bytes=5))

    def test_subset_covers_every_assertion_type(self):
        part = verify_plan(subset(self.plan, 1))
        self.assertEqual({a['type'] for a in part.assertions}, set(ASSERTION_TYPES))
        self.assertEqual(len(part.evidences), len(ASSERTION_TYPES))


class CypherContractTests(unittest.TestCase):
    QUERIES = {n: q for n, q in vars(writer).items() if isinstance(q, str) and 'RETURN' in q}

    def test_row_writes_are_slotted_and_lookups_hinted(self):
        writes = [*writer.NODES.values(), *writer.ASSERTIONS.values(), writer.EVIDENCES, writer.CITES]
        self.assertEqual(len(writes), len(ALL_KINDS) + 1 + len(ALL_TYPES) + 2)
        constrained = {**writer.REQUIRED, **writer.EXTENDED_REQUIRED}.values()
        for query in writes:
            self.assertTrue(query.startswith('CYPHER runtime=slotted\n'))
            for var, label, rest in re.findall(r'MATCH \((\w+):(\w+) \{key:row\.\w+\}\)(.*)', query):
                self.assertEqual(rest.strip(), f'USING INDEX {var}:{label}(key)')
                self.assertIn((label, 'key'), constrained)

    def test_no_ddl_delete_or_layer1_write(self):
        everything = [*self.QUERIES.values(), *writer.NODES.values(), *writer.ASSERTIONS.values()]
        for query in everything:
            self.assertNotRegex(query, r'\b(DELETE|DETACH|REMOVE|DROP|CREATE (CONSTRAINT|INDEX))\b')
            self.assertNotRegex(query, r'(MERGE|CREATE) \(\w*:(Rdf|Import|SourceArtifact)')

    def test_constraint_script_matches_the_code(self):
        for name, required in (('layer2_constraints', writer.REQUIRED),
                               ('layer2_constraints_extended', writer.EXTENDED_REQUIRED)):
            path = Path(__file__).parents[1] / f'tools/{name}.cypher'
            lines = path.read_text(encoding='utf-8').splitlines()
            self.assertEqual([x for x in lines if not x.startswith('//')],
                             writer.constraints_script(required).splitlines())
        self.assertEqual(len(writer.REQUIRED), 11)
        self.assertEqual(writer.required_for(small_plan()), writer.REQUIRED)
        self.assertFalse(set(writer.REQUIRED) & set(writer.EXTENDED_REQUIRED))
        self.assertFalse(set(writer.REQUIRED) & set(target.REQUIRED))

    def test_every_transaction_has_a_timeout(self):
        for module in (writer, runner):
            src = inspect.getsource(module)
            self.assertNotIn('begin_transaction()', src)
            for name in re.findall(r'\n +def (\w+)\(tx\)', src):
                self.assertRegex(src, rf'@(bounded|unit_of_work\(timeout=[\w.]+\))\s+def {name}\(tx\)')


class RunnerTests(unittest.TestCase):
    ENV = {'NEO4J_USERNAME': 'u', 'NEO4J_PASSWORD': 'not-a-real-secret'}

    def setUp(self):
        self.plan = small_plan()
        self.driver = FakeDriver(self.plan)

    def run_cli(self, *args, env=None):
        factory = Mock(return_value=self.driver)
        with patch.dict(os.environ, self.ENV if env is None else env, clear=env is not None), \
                contextlib.redirect_stderr(io.StringIO()), \
                patch.object(runner, 'rollback_probes', return_value=[]):
            result = runner.run(['--database', DB, *args], driver_factory=factory,
                                plan_factory=lambda qids, gbif_snapshot, books: (self.plan, {}))
        return result, factory

    def test_default_is_offline(self):
        result, factory = self.run_cli()
        self.assertFalse(result['connectionOpened'])
        factory.assert_not_called()

    def test_extended_reaches_the_builder_only_when_asked_for(self):
        for args, expected in (((), {}), (('--extended',), {'extended': True})):
            factory = Mock(return_value=(self.plan, {}))
            result = runner.run(['--database', DB, *args], plan_factory=factory)
            self.assertEqual({k: v for k, v in factory.call_args.kwargs.items() if k == 'extended'},
                             expected)
            self.assertEqual(result['plan'].get('extended', False), bool(args))

    def test_write_flags_and_credentials_are_required(self):
        for args in (('--execute-writes',), ('--execute-writes', '--confirm-database', DB),
                     ('--execute-writes', '--exclusive-writer', '--confirm-database', 'neo4j')):
            with self.assertRaises(IntegrityError):
                self.run_cli(*args)
        with self.assertRaises(IntegrityError):
            self.run_cli('--read-only', env={})
        self.assertEqual(self.driver.calls, [])

    def test_read_only_never_writes(self):
        result, _ = self.run_cli('--read-only')
        self.assertTrue(result['vhoClassesFoundInLayer1'])
        self.assertEqual((self.driver.nodes, self.driver.snapshots), ({}, {}))
        self.assertNotIn(writer.INIT, self.driver.calls)

    def test_full_suite_on_the_double(self):
        result, _ = self.run_cli('--execute-writes', '--confirm-database', DB,
                                 '--exclusive-writer', '--run-id', 'mine')
        self.assertTrue(result['validation']['passed'] and result['idempotency']['passed'])
        self.assertTrue(result['duplicateLinkRejected'] and result['smokeTest']['passed'])
        self.assertEqual(result['runId'], 'mine')
        self.assertEqual(len(self.driver.snapshots), 1)  # the smoke snapshot was rolled back
        self.assertNotIn('not-a-real-secret', json.dumps(result, default=str))

    def test_foreign_error_text_is_not_printed(self):
        out = io.StringIO()
        with patch.object(runner, 'run', side_effect=RuntimeError('password=hunter2')), \
                contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
            runner.main()
        self.assertNotIn('hunter2', out.getvalue())


if __name__ == '__main__':
    unittest.main()
