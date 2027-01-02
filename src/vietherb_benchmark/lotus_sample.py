"""How common are citations of another species in the rest of LOTUS? A random sample.

paper_species.py measures the 300 species of the graph, which are among the best studied ones. This
module draws (plant, paper) pairs at random from all other plants of LOTUS and sorts them with the
same code, so that the two shares can be compared.

    draw      offline: --size pairs of the frame -> data/derived/<id>.tsv. The frame holds every pair
              whose organism is a plant by LOTUS, has a binomial as its name and is not in the graph
    fetch     synonyms from GBIF and NCBI, titles and abstracts from OpenAlex -> data/raw/lotus-sample/<id>/
              (git-ignored, abstracts are not redistributed) and data/manifests/<id>.json.
              Only scientific names, taxon numbers and DOIs are sent
    analyze   offline -> data/profiles/<id>.json, and the kind of every pair in data/derived/<id>-kinds.tsv

Unlike the 300 species, a name is resolved by the strict name match of GBIF alone, not also by the GBIF
number that LOTUS records.
"""
import argparse
import collections
import csv
import json
import math
import random
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from vietherb_enrichment.acquire import USER_AGENT, _hashes
from vietherb_enrichment.gbif_taxa import API
from vietherb_enrichment.pilot_synonyms import NCBI, PAGE, gbif_names, ncbi_names, parse_ncbi
from vietherb_ontology.pipeline import IntegrityError

from .feasibility import ROOT, _dump, abstracts, download, probe_requests, wilson
from .paper_species import KINDS, MIN_ABSTRACT, _own_names, _taxa, binomial, classify, known_epithets

RAW_ROOT = ROOT / 'data/raw/lotus-sample'
KINGDOM = 'Archaeplastida'
SEED, ROUNDS = 20270103, 2000
SHEET = 'qid', 'organism_name', 'ncbi_id', 'reference', 'doi', 'records', 'papers_of_species'
PAPERS = (1, 3, 10, None)           # bins: papers that LOTUS cites for the species


def frame(rows, plants, left_out):
    """{(QID, paper QID): {'name', 'doi', 'records'}}; rows: (compound, QID, name, paper QID, DOI)"""
    compounds, out = collections.defaultdict(set), {}
    for compound, qid, name, paper, doi in rows:
        if qid in plants and qid not in left_out and binomial(name):
            at = out.setdefault((qid, paper), {'name': name, 'doi': ''})
            compounds[qid, paper].add(compound)
            if doi:
                at['doi'] = min(filter(None, (at['doi'], doi)))
    return {k: {**v, 'records': len(compounds[k])} for k, v in out.items()}


def draw(pairs, size, seed=SEED):
    return random.Random(seed).sample(sorted(pairs), size)


def accepted_key(match):
    """The accepted GBIF usage of a strict name match, or None when the name is not matched exactly."""
    return (match.get('acceptedUsageKey') or match.get('usageKey')) if match.get('matchType') == 'EXACT' else None


def own_names(name, match, synonyms, taxon):
    """{(genus, epithet)}: the name in LOTUS, the accepted species and its synonyms"""
    names = {name}
    if accepted_key(match):
        names |= {match.get('species') or '', *gbif_names(synonyms.get('results', ()))}
    if taxon is not None:
        names |= ncbi_names(taxon).keys()
    return {b for b in map(binomial, names) if b}


def counts(rows):
    """Shares of the pairs with Wilson intervals, and of the records: ratio estimates, with intervals from
    a bootstrap of the pairs."""
    n, of = len(rows), collections.Counter(r['kind'] for r in rows)
    records = collections.Counter()
    for r in rows:
        records[r['kind']] += r['records']
    decided = of['own'] + of['other']
    sizes = [[r['records'] if r['kind'] in kinds else 0 for r in rows] for kinds in (('other',), ('own',), KINDS)]
    rng, drawn = random.Random(0), collections.defaultdict(list)
    for _ in range(ROUNDS):
        some = rng.choices(range(n), k=n)
        other, own, every = (sum(map(size.__getitem__, some)) for size in sizes)
        drawn['ofAll'].append(other / every)
        if other + own:
            drawn['ofDecided'].append(other / (other + own))

    def middle(values):
        values.sort()
        return [round(100 * values[i], 1) for i in (int(0.025 * len(values)), math.ceil(0.975 * len(values)) - 1)]
    every = sum(records.values())
    return {'pairs': n, **{k: of[k] for k in KINDS},
            'otherOfAll': {'percent': round(100 * of['other'] / n, 1), 'interval': wilson(of['other'], n)},
            'otherOfOwnAndOther': decided and {'percent': round(100 * of['other'] / decided, 1), 'interval': wilson(of['other'], decided)},
            'records': {**{k: records[k] for k in KINDS}, 'total': every,
                        'otherOfAll': {'percent': round(100 * records['other'] / every, 1), 'interval': middle(drawn['ofAll'])},
                        'otherOfOwnAndOther': decided and {
                            'percent': round(100 * records['other'] / (records['own'] + records['other']), 1),
                            'interval': middle(drawn['ofDecided'])}}}


