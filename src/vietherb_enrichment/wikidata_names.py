"""Versioned Wikidata snapshot of Vietnamese names for LOTUS plant organisms.

fetch   : query WDQS in QID batches; raw responses go to data/raw/wikidata/<id>/
          (git-ignored), a committed manifest records the query template, QID-list
          hash, per-batch response SHA-256 and UTC time. A finished snapshot is
          immutable: fetching an existing id is refused.
analyze : read the snapshot only (no network) and write coverage / name-category /
          ambiguity statistics to data/profiles/<id>.json plus a table of the
          non-Latin-copy values in data/derived/<id>.tsv.

Only QIDs, the query text and a generic User-Agent are sent. Response headers
are not stored (they echo the client IP). Wikidata content is CC0.
"""
import argparse
import collections
import csv
import gzip
import hashlib
import http.client
import json
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from vietherb_ontology.pipeline import IntegrityError

from .acquire import USER_AGENT, _hashes
from .lotus_profile import FOCUS_FAMILY, blank

ROOT = Path(__file__).resolve().parents[2]
ENDPOINT = 'https://query.wikidata.org/sparql'
LICENSE = 'CC0-1.0'
PLANT_KINGDOM = 'Archaeplastida'
BATCH_SIZE = 200
PAUSE_SECONDS = 1.0
RETRY_STATUSES = (429, 500, 502, 503, 504)
MAX_ATTEMPTS = 4
TRANSIENT_ERRORS = (http.client.IncompleteRead, urllib.error.URLError, ConnectionError, TimeoutError)
QID_RE = re.compile(r'^Q[1-9][0-9]*$')
ENTITY_PREFIX = 'http://www.wikidata.org/entity/'
VI_KINDS = ('label@vi', 'altLabel@vi', 'P1843@vi', 'viwiki')
TOP_N = 40

QUERY_TEMPLATE = """PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX schema: <http://schema.org/>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT ?item ?kind ?value WHERE {
  VALUES ?item { __VALUES__ }
  { ?item wdt:P225 ?value . BIND("taxonName" AS ?kind) }
  UNION { ?item rdfs:label ?value . FILTER(LANG(?value) IN ("vi", "mul"))
          BIND(CONCAT("label@", LANG(?value)) AS ?kind) }
  UNION { ?item skos:altLabel ?value . FILTER(LANG(?value) = "vi") BIND("altLabel@vi" AS ?kind) }
  UNION { ?item wdt:P1843 ?value . FILTER(LANG(?value) = "vi") BIND("P1843@vi" AS ?kind) }
  UNION { ?article schema:about ?item ; schema:isPartOf <https://vi.wikipedia.org/> ;
          schema:name ?value . BIND("viwiki" AS ?kind) }
  UNION { ?item owl:sameAs ?value . BIND("redirect" AS ?kind) }
}
"""


