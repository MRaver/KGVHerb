"""Snapshot identity must depend on source bytes, not on file location.

Synthetic RDF fixtures are technical data only; no medical evidence asserted.
"""
import shutil
import tempfile
import unittest
from pathlib import Path

from vietherb_ontology.import_plan import build_plan, plan_from_bytes, verify_plan
from vietherb_ontology.inventory import load_graph
from vietherb_ontology.pipeline import (BASELINE_SHA256, CONTENT_BASE_PREFIX, IntegrityError,
                                        content_base, encode_graph, parse_bytes, parse_source)

ROOT = Path(__file__).parents[1]
ONTOLOGY = ROOT / 'src' / 'VHO.owl'

RELATIVE_XML = b'''<?xml version="1.0"?>
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns:t="urn:test:">
  <rdf:Description rdf:about="relative-thing"><t:p rdf:resource="#frag"/></rdf:Description>
</rdf:RDF>'''

ABSOLUTE_XML = b'''<?xml version="1.0"?>
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns:t="urn:test:">
  <rdf:Description rdf:about="urn:test:s"><t:p rdf:resource="urn:test:o"/></rdf:Description>
</rdf:RDF>'''


class SnapshotIdentityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        tmp = Path(cls.tmp.name)
        # Same bytes at two different locations, one with non-ASCII/space path.
        cls.copy_a = tmp / 'a' / 'VHO.owl'
        cls.copy_b = tmp / 'thư mục khác' / 'nested' / 'VHO.owl'
        for copy in (cls.copy_a, cls.copy_b):
            copy.parent.mkdir(parents=True)
            shutil.copyfile(ONTOLOGY, copy)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_parse_source_identity_is_location_independent(self):
        _, a = parse_source(self.copy_a, BASELINE_SHA256)
        _, b = parse_source(self.copy_b, BASELINE_SHA256)
        self.assertEqual(a['snapshotKey'], b['snapshotKey'])
        self.assertEqual(a['effectiveBaseIRI'], content_base(BASELINE_SHA256))
        self.assertNotEqual(a['path'], b['path'])  # path kept as run metadata only

    def test_build_plan_identity_is_location_independent(self):
        a = build_plan(self.copy_a, expected_sha256=BASELINE_SHA256).manifest
        b = build_plan(self.copy_b, expected_sha256=BASELINE_SHA256).manifest
        self.assertEqual(a['snapshotKey'], b['snapshotKey'])
        self.assertEqual(a['contentFingerprint'], b['contentFingerprint'])
        without_path = lambda m: {k: v for k, v in m.items() if k != 'path'}
        self.assertEqual(without_path(a), without_path(b))
        self.assertTrue(all('file:' not in str(v) for v in without_path(a).values()))

    def test_parse_source_and_build_plan_agree(self):
        _, parsed = parse_source(ONTOLOGY, BASELINE_SHA256)
        planned = build_plan(ONTOLOGY, expected_sha256=BASELINE_SHA256).manifest
        self.assertEqual(parsed['snapshotKey'], planned['snapshotKey'])

    def test_vho_content_is_invariant_to_parser_base(self):
        # VHO declares xml:base, so changing the parser base must not change
        # a single term or triple: the fix alters identity, never content.
        raw = ONTOLOGY.read_bytes()
        old = encode_graph(parse_bytes(raw, base=ONTOLOGY.resolve().as_uri()))
        new = encode_graph(parse_bytes(raw, base=content_base(BASELINE_SHA256)))
        self.assertEqual(old, new)
        self.assertEqual(len(new[1]), 2646)

    def test_inventory_loader_is_location_independent(self):
        a, b = load_graph(self.copy_a), load_graph(self.copy_b)
        self.assertEqual(set(a), set(b))
        self.assertEqual(len(a), 2646)

    def test_verified_plan_round_trips(self):
        plan = build_plan(self.copy_b, expected_sha256=BASELINE_SHA256)
        _, manifest, _, triples = verify_plan(plan)
        self.assertTrue(manifest['effectiveBaseIRI'].startswith(CONTENT_BASE_PREFIX))
        self.assertEqual(len(triples), 2646)

    def test_relative_iri_rejected_under_default_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'relative.rdf'
            path.write_bytes(RELATIVE_XML)
            with self.assertRaises(IntegrityError):
                parse_source(path)
            with self.assertRaises(IntegrityError):
                build_plan(path)
            with self.assertRaises(IntegrityError):
                load_graph(path)

    def test_relative_iri_accepted_with_explicit_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'relative.rdf'
            path.write_bytes(RELATIVE_XML)
            graph, manifest = parse_source(path, base='http://example.org/doc')
        self.assertEqual(manifest['effectiveBaseIRI'], 'http://example.org/doc')
        subjects = {str(s) for s in graph.subjects()}
        self.assertEqual(subjects, {'http://example.org/relative-thing'})

    def test_explicit_base_is_part_of_identity(self):
        a = plan_from_bytes(ABSOLUTE_XML, base='http://example.org/a').manifest
        b = plan_from_bytes(ABSOLUTE_XML, base='http://example.org/b').manifest
        self.assertNotEqual(a['snapshotKey'], b['snapshotKey'])

    def test_invalid_explicit_base_rejected(self):
        for bad in ('', 123):
            with self.assertRaises(IntegrityError):
                parse_source(ONTOLOGY, BASELINE_SHA256, base=bad)

    def test_tampered_synthetic_base_rejected_by_verify(self):
        from dataclasses import replace
        import json
        plan = build_plan(ONTOLOGY, expected_sha256=BASELINE_SHA256)
        manifest = plan.manifest
        manifest['effectiveBaseIRI'] = content_base('0' * 64)
        tampered = replace(plan, manifest_json=json.dumps(manifest))
        with self.assertRaises(IntegrityError):
            verify_plan(tampered)


if __name__ == '__main__':
    unittest.main()
