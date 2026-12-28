"""Other scientific names of the pilot taxa, as a lookup aid for the book annotation.

Older books index a plant under a name that is a synonym today (Cassia angustifolia for
Senna alexandrina, Euphorbia pilulifera for E. hirta). This lists, per row of the sheet,
the species names that GBIF and NCBI Taxonomy give for the same taxon.

fetch      : GET /v1/species/{accepted key}/synonyms for every taxon that gbif_taxa resolved.
fetch-ncbi : one NCBI efetch request for the NCBI ids that LOTUS records for the taxa.
analyze    : offline; merges both into data/annotation/<out>.tsv.

Names keep their authors, because two species can carry the same binomial: Euphorbia
lathyris Georgi is a synonym of E. fischeriana, E. lathyris L. a species of its own.
Scientific names only: the vernacular names in the responses are never read, because the
annotation must stay blind to them. A listed name is the opinion of its source; whether
the book means the same plant is still the annotator's judgement.
"""
import argparse
import collections
import csv
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

from vietherb_ontology.pipeline import IntegrityError

from .acquire import USER_AGENT, _hashes
from .gbif_taxa import ACCEPTED_RESOLUTIONS, BACKBONE, fetch, load_responses

ROOT = Path(__file__).resolve().parents[2]
TAXA = ROOT / 'data/derived/gbif-pilot-20261220.tsv'
GBIF_SNAPSHOT, NCBI_SNAPSHOT = 'gbif-pilot-synonyms-20261228', 'ncbi-pilot-taxa-20261228'
NCBI = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi'
PAGE = 1000
_BINOMIAL = re.compile(r'[A-Z][a-z]+(?<!aceae) [a-z][a-z-]+')


def request_plan(taxa):
    keys = sorted({int(t['resolved_key']) for t in taxa
                   if t['resolution'] in ACCEPTED_RESOLUTIONS})
    return [('backbone-dataset.json', f'/dataset/{BACKBONE}')] + [
        (f'synonyms-{k}.json', f'/species/{k}/synonyms?limit={PAGE}') for k in keys]


def gbif_names(usages):
    """{binomial: authors} of the species-rank usages. Left out: lower ranks, and the
    'X' variants that GBIF generates from 'X ex Y'. p.p. = only part of the name's use."""
    out = collections.defaultdict(set)
    for u in usages:
        name = u.get('canonicalName') or ''
        if (u.get('rank') == 'SPECIES' and _BINOMIAL.fullmatch(name)
                and u.get('origin') != 'EX_AUTHOR_SYNONYM'):
            part = ' p.p.' if u.get('taxonomicStatus') == 'PROPARTE_SYNONYM' else ''
            out[name].add(((u.get('authorship') or '').strip() + part).strip())
    return dict(out)


def ncbi_names(taxon):
    """{binomial: authors} of one NCBI <Taxon>: current name, synonyms, equivalent names.
    Misspellings are left out."""
    names, authorities = [taxon.findtext('ScientificName') or ''], []
    for other in taxon.findall('OtherNames'):
        names += [e.text or '' for tag in ('Synonym', 'EquivalentName') for e in other.findall(tag)]
        authorities += [n.findtext('DispName') or '' for n in other.findall('Name')
                        if n.findtext('ClassCDE') == 'authority']
    out = {n: set() for n in names if _BINOMIAL.fullmatch(n)}
    for words in map(str.split, authorities):
        name, author = ' '.join(words[:2]), ' '.join(words[2:])
        if name in out and not re.match(r'(var|subsp|f|convar|cv)\. ', author):
            out[name].add(author)
    return out