def sha256_text(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def qid_from_uri(uri):
    qid = uri[len(ENTITY_PREFIX):] if uri.startswith(ENTITY_PREFIX) else uri
    if not QID_RE.match(qid):
        raise IntegrityError('Not a Wikidata item identifier')
    return qid


def build_query(qids):
    if not qids:
        raise IntegrityError('Empty QID batch')
    for q in qids:  # nothing but validated QIDs is interpolated into the query
        if not QID_RE.match(q):
            raise IntegrityError('Not a Wikidata item identifier')
    return QUERY_TEMPLATE.replace('__VALUES__', ' '.join(f'wd:{q}' for q in qids))


# ---------------------------------------------------------------- candidates

def plant_candidates(frozen_rows, metadata_rows, kingdom=PLANT_KINGDOM):
    """Organisms of the canonical frozen list whose metadata kingdom is `kingdom`.

    Counts per organism come from frozen triplets only; metadata supplies
    taxonomy (first non-blank value wins, deterministic in file order)."""
    refs = collections.defaultdict(set)
    structs = collections.defaultdict(set)
    names = {}
    for row in frozen_rows:
        qid = qid_from_uri(row['organism_wikidata'])
        refs[qid].add(row['reference_wikidata'])
        structs[qid].add(row['structure_inchikey'])
        names.setdefault(qid, row['organism_name'])
    taxonomy = {}
    fields = {'kingdom': 'organism_taxonomy_02kingdom', 'family': 'organism_taxonomy_06family',
              'genus': 'organism_taxonomy_08genus', 'species': 'organism_taxonomy_09species',
              'gbifid': 'organism_taxonomy_gbifid'}
    for row in metadata_rows:
        qid = qid_from_uri(row['organism_wikidata'])
        if qid not in names:
            continue
        t = taxonomy.setdefault(qid, {k: None for k in fields})
        for k, col in fields.items():
            if t[k] is None and not blank(row.get(col)):
                t[k] = row[col]
    candidates, excluded = {}, collections.Counter()
    for qid in names:
        t = taxonomy.get(qid)
        k = t['kingdom'] if t else None
        if k != kingdom:
            excluded[k or 'NO_METADATA_KINGDOM'] += 1
            continue
        candidates[qid] = {'organismName': names[qid], **{x: t[x] for x in fields if x != 'kingdom'},
                           'references': len(refs[qid]), 'structures': len(structs[qid])}
    return dict(sorted(candidates.items(), key=lambda kv: int(kv[0][1:]))), dict(excluded)


# ---------------------------------------------------------------- fetch

def _post(query, opener, sleep):
    body = urllib.parse.urlencode({'query': query}).encode('utf-8')
    request = urllib.request.Request(ENDPOINT, data=body, method='POST', headers={
        'User-Agent': USER_AGENT, 'Accept': 'application/sparql-results+json',
        'Content-Type': 'application/x-www-form-urlencoded'})
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            with opener(request, timeout=120) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            if exc.code not in RETRY_STATUSES or attempt == MAX_ATTEMPTS:
                raise
            retry_after = exc.headers.get('Retry-After') if exc.headers else None
            exc.close()
            delay = int(retry_after) if retry_after and retry_after.isdigit() else 5 * 2 ** attempt
            sleep(min(delay, 300))
        except TRANSIENT_ERRORS:  # truncated stream, reset, timeout: retry whole batch
            if attempt == MAX_ATTEMPTS:
                raise
            sleep(5 * 2 ** attempt)


def fetch(snapshot_id, qids, *, raw_root, manifest_dir, input_info, opener=urllib.request.urlopen,
          now=lambda: datetime.now(timezone.utc), sleep=time.sleep, batch_size=BATCH_SIZE,
          pause=PAUSE_SECONDS):
    manifest_path = Path(manifest_dir) / f'{snapshot_id}.json'
    if manifest_path.exists():
        raise IntegrityError('Snapshot already exists and is immutable; use a new id')
    raw = Path(raw_root) / snapshot_id
    raw.mkdir(parents=True, exist_ok=True)
    qid_text = '\n'.join(qids) + '\n'
    qid_file = raw / 'qids.txt'
    if qid_file.exists() and qid_file.read_text(encoding='utf-8') != qid_text:
        raise IntegrityError('Partial snapshot was started with a different QID list')
    qid_file.write_text(qid_text, encoding='utf-8', newline='\n')
    started = now().isoformat()
    batches = []
    for i in range(0, len(qids), batch_size):
        chunk = qids[i:i + batch_size]
        name = f'batch-{i // batch_size + 1:04d}.json'
        dest, meta = raw / name, raw / (name + '.meta')
        chunk_sha = sha256_text('\n'.join(chunk))
        if dest.exists() and meta.exists():  # resume an interrupted fetch
            info = json.loads(meta.read_text(encoding='utf-8'))
            if info['qidsSha256'] != chunk_sha or _hashes(dest)['sha256'] != info['sha256']:
                raise IntegrityError('Partial batch does not match its sidecar')
        else:
            payload = _post(build_query(chunk), opener, sleep)
            parse_bindings(json.loads(payload))  # refuse to keep a malformed response
            dest.write_bytes(payload)
            info = {'file': name, 'qids': len(chunk), 'qidsSha256': chunk_sha,
                    'retrievedUtc': now().isoformat(), **_hashes(dest)}
            meta.write_text(json.dumps(info, indent=2) + '\n', encoding='utf-8', newline='\n')
            sleep(pause)
        batches.append(info)
    manifest = {
        'snapshot': snapshot_id, 'source': 'wikidata', 'endpoint': ENDPOINT, 'license': LICENSE,
        'userAgent': USER_AGENT, 'method': 'POST application/sparql-results+json',
        'queryTemplate': QUERY_TEMPLATE, 'queryTemplateSha256': sha256_text(QUERY_TEMPLATE),
        'input': input_info, 'qidCount': len(qids), 'qidListSha256': sha256_text(qid_text),
        'batchSize': batch_size, 'startedUtc': started, 'finishedUtc': now().isoformat(),
        'rawDir': f'data/raw/wikidata/{snapshot_id}', 'batches': batches}
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n',
                             encoding='utf-8', newline='\n')
    return manifest


