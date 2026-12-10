"""Static contracts on Cypher text; not proof of server behavior."""
import re
import unittest

from vietherb_ontology.neo4j_io import TRIPLES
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


if __name__ == '__main__':
    unittest.main()
