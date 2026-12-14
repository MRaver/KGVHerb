"""Versioned GBIF backbone snapshot for pilot taxa, and VHO genus/family mapping.

fetch   : for every sheet taxon, GET /v1/species/{LOTUS gbifid} and
          /v1/species/match (name, kingdom Plantae, strict); also match the VHO
          species names. Raw JSON responses go to data/raw/gbif/<id>/
          (git-ignored); the committed manifest records each request path,
          response SHA-256 and UTC time, plus the backbone dataset record.
          Finished snapshots are immutable; interrupted fetches resume.
analyze : offline. Resolve synonyms to accepted keys, compare the LOTUS key
          with the name match, group taxa sharing an accepted key, and propose
          VHO genus/family mappings by exact lower-case name. Proposals are
          candidates with a stated method, not reviewed facts.

Only scientific names, GBIF keys and a generic User-Agent are sent.
"""
import argparse
import collections
import csv
import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from vietherb_ontology.pipeline import IntegrityError

from .acquire import USER_AGENT, _hashes
from .vho_taxa import VHO_NS

ROOT = Path(__file__).resolve().parents[2]
API = 'https://api.gbif.org/v1'
BACKBONE = 'd7dddbf4-2cf0-4f39-9b2a-bb099caae36c'
RAW_ROOT = ROOT / 'data' / 'raw' / 'gbif'
PAUSE_SECONDS = 0.2
MAX_ATTEMPTS = 4
RETRY_STATUSES = (429, 500, 502, 503, 504)


def request_plan(sheet_rows, vho_species):
    """Deterministic list of (file name, API path) pairs."""
    reqs = [('backbone-dataset.json', f'/dataset/{BACKBONE}')]
    seen = set()
    for row in sheet_rows:
        qid, gbif, name = row['qid'], row['gbif_id'], row['organism_name']
        if gbif and gbif not in seen and re.fullmatch(r'[1-9][0-9]*', gbif):
            seen.add(gbif)
            reqs.append((f'species-{gbif}.json', f'/species/{gbif}'))
        reqs.append((f'match-{qid}.json', '/species/match?' + urllib.parse.urlencode(
            {'name': name, 'kingdom': 'Plantae', 'strict': 'true'})))
    for t in vho_species:
        reqs.append((f"match-vho-{t['local']}.json", '/species/match?' + urllib.parse.urlencode(
            {'name': t['matchName'].capitalize(), 'kingdom': 'Plantae', 'strict': 'false',
             'verbose': 'true'})))
    return reqs


def _get(path, opener, sleep):
    req = urllib.request.Request(API + path, headers={'User-Agent': USER_AGENT,
                                                       'Accept': 'application/json'})
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            with opener(req, timeout=60) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            if exc.code not in RETRY_STATUSES or attempt == MAX_ATTEMPTS:
                raise
            exc.close()
            sleep(5 * 2 ** attempt)
        except (ConnectionError, TimeoutError):
            if attempt == MAX_ATTEMPTS:
                raise
            sleep(5 * 2 ** attempt)


def fetch(snapshot_id, reqs, *, raw_root=RAW_ROOT, manifest_dir=ROOT / 'data/manifests',
          input_info=None, opener=urllib.request.urlopen,
          now=lambda: datetime.now(timezone.utc), sleep=time.sleep, pause=PAUSE_SECONDS):
    manifest_path = Path(manifest_dir) / f'{snapshot_id}.json'
    if manifest_path.exists():
        raise IntegrityError('Snapshot already exists and is immutable; use a new id')
    raw = Path(raw_root) / snapshot_id
    raw.mkdir(parents=True, exist_ok=True)
    plan_text = json.dumps(reqs, ensure_ascii=False)
    plan_file = raw / 'requests.json'
    if plan_file.exists() and plan_file.read_text(encoding='utf-8') != plan_text:
        raise IntegrityError('Partial snapshot was started with a different request list')
    plan_file.write_text(plan_text, encoding='utf-8')
    entries = []
    for name, path in reqs:
        dest, meta = raw / name, raw / (name + '.meta')
        if dest.exists() and meta.exists():
            info = json.loads(meta.read_text(encoding='utf-8'))
            if info['path'] != path or _hashes(dest)['sha256'] != info['sha256']:
                raise IntegrityError('Partial response does not match its sidecar')
        else:
            payload = _get(path, opener, sleep)
            json.loads(payload)  # refuse to keep a non-JSON response
            dest.write_bytes(payload)
            info = {'file': name, 'path': path, 'retrievedUtc': now().isoformat(),
                    **_hashes(dest)}
            meta.write_text(json.dumps(info, ensure_ascii=False, indent=2) + '\n',
                            encoding='utf-8')
            sleep(pause)
        entries.append(info)
    backbone = json.loads((raw / 'backbone-dataset.json').read_bytes())
    manifest = {'snapshot': snapshot_id, 'source': 'gbif', 'api': API, 'userAgent': USER_AGENT,
                'backbone': {'datasetKey': BACKBONE, 'title': backbone.get('title'),
                             'doi': backbone.get('doi'), 'pubDate': backbone.get('pubDate'),
                             'modified': backbone.get('modified')},
                'license': backbone.get('license'), 'input': input_info or {},
                'requestListSha256': hashlib.sha256(plan_text.encode('utf-8')).hexdigest(),
                'rawDir': f'data/raw/gbif/{snapshot_id}', 'responses': entries}
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n',
                             encoding='utf-8')
    return manifest


