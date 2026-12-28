import hashlib
import io
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from vietherb_enrichment import acquire as acq
from vietherb_ontology.pipeline import IntegrityError

PAYLOAD = b'col_a,col_b\n1,2\n'
SPEC = {
    'test-artifact': {
        'source': 'demo', 'version': 'v1', 'record': 'https://example.org/r/1',
        'doi': '10.0000/demo', 'title': 'Demo', 'publicationDate': '2026-01-01',
        'license': 'CC0-1.0',
        'files': {'data.csv': ('md5', hashlib.md5(PAYLOAD).hexdigest(), len(PAYLOAD))},
        'url': 'https://example.org/files/{name}',
    }
}
NOW = lambda: datetime(2026, 12, 10, tzinfo=timezone.utc)


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def opener_for(body, calls):
    def opener(request, timeout):
        calls.append(request.full_url)
        assert request.get_header('User-agent') == acq.USER_AGENT
        return FakeResponse(body)
    return opener


class AcquireTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.raw, self.manifests = base / 'raw', base / 'manifests'
        self.patch = patch.dict(acq.ARTIFACTS, SPEC, clear=True)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def run_acquire(self, body=PAYLOAD, calls=None):
        calls = [] if calls is None else calls
        return acq.acquire('test-artifact', raw=self.raw, manifests=self.manifests,
                           opener=opener_for(body, calls), now=NOW)

    def test_download_verifies_and_writes_manifest(self):
        m = self.run_acquire()
        f = m['files'][0]
        self.assertEqual(f['sha256'], hashlib.sha256(PAYLOAD).hexdigest())
        self.assertEqual(f['bytes'], len(PAYLOAD))
        self.assertEqual(f['rawPath'], 'data/raw/demo/v1/data.csv')
        self.assertEqual(f['retrievedUtc'], '2026-12-10T00:00:00+00:00')
        self.assertEqual((self.raw / 'demo' / 'v1' / 'data.csv').read_bytes(), PAYLOAD)
        saved = json.loads((self.manifests / 'test-artifact.json').read_text(encoding='utf-8'))
        self.assertEqual(saved['license'], 'CC0-1.0')
        self.assertEqual(saved['doi'], '10.0000/demo')

    def test_checksum_mismatch_keeps_nothing(self):
        with self.assertRaises(IntegrityError):
            self.run_acquire(body=b'tampered')
        self.assertEqual(list((self.raw / 'demo' / 'v1').iterdir()), [])
        self.assertFalse((self.manifests / 'test-artifact.json').exists())

    def test_existing_file_is_verified_not_redownloaded(self):
        self.run_acquire()
        calls = []
        m = self.run_acquire(calls=calls)
        self.assertEqual(calls, [])
        self.assertEqual(m['files'][0]['retrievedUtc'], '2026-12-10T00:00:00+00:00')

    def test_corrupted_existing_file_is_rejected(self):
        self.run_acquire()
        (self.raw / 'demo' / 'v1' / 'data.csv').write_bytes(b'changed on disk')
        with self.assertRaises(IntegrityError):
            self.run_acquire()

    def test_url_may_be_given_per_file(self):
        spec = {**SPEC['test-artifact'], 'url': {'data.csv': 'https://example.org/files/42'}}
        with patch.dict(acq.ARTIFACTS, {'test-artifact': spec}):
            calls = []
            m = self.run_acquire(calls=calls)
        self.assertEqual(calls, ['https://example.org/files/42'])
        self.assertEqual(m['files'][0]['url'], 'https://example.org/files/42')
        self.assertEqual((self.raw / 'demo' / 'v1' / 'data.csv').read_bytes(), PAYLOAD)

    def test_unknown_artifact_rejected(self):
        with self.assertRaises(IntegrityError):
            acq.acquire('nope', raw=self.raw, manifests=self.manifests)

    def test_pinned_artifacts_are_fully_specified(self):
        self.patch.stop()
        try:
            lotus = acq.ARTIFACTS['lotus-frozen-260413']
            self.assertEqual(lotus['doi'], '10.5281/zenodo.19360665')
            self.assertEqual(lotus['license'], 'CC-BY-4.0')
            self.assertEqual(acq.ARTIFACTS['duke-ethnobotany-2016']['license'], 'CC0-1.0')
            for spec in acq.ARTIFACTS.values():
                if isinstance(spec['url'], dict):
                    self.assertEqual(set(spec['url']), set(spec['files']))
                for alg, digest, size in spec['files'].values():
                    self.assertEqual(alg, 'md5')
                    self.assertRegex(digest, r'^[0-9a-f]{32}$')
                    self.assertGreater(size, 0)
        finally:
            self.patch.start()


if __name__ == '__main__':
    unittest.main()