def summarize(rows):
    low, bins = 1, []
    for high in PAPERS:
        part = [r for r in rows if r['papers_of_species'] >= low and (high is None or r['papers_of_species'] <= high)]
        if part:
            bins.append({'papersOfTheSpecies': [low, high], **counts(part)})
        low = (high or 0) + 1
    return {**counts(rows), 'withAbstract': sum(r['has_abstract'] for r in rows), 'species': len({r['qid'] for r in rows}),
            'papers': len({r['reference'] for r in rows}), 'byPapersOfTheSpecies': bins}


# --- command line ------------------------------------------------------------

def _lotus(metadata=True):
    """(rows as for frame(), {QID: (kingdom, NCBI id)}, SHA-256 of the file)"""
    from vietherb_enrichment.wikidata_names import _csv, _lotus_inputs

    from .feasibility import LOTUS_MANIFEST
    csv.field_size_limit(1 << 30)
    paths, _ = _lotus_inputs(LOTUS_MANIFEST)
    last = lambda iri: iri.rsplit('/', 1)[-1]           # noqa: E731
    taxa = {last(r['organism_wikidata']): (r['organism_taxonomy_02kingdom'], r['organism_taxonomy_ncbiid'])
            for r in _csv(paths['metadata'])} if metadata else {}
    rows = []
    for r in _csv(paths['frozen']):
        doi = (r['reference_doi'] or '').strip().lower()
        rows.append((r['structure_inchikey'], last(r['organism_wikidata']), r['organism_name'],
                     last(r['reference_wikidata']), '' if doi == 'na' else doi))
    return rows, taxa, _hashes(paths['frozen'])['sha256']


def _read(path):
    with open(path, encoding='utf-8', newline='') as fh:
        return [{**r, 'records': int(r['records']), 'papers_of_species': int(r['papers_of_species'])}
                for r in csv.DictReader(fh, delimiter='\t')]


def _write(path, rows, fields, mode='x'):
    with open(path, mode, encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=fields, delimiter='\t', lineterminator='\n', extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)


def fetch(rows, raw):
    """Every response is a line {"at", "retrievedUtc", "body"} of a file; what is there is not asked again."""
    def lines(name, requests, workers):
        path = raw / name
        with open(path, 'a+', encoding='utf-8', newline='\n') as fh:
            fh.seek(0)
            done = {json.loads(line)['at']: json.loads(line)['body'] for line in fh}

            def get(request):
                at, url = request
                body = json.loads(download(url))
                time.sleep(0.1)
                return at, body
            with ThreadPoolExecutor(workers) as pool:
                for at, body in pool.map(get, [r for r in requests if r[0] not in done]):
                    fh.write(json.dumps({'at': at, 'retrievedUtc': datetime.now(timezone.utc).isoformat(), 'body': body},
                                        ensure_ascii=False) + '\n')
                    done[at] = body
        return done
    names = {r['qid']: r['organism_name'] for r in rows}
    matches = lines('gbif-match.jsonl', [(q, f'{API}/species/match?' + urllib.parse.urlencode(
        {'name': n, 'kingdom': 'Plantae', 'strict': 'true'})) for q, n in sorted(names.items())], 4)
    keys = sorted({k for k in map(accepted_key, matches.values()) if k})
    lines('gbif-synonyms.jsonl', [(str(k), f'{API}/species/{k}/synonyms?limit={PAGE}') for k in keys], 4)
    lines('openalex.jsonl', [r for r in probe_requests({r['doi'] for r in rows}) if r[0].startswith('openalex')], 2)
    ids = sorted({r['ncbi_id'] for r in rows if r['ncbi_id'].isdigit()}, key=int)
    for i in range(0, len(ids), 300):
        path = raw / f'ncbi-{i // 300:02}.xml'
        if not path.exists():
            form = urllib.parse.urlencode({'db': 'taxonomy', 'retmode': 'xml', 'id': ','.join(ids[i:i + 300])}).encode('ascii')
            with urllib.request.urlopen(urllib.request.Request(NCBI, data=form, headers={'User-Agent': USER_AGENT}), timeout=120) as response:
                body = response.read()
            parse_ncbi(body)
            path.write_bytes(body)
            time.sleep(1)


