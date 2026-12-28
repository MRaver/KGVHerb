import io
import os
import tempfile
import unittest
import zipfile
from pathlib import Path

from vietherb_enrichment import remote_zip as rz
from vietherb_ontology.pipeline import IntegrityError

CSV = 'speciesKey,scientificName,vietnameseName\n1,Ricinus communis,Thầu dầu\n'.encode('utf-8')


def make_zip(image_bytes=300_000):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_STORED) as zf:
        zf.writestr('Archive/images/a.jpg', os.urandom(image_bytes))
        zf.writestr('Archive/metadata/species.csv', CSV)
        zf.writestr('Archive/images/b.jpg', os.urandom(image_bytes))
    return buf.getvalue()


class FakeResp(io.BytesIO):
    def __init__(self, data, status, headers):
        super().__init__(data)
        self.status, self.headers = status, headers

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def range_opener(blob, honour=True):
    def opener(req, timeout):
        start, end = map(int, req.get_header('Range').split('=')[1].split('-'))
        if not honour:
            return FakeResp(blob, 200, {})
        part = blob[start:end + 1]
        return FakeResp(part, 206, {'Content-Range': f'bytes {start}-{end}/{len(blob)}'})
    return opener


class RemoteZipTests(unittest.TestCase):
    def test_range_file_lists_and_extracts_only_what_is_needed(self):
        blob = make_zip()
        f = rz.HttpRangeFile('https://example.org/a.zip', opener=range_opener(blob), block=4096)
        names = [m['name'] for m in rz.list_members(f)]
        self.assertIn('Archive/metadata/species.csv', names)
        with tempfile.TemporaryDirectory() as tmp:
            files = rz.extract(f, ['*.csv'], tmp)
            self.assertEqual(Path(tmp, 'species.csv').read_bytes(), CSV)
        self.assertEqual(len(files), 1)
        self.assertEqual(files[0]['bytes'], len(CSV))
        self.assertLess(f.bytes_fetched, len(blob) / 4)  # images were never transferred

    def test_server_without_range_support_is_rejected(self):
        with self.assertRaises(IntegrityError):
            rz.HttpRangeFile('https://example.org/a.zip', opener=range_opener(make_zip(10), False))

    def test_local_extract_never_overwrites_and_requires_a_match(self):
        blob = io.BytesIO(make_zip(10))
        with tempfile.TemporaryDirectory() as tmp:
            rz.extract(blob, ['species.csv'], tmp)
            with self.assertRaises(IntegrityError):
                rz.extract(io.BytesIO(blob.getvalue()), ['species.csv'], tmp)
            with self.assertRaises(IntegrityError):
                rz.extract(io.BytesIO(blob.getvalue()), ['*.xlsx'], tmp)

    def test_corrupted_member_fails_crc_check(self):
        blob = bytearray(make_zip(10))
        i = blob.find('Thầu'.encode('utf-8'))
        blob[i] ^= 0xFF
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(zipfile.BadZipFile):
                rz.extract(io.BytesIO(bytes(blob)), ['*.csv'], tmp)
            self.assertFalse(Path(tmp, 'species.csv').exists())
            self.assertFalse(Path(tmp, 'species.csv.part').exists())


if __name__ == '__main__':
    unittest.main()