# ---------------------------------------------------------------- analyze

def parse_bindings(doc):
    try:
        bindings = doc['results']['bindings']
        return [(qid_from_uri(b['item']['value']), b['kind']['value'], b['value']['value'])
                for b in bindings]
    except (KeyError, TypeError) as exc:
        raise IntegrityError('Malformed SPARQL JSON response') from exc


RAW_ROOT = ROOT / 'data' / 'raw' / 'wikidata'


def load_snapshot(manifest, raw_root=RAW_ROOT):
    """Re-verify every batch against the manifest, then return its records."""
    records = []
    raw = Path(raw_root) / manifest['snapshot']
    for b in manifest['batches']:
        path = raw / b['file']
        if _hashes(path)['sha256'] != b['sha256']:
            raise IntegrityError('Snapshot batch does not match its manifest')
        records.extend(parse_bindings(json.loads(path.read_bytes())))
    return records


_PAREN = re.compile(r'\s*\([^)]*\)\s*$')
# Vietnamese rank words: a value like "chi sâm" names the genus, not the species.
_RANK_PREFIX = re.compile(r'^(phân )?(giới|ngành|lớp|bộ|họ|tông|chi|nhánh|loạt|đoạn) ')
CATEGORIES = ('latinCopy', 'rankPrefixed', 'asciiReview', 'vietnameseCandidate')


def norm(text):
    return ' '.join(unicodedata.normalize('NFC', text).split()).casefold()


def norm_title(text):
    """Comparison key; drops a trailing Wikipedia disambiguator like '(thực vật)'."""
    return norm(_PAREN.sub('', text))


def categorize(key, latin_keys):
    """Classify one normalized Vietnamese-tagged value. Heuristic, unreviewed."""
    if key in latin_keys:
        return 'latinCopy'
    if _RANK_PREFIX.match(key):
        return 'rankPrefixed'
    if key.isascii():  # Latin synonym/misspelling, English, or Vietnamese without diacritics
        return 'asciiReview'
    return 'vietnameseCandidate'


def ambiguity_type(cands):
    """rankCollision if one item's name is another item's genus or family, else distinctTaxa."""
    names = {c['organismName'].strip().lower() for c in cands}
    for c in cands:
        own = c['organismName'].strip().lower()
        parents = {(c.get('genus') or '').lower(), (c.get('family') or '').lower()} - {own, ''}
        if (names - {own}) & parents:
            return 'rankCollision'
    return 'distinctTaxa'


