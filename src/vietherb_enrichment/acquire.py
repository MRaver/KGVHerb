"""Checksummed, provenance-recording download of public source artifacts.

Every artifact lands in data/raw/<source>/<version>/ (git-ignored) and gets a
committed JSON manifest in data/manifests/ with URL, DOI, licence, retrieval
time, size, SHA-256 and the publisher checksum it was verified against.

Downloaded files are data only: never imported or executed.
"""
import argparse
import hashlib
import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from vietherb_ontology.pipeline import IntegrityError

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / 'data' / 'raw'
MANIFESTS = ROOT / 'data' / 'manifests'
USER_AGENT = 'research-data-client'  # generic on purpose: no project or personal name
CHUNK = 1 << 20

# Pinned artifacts. Publisher checksums copied from the Zenodo records API
# (2026-12-10); a mismatch aborts and nothing is kept.
ARTIFACTS = {
    'lotus-frozen-260413': {
        'source': 'lotus', 'version': '260413',
        'record': 'https://zenodo.org/records/19360665',
        'doi': '10.5281/zenodo.19360665',
        'title': 'The LOTUS Initiative for Open Natural Products Research: '
                 'frozen dataset union wikidata (with metadata)',
        'publicationDate': '2026-04-13', 'license': 'CC-BY-4.0',
        'files': {
            '260413_frozen.csv.gz': ('md5', 'cf0cf2afa2ca4d758b68f2e39d466f5d', 20594507),
            '260413_frozen_metadata.csv.gz': ('md5', 'b17048b3b77daae9ab1e480b6591aabd', 90298678),
            '260413_changes_report.txt': ('md5', 'a166d5e34250254389f67605511005a3', 374),
            'lotus_exporter.py': ('md5', 'af9209282f5e04586f22ed308cce66d7', 106800),
        },
        'url': 'https://zenodo.org/records/19360665/files/{name}?download=1',
    },
    # Earlier releases, only to see how old a record is (checksums copied 2026-12-28).
    'lotus-frozen-211220': {
        'source': 'lotus', 'version': '211220',
        'record': 'https://zenodo.org/records/5794107',
        'doi': '10.5281/zenodo.5794107',
        'title': 'The LOTUS Initiative for Open Natural Products Research: '
                 'frozen dataset union wikidata (with metadata)',
        'publicationDate': '2021-12-20', 'license': 'CC-BY-4.0',
        'files': {'211220_frozen.csv.gz': ('md5', 'd24ace51ef80a4f00672321f6ef8d595', 17584085)},
        'url': 'https://zenodo.org/records/5794107/files/{name}?download=1',
    },
    'lotus-frozen-230106': {
        'source': 'lotus', 'version': '230106',
        'record': 'https://zenodo.org/records/7534071',
        'doi': '10.5281/zenodo.7534071',
        'title': 'The LOTUS Initiative for Open Natural Products Research: '
                 'frozen dataset union wikidata (with metadata)',
        'publicationDate': '2023-01-06', 'license': 'CC-BY-4.0',
        'files': {'230106_frozen.csv.gz': ('md5', '4862ab16a7fe916f8ee6930f9bb95f15', 15206738)},
        'url': 'https://zenodo.org/records/7534071/files/{name}?download=1',
    },
    # Checksums copied from the figshare API record 24660351, version 1 (2026-12-28).
    'duke-ethnobotany-2016': {
        'source': 'duke', 'version': '2016',
        'record': 'https://agdatacommons.nal.usda.gov/articles/dataset/'
                  'Dr_Duke_s_Phytochemical_and_Ethnobotanical_Databases/24660351',
        'doi': '10.15482/USDA.ADC/1239279',
        'title': "Dr. Duke's Phytochemical and Ethnobotanical Databases",
        'publicationDate': '2016-03-02', 'license': 'CC0-1.0',
        'files': {
            'Duke-Source-CSV.zip': ('md5', '45ae44a0544586b8ac22a232beaac344', 6033990),
            'DrDukesDatabaseDataDictionary-prelim.csv':
                ('md5', 'ee486f85c5aecd88c1c27d08c47b88be', 20719),
        },
        'url': {
            'Duke-Source-CSV.zip': 'https://ndownloader.figshare.com/files/43363335',
            'DrDukesDatabaseDataDictionary-prelim.csv':
                'https://ndownloader.figshare.com/files/43363338',
        },
    },
}


def _hashes(path):
    sha, md5, size = hashlib.sha256(), hashlib.md5(), 0
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(CHUNK), b''):
            sha.update(chunk)
            md5.update(chunk)
            size += len(chunk)
    return {'sha256': sha.hexdigest(), 'md5': md5.hexdigest(), 'bytes': size}


def verify(path, algorithm, expected, expected_size):
    """Return hashes if the file matches the publisher checksum, else raise."""
    if algorithm != 'md5':
        raise IntegrityError('Unsupported publisher checksum algorithm')
    got = _hashes(path)
    if got['md5'] != expected or got['bytes'] != expected_size:
        raise IntegrityError('Publisher checksum or size mismatch')
    return got


def _download(url, dest, opener):
    part = dest.with_name(dest.name + '.part')
    request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
    with opener(request, timeout=60) as response, open(part, 'wb') as out:
        for chunk in iter(lambda: response.read(CHUNK), b''):
            out.write(chunk)
    return part


def acquire(artifact_id, *, raw=RAW, manifests=MANIFESTS, opener=urllib.request.urlopen,
            now=lambda: datetime.now(timezone.utc)):
    spec = ARTIFACTS.get(artifact_id)
    if spec is None:
        raise IntegrityError('Unknown artifact; add it to ARTIFACTS with its checksum')
    target = Path(raw) / spec['source'] / spec['version']
    target.mkdir(parents=True, exist_ok=True)
    files = []
    for name, (algorithm, expected, size) in spec['files'].items():
        dest = target / name
        url = spec['url'][name] if isinstance(spec['url'], dict) else spec['url'].format(name=name)
        if dest.exists():
            got = verify(dest, algorithm, expected, size)  # never overwrite silently
            retrieved = None
        else:
            part = _download(url, dest, opener)
            try:
                got = verify(part, algorithm, expected, size)
            except IntegrityError:
                part.unlink()
                raise
            os.replace(part, dest)
            retrieved = now().isoformat()
        files.append({'name': name, 'url': url,
                      'rawPath': f"data/raw/{spec['source']}/{spec['version']}/{name}",
                      'publisherChecksum': f'{algorithm}:{expected}', 'retrievedUtc': retrieved, **got})
    manifest = {k: spec[k] for k in ('source', 'version', 'record', 'doi', 'title',
                                     'publicationDate', 'license')}
    manifest.update({'artifact': artifact_id, 'files': files})
    out = Path(manifests) / f'{artifact_id}.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        previous = json.loads(out.read_text(encoding='utf-8'))
        old = {f['name']: f['sha256'] for f in previous.get('files', [])}
        if any(old.get(f['name'], f['sha256']) != f['sha256'] for f in files):
            raise IntegrityError('Existing manifest records different content')
        for f in files:  # keep the first retrieval time
            prior = next((p for p in previous['files'] if p['name'] == f['name']), None)
            if prior and prior.get('retrievedUtc'):
                f['retrievedUtc'] = prior['retrievedUtc']
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('artifact', choices=sorted(ARTIFACTS))
    args = parser.parse_args(argv)
    manifest = acquire(args.artifact)
    print(json.dumps({'artifact': manifest['artifact'],
                      'files': [{k: f[k] for k in ('name', 'bytes', 'sha256')} for f in manifest['files']]},
                     indent=2))


if __name__ == '__main__':
    main()