def load_responses(manifest, raw_root=RAW_ROOT):
    raw = Path(raw_root) / manifest['snapshot']
    out = {}
    for e in manifest['responses']:
        path = raw / e['file']
        if _hashes(path)['sha256'] != e['sha256']:
            raise IntegrityError('Snapshot response does not match its manifest')
        out[e['file']] = json.loads(path.read_bytes())
    return out


ACCEPTED_RESOLUTIONS = ('agree', 'matchOnly')


def _accepted(rec):
    """(accepted key, accepted name) for a /species/{key} record; None if not resolvable.

    DOUBTFUL usages have no accepted usage; PROPARTE synonyms point to one of
    several accepted taxa, so their acceptedKey is reported but never trusted
    alone (see resolve)."""
    if rec.get('taxonomicStatus') == 'ACCEPTED':
        return rec.get('key'), rec.get('canonicalName')
    return rec.get('acceptedKey'), rec.get('accepted')


def resolve(rec, match):
    """Conservative resolution of one LOTUS organism to a backbone accepted usage.

    agree     : LOTUS key's accepted usage == strict EXACT name match's accepted usage
    matchOnly : LOTUS key missing or DOUBTFUL, and the strict name match is EXACT/ACCEPTED
    lotusOnly : LOTUS key resolves but the name does not match exactly (homonyms,
                higher-rank match) -> review
    conflict  : both resolve, to different usages -> review
    unresolved: neither resolves -> review
    Returns (resolution, accepted key or None, genus, family)."""
    lotus_acc = _accepted(rec)[0] if rec else None
    exact = match.get('matchType') == 'EXACT'
    m_acc = (match.get('acceptedUsageKey') or match.get('usageKey')) if exact else None
    lotus_status = rec.get('taxonomicStatus') if rec else None
    if lotus_acc and m_acc:
        if lotus_acc == m_acc:
            return 'agree', lotus_acc, rec.get('genus'), rec.get('family')
        return 'conflict', None, None, None
    if m_acc and lotus_status in (None, 'DOUBTFUL') and match.get('status') == 'ACCEPTED':
        return 'matchOnly', m_acc, match.get('genus'), match.get('family')
    if lotus_acc:
        return 'lotusOnly', None, None, None
    return 'unresolved', None, None, None