def names_by_taxon(taxa, responses, ncbi, ncbi_ids):
    """QID -> {binomial: (authors, sources)}: every other name of the row's plant, with
    GBIF's accepted name. GBIF's authors win; NCBI fills the gaps."""
    out = {}
    for t in taxa:
        gbif, second = {}, collections.defaultdict(set)
        if t['resolution'] in ACCEPTED_RESOLUTIONS:
            body = responses[f"synonyms-{t['resolved_key']}.json"]
            if not body['endOfRecords']:
                raise IntegrityError('More synonyms than one page; raise PAGE')
            gbif = {t['gbif_species']: set(), **gbif_names(body['results'])}
        for i in ncbi_ids.get(t['qid'], ()):
            for name, authors in ncbi_names(ncbi[i]).items():
                second[name] |= authors
        out[t['qid']] = {n: (gbif.get(n) or second.get(n) or set(),
                             {s for s, names in (('GBIF', gbif), ('NCBI', second)) if n in names})
                         for n in (gbif.keys() | second.keys()) - {t['organism_name'], ''}}
    return out


def related_rows(taxa, names):
    """QID -> rows whose sheet name is listed here, or that list this row's sheet name, or
    that share the accepted species. Same plant or only the same name: the authors tell."""
    out = {t['qid']: [] for t in taxa}
    for a in taxa:
        for b in taxa:
            if a['qid'] != b['qid'] and (
                    b['organism_name'] in names[a['qid']] or a['organism_name'] in names[b['qid']]
                    or (a['resolved_key'] and a['resolved_key'] == b['resolved_key'])):
                out[a['qid']].append(f"{b['pool']}-{b['rank']} {b['organism_name']}")
    return out


def analyze(taxa, names):
    related, rows = related_rows(taxa, names), []
    for t in taxa:
        shown = [f"{name} {' / '.join(sorted(authors - {''}))}".strip()
                 + (' [NCBI]' if sources == {'NCBI'} else '')
                 for name, (authors, sources) in sorted(names[t['qid']].items())]
        rows.append({'pool': t['pool'], 'rank': t['rank'], 'qid': t['qid'],
                     'organism_name': t['organism_name'], 'other_names': '; '.join(shown),
                     'related_rows': '; '.join(related[t['qid']]),
                     'note': '' if t['resolution'] in ACCEPTED_RESOLUTIONS else
                     'GBIF chưa xác định được loài này, danh sách có thể thiếu'})
    return rows


# --- NCBI snapshot -----------------------------------------------------------

def lotus_ncbi_ids(metadata_rows, qids):
    out = collections.defaultdict(set)
    for row in metadata_rows:
        qid = row['organism_wikidata'].rsplit('/', 1)[-1]
        if qid in qids and re.fullmatch('[1-9][0-9]*', row['organism_taxonomy_ncbiid'] or ''):
            out[qid].add(row['organism_taxonomy_ncbiid'])
    return {q: sorted(v, key=int) for q, v in sorted(out.items())}


def parse_ncbi(body):
    """NCBI id -> <Taxon>; ids that were merged into another taxon point to it."""
    out = {}
    for taxon in ET.fromstring(body).findall('Taxon'):
        for i in [taxon.findtext('TaxId'), *(a.text for a in taxon.findall('AkaTaxIds/TaxId'))]:
            out[i] = taxon
    return out


def fetch_ncbi(snapshot_id, ncbi_ids, *, raw_root=ROOT / 'data/raw/ncbi',
               manifest_dir=ROOT / 'data/manifests', input_info=None,
               opener=urllib.request.urlopen, now=lambda: datetime.now(timezone.utc)):
    manifest_path = Path(manifest_dir) / f'{snapshot_id}.json'
    if manifest_path.exists():
        raise IntegrityError('Snapshot already exists and is immutable; use a new id')
    wanted = sorted({i for v in ncbi_ids.values() for i in v}, key=int)
    form = {'db': 'taxonomy', 'retmode': 'xml', 'id': ','.join(wanted)}
    request = urllib.request.Request(NCBI, data=urllib.parse.urlencode(form).encode('ascii'),
                                     headers={'User-Agent': USER_AGENT})
    with opener(request, timeout=120) as response:
        body = response.read()
    if set(wanted) - parse_ncbi(body).keys():
        raise IntegrityError('NCBI did not return every requested taxon')
    path = Path(raw_root) / snapshot_id / 'efetch-taxonomy.xml'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    manifest = {'snapshot': snapshot_id, 'source': 'ncbi-taxonomy', 'endpoint': NCBI,
                'license': 'NCBI places no restrictions on the use of its taxonomy data',
                'userAgent': USER_AGENT, 'input': input_info or {}, 'taxonIds': ncbi_ids,
                'retrievedUtc': now().isoformat(),
                'response': {'file': path.name, **_hashes(path)}}
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n',
                             encoding='utf-8', newline='\n')
    return manifest


