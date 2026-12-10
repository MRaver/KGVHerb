"""Static contracts on Cypher text; not proof of server behavior."""
import re
import unittest

from vietherb_ontology.neo4j_io import TRIPLES, TRIPLES_BODY
from vietherb_ontology.target import REQUIRED


class TriplesQueryContract(unittest.TestCase):
    def test_every_term_lookup_forces_the_key_index(self):
        # Without hints, stale statistics on a fresh database led to a
        # cartesian label-scan plan that never finished (HANDOFF 5c).
        lookups = re.findall(r'MATCH \((\w):RdfTerm \{key:row\.(\w+)\}\)(.*)', TRIPLES)
        self.assertEqual([(v, k) for v, k, _ in lookups],
                         [('s', 'subjectKey'), ('p', 'predicateKey'), ('o', 'objectKey')])
        for var, _, rest in lookups:
            self.assertEqual(rest.strip(), f'USING INDEX {var}:RdfTerm(key)')

    def test_hinted_index_is_a_preflight_verified_constraint(self):
        self.assertEqual(REQUIRED['rdf_term_key'], ('RdfTerm', 'key'))

    def test_triples_runtime_is_pinned_to_slotted(self):
        # Pipelined hung above 128 rows on 2026.10.2 (HANDOFF 5c, H4).
        self.assertTrue(TRIPLES.startswith('CYPHER runtime=slotted\n'))
        self.assertEqual(TRIPLES.count('CYPHER'), 1)
        self.assertTrue(TRIPLES.endswith(TRIPLES_BODY))
        self.assertNotIn('CYPHER', TRIPLES_BODY)

    def test_diagnostics_prefix_the_body_not_the_pinned_query(self):
        import inspect
        from vietherb_ontology import diagnose_triples
        src = inspect.getsource(diagnose_triples)
        self.assertNotRegex(src, r'\+ TRIPLES\b(?!_BODY)')
        self.assertEqual(src.count("' + TRIPLES_BODY"), 2)


class TransactionTimeoutContract(unittest.TestCase):
    def test_write_callbacks_carry_server_side_timeout(self):
        from vietherb_ontology.neo4j_io import TX_TIMEOUT_SECONDS, write_terms, write_triples
        from vietherb_ontology.integration_runner import snapshot_counts
        for callback in (write_terms, write_triples, snapshot_counts):
            self.assertEqual(getattr(callback, 'timeout', None), TX_TIMEOUT_SECONDS,
                             callback.__name__)

    def test_writer_and_runner_bound_every_transaction(self):
        # Managed closures are defined inline, so check the source contract.
        import inspect
        from vietherb_ontology import integration_runner, writer
        src = inspect.getsource(writer)
        for name in ('initialize', 'finish', 'fail'):
            self.assertRegex(src, rf'@bounded\s+def {name}\(tx\)')
        runner = inspect.getsource(integration_runner)
        self.assertNotIn('begin_transaction()', runner)
        self.assertEqual(runner.count('begin_transaction(timeout=TX_TIMEOUT_SECONDS)'), 3)


if __name__ == '__main__':
    unittest.main()