def analyze(sheet_rows, responses, vho_taxa):
    vho = {t['matchName']: t for t in vho_taxa}
    rows, groups = [], collections.defaultdict(list)
    tally = collections.Counter()
    for row in sheet_rows:
        qid, gbif = row['qid'], row['gbif_id']
        rec = responses.get(f'species-{gbif}.json') if gbif else None
        match = responses[f'match-{qid}.json']
        status = rec.get('taxonomicStatus') if rec else 'NO_LOTUS_GBIF_ID'
        lotus_acc, lotus_acc_name = _accepted(rec) if rec else (None, None)
        resolution, key, genus, family = resolve(rec, match)
        tally[f'lotusKeyStatus:{status}'] += 1
        tally[f'matchType:{match.get("matchType")}'] += 1
        tally[f'resolution:{resolution}'] += 1
        mapping = {'vhoIri': '', 'matchRank': '', 'method': ''}
        for rank, value in (('genus', genus), ('family', family)):
            t = vho.get((value or '').lower())
            if t and t['rankHeuristic'] == rank:
                mapping = {'vhoIri': t['iri'], 'matchRank': rank,
                           'method': f'resolution={resolution}; backbone accepted {rank} name '
                                     '== VHO local name (lower-case, exact)'}
                break
        if resolution in ACCEPTED_RESOLUTIONS:
            tally[f'vhoMapping:{mapping["matchRank"] or "none"}'] += 1
            groups[key].append(qid)
        rows.append({'pool': row['pool'], 'rank': row['rank'], 'qid': qid,
                     'organism_name': row['organism_name'], 'lotus_gbif_id': gbif,
                     'lotus_key_status': status, 'lotus_accepted_key': lotus_acc or '',
                     'lotus_accepted_name': lotus_acc_name or '',
                     'match_type': match.get('matchType', ''),
                     'match_status': match.get('status', ''),
                     'match_usage_key': match.get('usageKey', ''),
                     'match_accepted_key': match.get('acceptedUsageKey', ''),
                     'resolution': resolution, 'resolved_key': key or '',
                     'gbif_genus': genus or '', 'gbif_family': family or '',
                     'vho_iri': mapping['vhoIri'], 'vho_match_rank': mapping['matchRank'],
                     'vho_method': mapping['method']})
    shared = {k: v for k, v in groups.items() if len(v) > 1}
    vho_species = []
    for name, t in sorted(vho.items()):
        if t['rankHeuristic'] != 'species':
            continue
        m = responses.get(f"match-vho-{t['local']}.json", {})
        vho_species.append({'vhoIri': t['iri'], 'vhoLocal': t['local'],
                            'matchType': m.get('matchType'), 'confidence': m.get('confidence'),
                            'usageKey': m.get('usageKey'), 'scientificName': m.get('scientificName'),
                            'status': m.get('status'),
                            'alternatives': [{'usageKey': a.get('usageKey'),
                                              'scientificName': a.get('scientificName'),
                                              'matchType': a.get('matchType'),
                                              'confidence': a.get('confidence')}
                                             for a in m.get('alternatives', [])[:5]],
                            'note': 'candidate only; never rewrite the VHO IRI'})
    review = [{k: r[k] for k in ('pool', 'rank', 'qid', 'organism_name', 'lotus_gbif_id',
                                 'lotus_key_status', 'lotus_accepted_name', 'match_type',
                                 'match_status', 'resolution')}
              for r in rows if r['resolution'] not in ACCEPTED_RESOLUTIONS]
    profile = {'taxa': len(rows), 'tally': dict(sorted(tally.items())),
               'resolutionPolicy': ' '.join(resolve.__doc__.split()),
               'needsReview': review,
               'acceptedKeysSharedByMultipleTaxa': {str(k): v for k, v in sorted(shared.items())},
               'vhoSpecies': vho_species}
    return profile, rows


def main(argv=None):
    from .vho_taxa import load_plant_taxa
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('fetch', 'analyze'))
    parser.add_argument('--snapshot', required=True, help='e.g. gbif-pilot-20261214')
    parser.add_argument('--sheet', type=Path, default=ROOT / 'data/annotation/book-names-sheet-v1.csv')
    args = parser.parse_args(argv)
    if not re.fullmatch(r'[a-z0-9-]+', args.snapshot):
        raise IntegrityError('Snapshot id must be lowercase letters, digits and dashes')
    with open(args.sheet, encoding='utf-8-sig', newline='') as fh:
        sheet = list(csv.DictReader(fh))
    taxa = load_plant_taxa()
    vho_species = [t for t in taxa if t['rankHeuristic'] == 'species']
    if args.command == 'fetch':
        m = fetch(args.snapshot, request_plan(sheet, vho_species),
                  input_info={'sheet': args.sheet.name, 'sheetSha256': _hashes(args.sheet)['sha256']})
        print(json.dumps({'snapshot': m['snapshot'], 'responses': len(m['responses']),
                          'backbone': m['backbone']}, ensure_ascii=False))
        return
    manifest_path = ROOT / 'data/manifests' / f'{args.snapshot}.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if manifest['input'].get('sheetSha256') != _hashes(args.sheet)['sha256']:
        # annotation edits change the sheet bytes; the taxon columns must still match
        print('note: sheet bytes changed since fetch (annotations?); taxa are re-checked')
    expected = {f'match-{r["qid"]}.json' for r in sheet}
    if not expected <= {e['file'] for e in manifest['responses']}:
        raise IntegrityError('Sheet has taxa that the snapshot did not query')
    profile, rows = analyze(sheet, load_responses(manifest), taxa)
    out = ROOT / 'data/profiles' / f'{args.snapshot}.json'
    out.write_text(json.dumps({'snapshot': args.snapshot,
                               'snapshotManifestSha256': _hashes(manifest_path)['sha256'],
                               'backbone': manifest['backbone'], 'license': manifest['license'],
                               **profile}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    table = ROOT / 'data/derived' / f'{args.snapshot}.tsv'
    with open(table, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print(json.dumps({k: profile[k] for k in ('taxa', 'tally')}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