def analyze(candidates, records, vho_taxa=(), focus_family=FOCUS_FAMILY, top_n=TOP_N):
    by_item = collections.defaultdict(lambda: collections.defaultdict(list))
    for qid, kind, value in records:
        by_item[qid][kind].append(value)

    names_rows = []
    candidate_items = collections.defaultdict(set)  # norm vietnameseCandidate -> qids
    category_values = collections.Counter()
    distinct = collections.defaultdict(set)
    per_item = {}
    for qid, cand in candidates.items():
        kinds = by_item.get(qid, {})
        latin = {norm_title(v) for v in kinds.get('taxonName', [])} | {norm_title(cand['organismName'])}
        vi, cat, vn = {}, collections.defaultdict(set), {}
        for kind in VI_KINDS:
            for value in kinds.get(kind, []):
                key = norm_title(value)
                category = categorize(key, latin)
                names_rows.append({'qid': qid, 'kind': kind, 'value': value, 'category': category})
                category_values[category] += 1
                distinct[category].add(key)
                vi.setdefault(kind, set()).add(key)
                cat[category].add(key)
                if category == 'vietnameseCandidate':
                    vn.setdefault(kind, set()).add(key)
                    candidate_items[key].add(qid)
        per_item[qid] = {'vi': vi, 'cat': cat, 'vn': vn, 'kinds': kinds}

    def coverage(qids):
        qids = list(qids)
        c = collections.Counter()
        for q in qids:
            p = per_item[q]
            c['withTaxonName'] += bool(p['kinds'].get('taxonName'))
            c['redirected'] += bool(p['kinds'].get('redirect'))
            c['noRecords'] += not p['kinds']
            c['higherRankName'] += ' ' not in candidates[q]['organismName'].strip()
            c['anyVietnameseTagged'] += bool(p['vi'])
            c['onlyLatinCopies'] += bool(p['vi']) and set(p['cat']) == {'latinCopy'}
            for category in CATEGORIES:
                c[f'has:{category}'] += bool(p['cat'].get(category))
            for kind in VI_KINDS:
                c[f'anyTagged:{kind}'] += kind in p['vi']
                c[f'vietnameseCandidate:{kind}'] += kind in p['vn']
        return {'items': len(qids), **{k: c[k] for k in sorted(c)}}

    ambiguous = {k: v for k, v in candidate_items.items() if len(v) > 1}
    ambiguous_items = set().union(*ambiguous.values()) if ambiguous else set()
    ambiguity_types = {k: ambiguity_type([candidates[q] for q in v]) for k, v in ambiguous.items()}

    def names(q, category):
        return sorted(per_item[q]['cat'].get(category, ()))

    def listing(qids):
        rows = sorted(qids, key=lambda q: (-candidates[q]['references'],
                                           -candidates[q]['structures'], int(q[1:])))
        return [{'qid': q, 'organismName': candidates[q]['organismName'],
                 'family': candidates[q]['family'], 'genus': candidates[q]['genus'],
                 'references': candidates[q]['references'],
                 'structures': candidates[q]['structures'],
                 'vietnameseCandidate': names(q, 'vietnameseCandidate'),
                 'asciiReview': names(q, 'asciiReview'),
                 'rankPrefixed': names(q, 'rankPrefixed'),
                 'ambiguousNames': [n for n in names(q, 'vietnameseCandidate') if n in ambiguous]}
                for q in rows[:top_n]]

    focus = [q for q, c in candidates.items() if c['family'] == focus_family]
    others = [q for q, c in candidates.items() if c['family'] != focus_family]
    vho_family = {t['matchName'] for t in vho_taxa if t['rankHeuristic'] == 'family'}
    vho_genus = {t['matchName'] for t in vho_taxa if t['rankHeuristic'] == 'genus'}
    in_vho_family = [q for q, c in candidates.items()
                     if c['family'] and c['family'].lower() in vho_family]
    in_vho_genus = [q for q, c in candidates.items()
                    if c['genus'] and c['genus'].lower() in vho_genus]
    has_vn = lambda qs: [q for q in qs if per_item[q]['vn']]  # noqa: E731
    focus_without = [q for q in focus if not per_item[q]['vn']]

    profile = {
        'definitions': {
            'vietnameseTaggedKinds': list(VI_KINDS),
            'normalization': 'NFC, whitespace collapsed, casefold, trailing parenthetical removed',
            'latinCopy': 'equals a P225 taxon name or the LOTUS organism name',
            'rankPrefixed': 'starts with a Vietnamese rank word (chi, họ, tông, ...): names a '
                            'higher taxon, not the item itself when the item is a species',
            'asciiReview': 'ASCII-only: Latin synonym/misspelling, English name, or Vietnamese '
                           'without diacritics; needs review',
            'vietnameseCandidate': 'remaining values; heuristic, NOT reviewed',
            'ambiguousName': 'vietnameseCandidate value attached to more than one candidate QID',
            'ambiguityType': 'rankCollision: one item is the genus or family of another; '
                             'distinctTaxa: otherwise (true homonyms or synonyms; needs review)',
            'higherRankName': 'LOTUS organism name has no space (genus/family-level organism)',
        },
        'candidates': coverage(candidates),
        'focusFamily': {'name': focus_family, **coverage(focus)},
        'otherFamilies': coverage(others),
        'vhoMatchedFamilies': coverage(in_vho_family),
        'vhoMatchedGenera': coverage(in_vho_genus),
        'nameValues': {'total': len(names_rows),
                       'byCategory': {k: category_values[k] for k in CATEGORIES},
                       'distinctByCategory': {k: len(distinct[k]) for k in CATEGORIES},
                       'asciiReviewSample': sorted(distinct['asciiReview'])[:30],
                       'rankPrefixedSample': sorted(distinct['rankPrefixed'])[:30]},
        'ambiguity': {'namesOnMultipleItems': len(ambiguous),
                      'itemsSharingAName': len(ambiguous_items),
                      'byType': dict(sorted(collections.Counter(ambiguity_types.values()).items())),
                      'top': [{'name': k, 'type': ambiguity_types[k],
                               'items': sorted(v, key=lambda q: int(q[1:])),
                               'organismNames': [candidates[q]['organismName']
                                                 for q in sorted(v, key=lambda q: int(q[1:]))]}
                              for k, v in sorted(ambiguous.items(),
                                                 key=lambda kv: (-len(kv[1]), kv[0]))[:top_n]]},
        'focusTopWithVietnameseCandidate': listing(has_vn(focus)),
        'focusTopWithoutVietnameseCandidate': listing(focus_without),
        'otherTopWithVietnameseCandidate': listing(has_vn(others)),
    }
    return profile, names_rows


