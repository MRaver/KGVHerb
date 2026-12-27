"""List and extract selected members of a (possibly remote) ZIP archive.

Remote mode reads the archive through HTTP Range requests, so only the central
directory and the chosen members are transferred (e.g. a metadata CSV out of a
21 GB image archive). Local mode reads an already downloaded archive.

The download URL is read from the environment variable SCIDB_ARCHIVE_URL and
is never written to disk or printed: ScienceDB links embed the account name.
Extracted members get a committed manifest with size, CRC-32 (verified by
zipfile on read), SHA-256 and retrieval time. Extracted data are data only.
"""
import argparse
import fnmatch
import hashlib
import io
import json
import os
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from vietherb_ontology.pipeline import IntegrityError

from .acquire import USER_AGENT

ROOT = Path(__file__).resolve().parents[2]
URL_ENV = 'SCIDB_ARCHIVE_URL'
BLOCK = 1 << 20


class HttpRangeFile(io.RawIOBase):
    """Seekable read-only view of a remote file via HTTP Range requests."""

    def __init__(self, url, opener=urllib.request.urlopen, block=BLOCK):
        self.url, self.opener, self.block = url, opener, block
        self.pos, self.bytes_fetched, self.requests = 0, 0, 0
        self._cache = {}
        head = self._range(0, 0)
        if head['status'] != 206 or not head['content_range']:
            raise IntegrityError('Server does not honour HTTP Range requests')
        self.size = int(head['content_range'].rsplit('/', 1)[1])

    def _range(self, start, end):
        req = urllib.request.Request(self.url, headers={'User-Agent': USER_AGENT,
                                                        'Range': f'bytes={start}-{end}'})
        with self.opener(req, timeout=120) as resp:
            data = resp.read()
            status = getattr(resp, 'status', None) or resp.getcode()
            content_range = resp.headers.get('Content-Range')
        self.requests += 1
        self.bytes_fetched += len(data)
        return {'status': status, 'content_range': content_range, 'data': data}

    def _block(self, index):
        if index not in self._cache:
            start = index * self.block
            end = min(start + self.block, self.size) - 1
            got = self._range(start, end)
            if got['status'] != 206 or len(got['data']) != end - start + 1:
                raise IntegrityError('Short or non-partial response for a byte range')
            if len(self._cache) > 64:
                self._cache.clear()
            self._cache[index] = got['data']
        return self._cache[index]

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=io.SEEK_SET):
        base = {io.SEEK_SET: 0, io.SEEK_CUR: self.pos, io.SEEK_END: self.size}[whence]
        self.pos = max(0, base + offset)
        return self.pos

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.size - self.pos
        n = max(0, min(n, self.size - self.pos))
        out = bytearray()
        while len(out) < n:
            index, offset = divmod(self.pos, self.block)
            chunk = self._block(index)[offset:offset + n - len(out)]
            out += chunk
            self.pos += len(chunk)
        return bytes(out)

    def readinto(self, buffer):
        data = self.read(len(buffer))
        buffer[:len(data)] = data
        return len(data)


def list_members(fileobj):
    with zipfile.ZipFile(fileobj) as zf:
        return [{'name': i.filename, 'bytes': i.file_size, 'compressedBytes': i.compress_size,
                 'crc32': f'{i.CRC:08x}'} for i in zf.infolist() if not i.is_dir()]


def extract(fileobj, patterns, dest_dir, now=lambda: datetime.now(timezone.utc)):
    """Extract members whose base name matches any glob; never overwrite."""
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    out = []
    with zipfile.ZipFile(fileobj) as zf:
        chosen = [i for i in zf.infolist() if not i.is_dir() and
                  any(fnmatch.fnmatch(Path(i.filename).name, p) for p in patterns)]
        if not chosen:
            raise IntegrityError('No archive member matches the requested patterns')
        names = [Path(i.filename).name for i in chosen]
        if len(set(names)) != len(names):
            raise IntegrityError('Matching members share a base name; give exact patterns')
        for info in chosen:
            target = dest_dir / Path(info.filename).name
            if target.exists():
                raise IntegrityError('Target exists; refusing to overwrite')
            part = target.with_name(target.name + '.part')
            sha = hashlib.sha256()
            try:
                with zf.open(info) as src, open(part, 'wb') as dst:  # zipfile checks CRC-32
                    for chunk in iter(lambda: src.read(BLOCK), b''):
                        sha.update(chunk)
                        dst.write(chunk)
            except BaseException:
                part.unlink(missing_ok=True)
                raise
            os.replace(part, target)
            out.append({'member': info.filename, 'file': target.name, 'bytes': info.file_size,
                        'crc32': f'{info.CRC:08x}', 'sha256': sha.hexdigest(),
                        'extractedUtc': now().isoformat()})
    return out


def _open(args):
    if args.local:
        return open(args.local, 'rb'), {'mode': 'local', 'archiveBytes': args.local.stat().st_size}
    url = os.environ.get(URL_ENV)
    if not url:
        raise IntegrityError(f'Set {URL_ENV} (download link) in the environment')
    f = HttpRangeFile(url)
    return f, {'mode': 'http-range', 'archiveBytes': f.size}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('list', 'extract'))
    parser.add_argument('--local', type=Path, help='read a downloaded archive instead of the URL')
    parser.add_argument('--pattern', action='append', default=[],
                        help='glob on member base name, e.g. "*.csv" (repeatable)')
    parser.add_argument('--artifact', default='sciencedb-013q9')
    parser.add_argument('--dest', type=Path, default=ROOT / 'data/raw/sciencedb/013q9')
    args = parser.parse_args(argv)
    fileobj, info = _open(args)
    with fileobj:
        if args.command == 'list':
            members = list_members(fileobj)
            exts = {}
            for m in members:
                ext = Path(m['name']).suffix.lower() or '(none)'
                exts[ext] = exts.get(ext, 0) + 1
            small = [m for m in members if Path(m['name']).suffix.lower() in
                     ('.csv', '.tsv', '.txt', '.json', '.md', '.xlsx', '.xml')]
            print(json.dumps({**info, 'members': len(members), 'byExtension': exts,
                              'nonImageMembers': small[:200]}, ensure_ascii=False, indent=2))
        else:
            if not args.pattern:
                raise IntegrityError('Give at least one --pattern for extract')
            files = extract(fileobj, args.pattern, args.dest)
            manifest = {'artifact': args.artifact, 'source': 'sciencedb',
                        'title': 'Viet Medi Species 2026', 'doi': '10.57760/sciencedb.013q9',
                        'version': 'V1', 'license': 'CC-BY-4.0',
                        'archive': {'name': 'Archive.zip', **info},
                        'downloadUrl': 'withheld: authenticated ScienceDB link (contains account)',
                        'patterns': args.pattern,
                        'rawDir': str(args.dest.relative_to(ROOT)).replace('\\', '/'),
                        'files': files}
            if info['mode'] == 'http-range':
                manifest['archive']['bytesFetched'] = fileobj.bytes_fetched
            out = ROOT / 'data/manifests' / f'{args.artifact}.json'
            if out.exists():
                raise IntegrityError('Manifest exists; refusing to overwrite')
            out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n',
                           encoding='utf-8', newline='\n')
            print(json.dumps({'manifest': out.name, 'files': files}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