def load_ncbi(manifest, raw_root=ROOT / 'data/raw/ncbi'):
    path = Path(raw_root) / manifest['snapshot'] / manifest['response']['file']
    if _hashes(path)['sha256'] != manifest['response']['sha256']:
        raise IntegrityError('Snapshot response does not match its manifest')
    return parse_ncbi(path.read_bytes())


# --- command line ------------------------------------------------------------

def read_taxa():
    with open(TAXA, encoding='utf-8', newline='') as fh:
        return list(csv.DictReader(fh, delimiter='\t'))


def _source():
    return {'taxa': TAXA.name, 'taxaSha256': _hashes(TAXA)['sha256']}


def load_names(taxa, gbif=GBIF_SNAPSHOT, ncbi=NCBI_SNAPSHOT):
    """(names_by_taxon, {snapshot: manifest SHA-256}) from two finished snapshots."""
    paths = [ROOT / 'data/manifests' / f'{s}.json' for s in (gbif, ncbi)]
    first, second = (json.loads(p.read_text(encoding='utf-8')) for p in paths)
    if first['input'] != _source() or second['input'] != _source():
        raise IntegrityError('Snapshot was fetched for another taxon table')
    return (names_by_taxon(taxa, load_responses(first), load_ncbi(second), second['taxonIds']),
            {p.stem: _hashes(p)['sha256'] for p in paths})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('fetch', 'fetch-ncbi', 'analyze'))
    parser.add_argument('--gbif', default=GBIF_SNAPSHOT, metavar='SNAPSHOT')
    parser.add_argument('--ncbi', default=NCBI_SNAPSHOT, metavar='SNAPSHOT')
    parser.add_argument('--out', default='pilot-synonyms-20261228')
    args = parser.parse_args(argv)
    if not all(re.fullmatch(r'[a-z0-9-]+', x) for x in (args.gbif, args.ncbi, args.out)):
        raise IntegrityError('Snapshot id must be lowercase letters, digits and dashes')
    taxa = read_taxa()
    if args.command == 'fetch':
        m = fetch(args.gbif, request_plan(taxa), input_info=_source())
        print(json.dumps({'snapshot': m['snapshot'], 'responses': len(m['responses'])}))
        return
    if args.command == 'fetch-ncbi':
        from .wikidata_names import _csv, _lotus_inputs
        csv.field_size_limit(1 << 30)
        paths, _ = _lotus_inputs(ROOT / 'data/manifests/lotus-frozen-260413.json')
        ids = lotus_ncbi_ids(_csv(paths['metadata']), {t['qid'] for t in taxa})
        m = fetch_ncbi(args.ncbi, ids, input_info=_source())
        print(json.dumps({'snapshot': m['snapshot'], 'taxaWithNcbiId': len(ids)}))
        return
    rows = analyze(taxa, load_names(taxa, args.gbif, args.ncbi)[0])
    with open(ROOT / 'data/annotation' / f'{args.out}.tsv', 'w', encoding='utf-8-sig',
              newline='') as fh:      # BOM: opened in Excel next to the sheet
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print(json.dumps({'taxa': len(rows), **{k: sum(bool(r[k]) for r in rows)
                                            for k in ('other_names', 'related_rows', 'note')}}))


if __name__ == '__main__':
    main()