# ---------------------------------------------------------------- CLI

def _lotus_inputs(manifest_path):
    manifest = json.loads(Path(manifest_path).read_text(encoding='utf-8'))
    paths, info = {}, {'artifact': manifest['artifact'], 'doi': manifest['doi'],
                       'license': manifest['license'], 'files': {}}
    for entry in manifest['files']:
        if entry['name'].endswith(('_frozen.csv.gz', '_frozen_metadata.csv.gz')):
            path = ROOT / entry['rawPath']
            if _hashes(path)['sha256'] != entry['sha256']:
                raise IntegrityError('Local LOTUS file does not match its manifest')
            key = 'metadata' if 'metadata' in entry['name'] else 'frozen'
            paths[key] = path
            info['files'][entry['name']] = entry['sha256']
    return paths, info


def _csv(path):
    with gzip.open(path, 'rt', encoding='utf-8', newline='') as fh:
        yield from csv.DictReader(fh)


def main(argv=None):
    csv.field_size_limit(1 << 30)
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('fetch', 'analyze'))
    parser.add_argument('--snapshot', required=True, help='e.g. wikidata-vi-names-20261214')
    parser.add_argument('--lotus-manifest', type=Path,
                        default=ROOT / 'data/manifests/lotus-frozen-260413.json')
    args = parser.parse_args(argv)
    if not re.fullmatch(r'[a-z0-9-]+', args.snapshot):
        raise IntegrityError('Snapshot id must be lowercase letters, digits and dashes')
    paths, info = _lotus_inputs(args.lotus_manifest)
    candidates, excluded = plant_candidates(_csv(paths['frozen']), _csv(paths['metadata']))
    manifest_path = ROOT / 'data/manifests' / f'{args.snapshot}.json'
    if args.command == 'fetch':
        info['candidateFilter'] = f'frozen organisms with metadata kingdom == {PLANT_KINGDOM}'
        info['excludedOrganismsByKingdom'] = excluded
        m = fetch(args.snapshot, list(candidates), raw_root=RAW_ROOT,
                  manifest_dir=ROOT / 'data/manifests', input_info=info)
        print(json.dumps({'snapshot': m['snapshot'], 'qids': m['qidCount'],
                          'batches': len(m['batches'])}))
        return
    from .vho_taxa import load_plant_taxa
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if manifest['input']['files'] != info['files'] or \
            manifest['qidListSha256'] != sha256_text('\n'.join(candidates) + '\n'):
        raise IntegrityError('Candidates differ from those the snapshot was fetched for')
    profile, names_rows = analyze(candidates, load_snapshot(manifest), load_plant_taxa())
    result = {'snapshot': args.snapshot, 'snapshotManifestSha256': _hashes(manifest_path)['sha256'],
              'license': LICENSE, 'lotusInput': info, 'excludedOrganismsByKingdom': excluded,
              **profile}
    out = ROOT / 'data/profiles' / f'{args.snapshot}.json'
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    table = ROOT / 'data/derived' / f'{args.snapshot}.tsv'
    table.parent.mkdir(parents=True, exist_ok=True)
    with open(table, 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh, delimiter='\t', lineterminator='\n')
        w.writerow(('qid', 'organism_name', 'family', 'kind', 'value', 'category'))
        for r in names_rows:  # Latin copies are only counted (profile), not listed
            if r['category'] == 'latinCopy':
                continue
            c = candidates[r['qid']]
            w.writerow((r['qid'], c['organismName'], c['family'] or '', r['kind'], r['value'],
                        r['category']))
    print(json.dumps({k: result[k] for k in ('candidates', 'focusFamily', 'nameValues',
                                              'vhoMatchedGenera')},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