def sort_pairs(rows, raw, organisms):
    """The rows with their kind, sorted by the code of paper_species.py"""
    def lines(name):
        with open(raw / name, encoding='utf-8') as fh:
            return {x['at']: x['body'] for x in map(json.loads, fh)}
    matches, synonyms, taxa = lines('gbif-match.jsonl'), lines('gbif-synonyms.jsonl'), {}
    for path in sorted(raw.glob('ncbi-*.xml')):
        taxa |= parse_ncbi(path.read_bytes())
    if not all(body['endOfRecords'] for body in synonyms.values()):
        raise IntegrityError('More synonyms than one page; raise PAGE')
    texts = abstracts(lines('openalex.jsonl'))
    own = {r['qid']: own_names(r['organism_name'], matches[r['qid']], synonyms.get(str(accepted_key(matches[r['qid']])), {}),
                               taxa.get(r['ncbi_id'])) for r in rows}
    pilot, _ = _own_names()
    known = known_epithets(organisms | {' '.join(b) for names in (*own.values(), *pilot.values()) for b in names})
    out = []
    for r in rows:
        title, abstract = texts.get(r['doi'], {}).get('openalex', ('', ''))
        kind, named = classify(f'{title} . {abstract}', own[r['qid']], known)
        out.append({**r, 'kind': kind, 'has_abstract': int(len(abstract) >= MIN_ABSTRACT), 'species_named': '; '.join(sorted(map(' '.join, named))),
                    'title': title, 'abstract': abstract, 'also_called': sorted(' '.join(b) for b in own[r['qid']] - {binomial(r['organism_name'])})})
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('draw', 'fetch', 'analyze'))
    parser.add_argument('--id', required=True, help='e.g. lotus-sample-20270103')
    parser.add_argument('--size', type=int, default=3000)
    args = parser.parse_args(argv)
    sheet, raw = ROOT / 'data/derived' / f'{args.id}.tsv', RAW_ROOT / args.id
    manifest = ROOT / 'data/manifests' / f'{args.id}.json'
    if args.command == 'fetch':
        if manifest.exists():
            raise IntegrityError('Snapshot already exists and is immutable; use a new id')
        raw.mkdir(parents=True, exist_ok=True)
        fetch(_read(sheet), raw)
        _dump(manifest, {'snapshot': args.id, 'sources': ['GBIF backbone (CC BY 4.0)', 'NCBI Taxonomy', 'OpenAlex (CC0; abstracts stay with '
                         'their publishers and are not redistributed)'], 'userAgent': USER_AGENT, 'sheetSha256': _hashes(sheet)['sha256'],
                         'rawDir': f'data/raw/lotus-sample/{args.id}', 'files': {p.name: _hashes(p) for p in sorted(raw.iterdir())}})
        return
    rows, taxa, sha256 = _lotus()
    if args.command == 'draw':
        pairs = frame(rows, {q for q, (kingdom, _) in taxa.items() if kingdom == KINGDOM}, _taxa())
        papers = collections.Counter(q for q, _ in pairs)
        _write(sheet, [{'qid': q, 'organism_name': pairs[q, p]['name'], 'ncbi_id': taxa[q][1] if taxa[q][1].isdigit() else '', 'reference': p,
                        'doi': pairs[q, p]['doi'], 'records': pairs[q, p]['records'], 'papers_of_species': papers[q]}
                       for q, p in draw(pairs, args.size)], SHEET)
        print(json.dumps({'lotusSha256': sha256, 'framePairs': len(pairs), 'frameSpecies': len(papers), 'framePapers': len({p for _, p in pairs}),
                          'frameRecords': sum(p['records'] for p in pairs.values()), 'drawn': args.size}))
        return
    made = json.loads(manifest.read_text(encoding='utf-8'))
    if made['sheetSha256'] != _hashes(sheet)['sha256'] or any(_hashes(raw / name) != h for name, h in made['files'].items()):
        raise IntegrityError('The sheet or a response does not match the manifest')
    found = sort_pairs(_read(sheet), raw, {name for _, _, name, _, _ in rows})
    _write(ROOT / 'data/derived' / f'{args.id}-kinds.tsv', found, ('qid', 'organism_name', 'reference', 'doi', 'records', 'papers_of_species',
                                                                     'has_abstract', 'kind', 'species_named'), 'w')
    result = {'snapshot': args.id, 'manifestSha256': _hashes(manifest)['sha256'], 'lotusSha256': sha256, 'seed': SEED, **summarize(found)}
    _dump(ROOT / 'data/profiles' / f'{args.id}.json', result)
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
