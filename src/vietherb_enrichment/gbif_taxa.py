"""Versioned GBIF backbone snapshot for pilot taxa, and VHO species/genus/family mapping.

fetch   : for every sheet taxon, GET /v1/species/{LOTUS gbifid} and
          /v1/species/match (name, kingdom Plantae, strict); also match the VHO
          species names. Raw JSON responses go to data/raw/gbif/<id>/
          (git-ignored); the committed manifest records each request path,
          response SHA-256 and UTC time, plus the backbone dataset record.
          Finished snapshots are immutable; interrupted fetches resume.
          --reuse-from copies identical requests' responses from an earlier
          finished snapshot instead of asking the API again (see fetch).
analyze : offline. Resolve synonyms to accepted keys, compare the LOTUS key
          with the name match, group taxa sharing an accepted key, and propose
          VHO species/genus/family mappings by exact lower-case name (see
          map_to_vho). Proposals are candidates with a stated method, not
          reviewed facts; VHO IRIs are never rewritten.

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
from .vho_taxa import family_key, label_key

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
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            if attempt == MAX_ATTEMPTS:
                raise
            sleep(5 * 2 ** attempt)


def fetch(snapshot_id, reqs, *, raw_root=RAW_ROOT, manifest_dir=ROOT / 'data/manifests',
          input_info=None, opener=urllib.request.urlopen,
          now=lambda: datetime.now(timezone.utc), sleep=time.sleep, pause=PAUSE_SECONDS,
          reuse_from=None):
    """Fetch every request into a new immutable snapshot and write its manifest.

    reuse_from: id of a finished snapshot. A request with the same file name and
    API path is copied from it (bytes checked against its manifest) instead of
    being sent again; its entry keeps the original retrievedUtc and gains
    reusedFrom. The backbone dataset record is always requested afresh, and
    reuse is refused if it differs (doi, pubDate, modified) from the one in the
    earlier manifest, so all responses come from one backbone version."""
    manifest_path = Path(manifest_dir) / f'{snapshot_id}.json'
    if manifest_path.exists():
        raise IntegrityError('Snapshot already exists and is immutable; use a new id')
    old, old_backbone = {}, None
    if reuse_from:
        old_manifest = json.loads((Path(manifest_dir) / f'{reuse_from}.json')
                                  .read_text(encoding='utf-8'))
        old_backbone = old_manifest['backbone']
        old = {e['file']: e for e in old_manifest['responses']
               if e['file'] != 'backbone-dataset.json'}
        if not reqs or reqs[0][0] != 'backbone-dataset.json':
            raise IntegrityError('Reuse needs the backbone dataset record as the first request')
    raw = Path(raw_root) / snapshot_id
    raw.mkdir(parents=True, exist_ok=True)
    plan_text = json.dumps(reqs, ensure_ascii=False)
    plan_file = raw / 'requests.json'
    if plan_file.exists() and plan_file.read_text(encoding='utf-8') != plan_text:
        raise IntegrityError('Partial snapshot was started with a different request list')
    plan_file.write_text(plan_text, encoding='utf-8', newline='\n')
    entries = []
    for name, path in reqs:
        dest, meta = raw / name, raw / (name + '.meta')
        if dest.exists() and meta.exists():
            info = json.loads(meta.read_text(encoding='utf-8'))
            if info['path'] != path or _hashes(dest)['sha256'] != info['sha256']:
                raise IntegrityError('Partial response does not match its sidecar')
        elif name in old and old[name]['path'] == path:
            src = Path(raw_root) / reuse_from / name
            if _hashes(src)['sha256'] != old[name]['sha256']:
                raise IntegrityError('Reused response does not match its manifest')
            dest.write_bytes(src.read_bytes())
            info = {**old[name], 'reusedFrom': reuse_from}
            meta.write_text(json.dumps(info, ensure_ascii=False, indent=2) + '\n',
                            encoding='utf-8', newline='\n')
        else:
            payload = _get(path, opener, sleep)
            json.loads(payload)  # refuse to keep a non-JSON response
            dest.write_bytes(payload)
            info = {'file': name, 'path': path, 'retrievedUtc': now().isoformat(),
                    **_hashes(dest)}
            meta.write_text(json.dumps(info, ensure_ascii=False, indent=2) + '\n',
                            encoding='utf-8', newline='\n')
            sleep(pause)
        if old_backbone is not None and name == 'backbone-dataset.json':
            fresh = json.loads(dest.read_bytes())
            if any(fresh.get(k) != old_backbone.get(k) for k in ('doi', 'pubDate', 'modified')):
                raise IntegrityError('Backbone dataset changed since the reused snapshot; '
                                     'fetch without reuse')
        entries.append(info)
    backbone = json.loads((raw / 'backbone-dataset.json').read_bytes())
    manifest = {'snapshot': snapshot_id, 'source': 'gbif', 'api': API, 'userAgent': USER_AGENT,
                'backbone': {'datasetKey': BACKBONE, 'title': backbone.get('title'),
                             'doi': backbone.get('doi'), 'pubDate': backbone.get('pubDate'),
                             'modified': backbone.get('modified')},
                'license': backbone.get('license'), 'input': input_info or {},
                'requestListSha256': hashlib.sha256(plan_text.encode('utf-8')).hexdigest(),
                'rawDir': f'data/raw/gbif/{snapshot_id}', 'responses': entries}
    if reuse_from:
        manifest['reusedFrom'] = reuse_from
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n',
                             encoding='utf-8', newline='\n')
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


MAPPING_RANKS = ('species', 'genus', 'family')


def vho_index(vho_taxa):
    """rank -> lookup key -> {VHO IRI: (taxon, rule)}, for exact lower-case lookup.

    species: the VHO local name, then each rdfs:label (euphorbia_hira is found
    through its label "euphorbia hirta"@en; its IRI stays as it is).
    genus  : the VHO local name.
    family : the VHO local name folded by family_key (compositae is found as
             asteraceae, its ICN Art. 18.5 nom. alt., the form GBIF uses)."""
    index = {rank: collections.defaultdict(dict) for rank in MAPPING_RANKS}
    for t in vho_taxa:
        rank = t['rankHeuristic']
        if rank == 'family':
            key = family_key(t['matchName'])
            keys = [(key, 'VHO local name' if key == t['matchName'] else
                     f'VHO local name {t["matchName"]} (ICN Art. 18.5 family name; '
                     f'nom. alt. {key})')]
        elif rank in ('species', 'genus'):
            keys = [(t['matchName'], 'VHO local name')]
            if rank == 'species':
                keys += [(label_key(v), f'VHO rdfs:label "{v}"' + (f'@{lang}' if lang else ''))
                         for v, lang in t.get('labels', ())]
        else:
            continue
        for key, rule in keys:
            index[rank][key].setdefault(t['iri'], (t, rule))
    return index


def map_to_vho(index, resolution, names):
    """First VHO class whose name equals the backbone accepted species, genus or
    family name (names: rank -> name), tried in that order.

    A species or genus hit is refused unless the VHO class lies under the same
    family as the backbone record (compared with family_key): one spelling can
    name unrelated taxa, e.g. VHO's plant genus anabaena (Anabaena A.Juss.,
    Euphorbiaceae; GBIF: synonym of Romanoa Trevis.) and the cyanobacterium
    Anabaena (Nostocaceae). A key shared by several VHO classes is refused as
    ambiguous. Returns (mapping, refusal notes); refusals are for review."""
    refused = []
    for rank in MAPPING_RANKS:
        name = names.get(rank)
        if not name:
            continue
        lookup = family_key(name) if rank == 'family' else label_key(name)
        hits = index[rank].get(lookup)
        if not hits:
            continue
        if len(hits) > 1:
            refused.append(f'{rank} {name}: matches {len(hits)} VHO classes')
            continue
        (t, rule), = hits.values()
        method = f'resolution={resolution}; backbone accepted {rank} name == {rule} (lower-case, exact)'
        if rank != 'family':
            vho_family, backbone_family = t.get('family', ''), names.get('family') or ''
            if not vho_family or family_key(vho_family) != family_key(backbone_family):
                refused.append(f'{rank} {t["local"]}: VHO family {vho_family or "unknown"} '
                               f'!= backbone family {backbone_family or "unknown"}')
                continue
            method += f'; VHO family {vho_family} == backbone family'
        return {'vhoIri': t['iri'], 'matchRank': rank, 'method': method}, refused
    return {'vhoIri': '', 'matchRank': '', 'method': ''}, refused


def analyze(sheet_rows, responses, vho_taxa):
    index = vho_index(vho_taxa)
    rows, groups = [], collections.defaultdict(list)
    tally = collections.Counter()
    refusals = []
    for row in sheet_rows:
        qid, gbif = row['qid'], row['gbif_id']
        rec = responses.get(f'species-{gbif}.json') if gbif else None
        match = responses[f'match-{qid}.json']
        status = rec.get('taxonomicStatus') if rec else 'NO_LOTUS_GBIF_ID'
        lotus_acc, lotus_acc_name = _accepted(rec) if rec else (None, None)
        resolution, key, genus, family = resolve(rec, match)
        # the record resolve() took genus/family from; for a synonym its 'species'
        # is the accepted species (GBIF classification fields follow the accepted usage)
        species = ({'agree': rec, 'matchOnly': match}.get(resolution) or {}).get('species')
        tally[f'lotusKeyStatus:{status}'] += 1
        tally[f'matchType:{match.get("matchType")}'] += 1
        tally[f'resolution:{resolution}'] += 1
        mapping, refused = map_to_vho(index, resolution,
                                      {'species': species, 'genus': genus, 'family': family})
        for note in refused:
            tally[f'vhoRefused:{note.split(" ", 1)[0]}'] += 1
        if refused:
            refusals.append({'qid': qid, 'organism_name': row['organism_name'],
                             'refused': refused, 'mappedRank': mapping['matchRank']})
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
                     'gbif_species': species or '',
                     'gbif_genus': genus or '', 'gbif_family': family or '',
                     'vho_iri': mapping['vhoIri'], 'vho_match_rank': mapping['matchRank'],
                     'vho_method': mapping['method'], 'vho_refused': ' | '.join(refused)})
    shared = {k: v for k, v in groups.items() if len(v) > 1}
    vho_species = []
    for t in sorted((t for t in vho_taxa if t['rankHeuristic'] == 'species'),
                    key=lambda t: t['matchName']):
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
               'vhoMappingPolicy': ' '.join(map_to_vho.__doc__.split()),
               'needsReview': review,
               'vhoMappingRefusals': refusals,
               'acceptedKeysSharedByMultipleTaxa': {str(k): v for k, v in sorted(shared.items())},
               'vhoSpecies': vho_species}
    return profile, rows


def main(argv=None):
    from .vho_taxa import load_plant_taxa
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('fetch', 'analyze'))
    parser.add_argument('--snapshot', required=True, help='e.g. gbif-pilot-20261214')
    parser.add_argument('--sheet', type=Path, default=ROOT / 'data/annotation/book-names-sheet-v2.csv')
    parser.add_argument('--reuse-from', help='fetch only: earlier finished snapshot id to copy '
                                             'identical responses from')
    args = parser.parse_args(argv)
    if not re.fullmatch(r'[a-z0-9-]+', args.snapshot):
        raise IntegrityError('Snapshot id must be lowercase letters, digits and dashes')
    with open(args.sheet, encoding='utf-8-sig', newline='') as fh:
        sheet = list(csv.DictReader(fh))
    taxa = load_plant_taxa()
    vho_species = [t for t in taxa if t['rankHeuristic'] == 'species']
    if args.command == 'fetch':
        if args.reuse_from and not re.fullmatch(r'[a-z0-9-]+', args.reuse_from):
            raise IntegrityError('Snapshot id must be lowercase letters, digits and dashes')
        m = fetch(args.snapshot, request_plan(sheet, vho_species),
                  input_info={'sheet': args.sheet.name, 'sheetSha256': _hashes(args.sheet)['sha256']},
                  reuse_from=args.reuse_from)
        print(json.dumps({'snapshot': m['snapshot'], 'responses': len(m['responses']),
                          'reused': sum('reusedFrom' in e for e in m['responses']),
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
                               **profile}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    table = ROOT / 'data/derived' / f'{args.snapshot}.tsv'
    with open(table, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print(json.dumps({k: profile[k] for k in ('taxa', 'tally')}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
