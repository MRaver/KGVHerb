"""Which species does the paper behind a LOTUS record name?

fetch   : title and abstract of every paper cited for the taxa of the sheet, from OpenAlex or
          Europe PMC, into data/raw/papers/<id>/ (git-ignored; abstracts are not
          redistributed) with a committed manifest. Only DOIs are sent.
analyze : offline, on OpenAlex texts; sorts every (taxon, paper) pair by the species named in the text:
            own     the recorded species, a GBIF or NCBI synonym, or a spelling variant
            other   only other species of the genus are named
            none    no species of the genus is named (genus only, common name, class)
            noText  OpenAlex has no title for the DOI, or LOTUS has no DOI
          Writes data/profiles/<id>.json and every pair to data/derived/<id>.tsv.

`other` marks a pair worth reading, not an error: a paper can study more species than its
title and abstract name, and the fact itself can be true although the paper is not the
evidence for it. Species are recognised from a list of known binomials (LOTUS
organisms and the synonyms), and near-identical epithets count as own, so `other` is
more likely too small than too large. `own` can also be wrong: a synonym without its
author may belong to another species (docs/PAPER_SPECIES_CHECK.md, section 5).
"""
import argparse
import collections
import csv
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from vietherb_enrichment.acquire import USER_AGENT, _hashes
from vietherb_ontology.pipeline import IntegrityError

from .feasibility import MIN_ABSTRACT, ROOT, _dump, abstracts, download, probe_requests

RAW_ROOT = ROOT / 'data/raw/papers'
TAXA = ROOT / 'data/derived/gbif-pilot-20261220.tsv'
MIN_DECIDED = 3           # papers that name some species, before a taxon gets a share
FIRST_RANKS = {'A': 48, 'B': 32}    # the pilot if the book had every plant of the first ranks
LISTED = (1, 2, 3, 5, 10, 20)       # bins: organisms listed for one compound and paper
LICENSE = {'openalex': 'CC0 (OpenAlex metadata); abstracts stay with their publishers and are '
                       'not redistributed',
           'europepmc': 'abstracts stay with their publishers and are not redistributed; terms '
                        'of Europe PMC not reviewed'}
_ENDING = re.compile('(?:us|um|is|ii|a|e|i)$')


def binomial(name):
    """(genus, epithet), or None when the name is not a species name."""
    words = [w for w in name.replace('×', ' ').split() if w != 'x']
    ok = len(words) > 1 and re.fullmatch('[a-z][a-z-]{2,}', words[1])
    return (words[0], words[1]) if ok else None


def known_epithets(names):
    out = collections.defaultdict(set)
    for pair in map(binomial, names):
        if pair:
            out[pair[0]].add(pair[1])
    return out


def _distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, start=1):
        last, row[0] = row[0], i
        for j, y in enumerate(b, start=1):
            last, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, last + (x != y))
    return row[-1]


def same_epithet(a, b):
    """Equal up to the Latin ending and a small misspelling: corylifolia / corylifolium,
    jolkini / jolkinii, mongolicus / mongholicus, philippinensis / philippensis."""
    a, b = _ENDING.sub('', a), _ENDING.sub('', b)
    return _distance(a, b) <= (2 if min(len(a), len(b)) >= 8 else min(len(a), len(b)) >= 5)


def species_in(text, genera, known, own=()):
    """Binomials of these genera in the text. An epithet counts when it is known for the
    genus or resembles one in `own`; 'E. hirta' counts only if the genus is also written
    out. No word boundary before the genus: titles come with 'fromCroton sparsiflorus'."""
    found = set()
    for genus in genera:
        if not re.search(re.escape(genus), text, re.IGNORECASE):
            continue
        ours = [e for g, e in own if g == genus]
        pattern = rf'(?:{re.escape(genus)}|\b{re.escape(genus[0])}\.)[\s×]*([a-z][a-z-]{{2,}})'
        for match in re.finditer(pattern, text, re.IGNORECASE):
            epithet = match.group(1).lower()
            if epithet in known.get(genus, ()) or any(same_epithet(epithet, e) for e in ours):
                found.add((genus, epithet))
    return found


def classify(text, own, known):
    """('own' | 'other' | 'none' | 'noText', species named). own: set of (genus, epithet)."""
    if not text.strip(' .\n'):
        return 'noText', set()
    named = species_in(text, {g for g, _ in own}, known, own)
    if any(g == h and same_epithet(e, f) for g, e in named for h, f in own):
        return 'own', named
    return ('other' if named else 'none'), named


def pairs_from(rows, taxa):
    """{(QID, paper QID): {'doi', 'compounds'}} for the raw LOTUS rows of these taxa."""
    out = {}
    for row in rows:
        qid = row['organism_wikidata'].rsplit('/', 1)[-1]
        if qid in taxa:
            pair = out.setdefault((qid, row['reference_wikidata'].rsplit('/', 1)[-1]),
                                  {'doi': '', 'compounds': set()})
            pair['compounds'].add(row['structure_inchikey'])
            doi = (row['reference_doi'] or '').strip().lower()
            if doi and doi != 'na':
                pair['doi'] = min(filter(None, (pair['doi'], doi)))
    return out


def analyze(pairs, taxa, own_names, known, texts):
    """One row per (taxon, paper) pair."""
    rows = []
    for (qid, paper), pair in sorted(pairs.items()):
        title, abstract = texts.get(pair['doi'], {}).get('openalex', ('', ''))
        kind, named = classify(f'{title} . {abstract}', own_names[qid], known)
        rows.append({'row': taxa[qid]['row'], 'qid': qid, 'organism_name': taxa[qid]['name'],
                     'reference': paper, 'doi': pair['doi'], 'records': len(pair['compounds']),
                     'has_abstract': int(len(abstract) >= MIN_ABSTRACT), 'kind': kind,
                     'species_named': '; '.join(sorted(' '.join(n) for n in named)),
                     'title': title})
    return rows


KINDS = ('own', 'other', 'none', 'noText')


def _count(rows, weight=lambda r: 1):
    c = collections.Counter()
    for r in rows:
        c[r['kind']] += weight(r)
    decided = c['own'] + c['other']
    return {**{k: c[k] for k in KINDS}, 'total': sum(c.values()),
            'otherOfOwnAndOther': round(100 * c['other'] / decided, 1) if decided else None}


def by_organisms_listed(rows, pairs, listed):
    """Records by the number of organisms LOTUS lists for the same compound and paper. This
    needs no text at all; listed: {(InChIKey, paper QID): number of organisms}."""
    kinds, bins = {(r['qid'], r['reference']): r['kind'] for r in rows}, {}
    for (qid, paper), pair in pairs.items():
        for compound in pair['compounds']:
            n = listed[compound, paper]
            at = next((i for i, edge in enumerate(LISTED) if n <= edge), len(LISTED))
            bins.setdefault(at, []).append({'kind': kinds[qid, paper]})
    edges = (0, *LISTED, None)
    return [{'organismsListed': [edges[i] + 1, edges[i + 1]], **_count(bins[i])}
            for i in sorted(bins)]


def supported_pairs(rows, pairs, taxa=None):
    """Distinct (compound, taxon) pairs, and those with at least one paper that names the
    species; taxa: optional set of QIDs."""
    own = {(r['qid'], r['reference']) for r in rows if r['kind'] == 'own'}
    every, supported = set(), set()
    for at, pair in pairs.items():
        if taxa is None or at[0] in taxa:
            found = {(compound, at[0]) for compound in pair['compounds']}
            every |= found
            if at in own:
                supported |= found
    return {'pairs': len(every), 'withAPaperNamingTheSpecies': len(supported),
            'taxa': len({t for _, t in every}), 'taxaWithSuchAPair': len({t for _, t in supported})}


def summarize(rows):
    by_taxon = collections.defaultdict(list)
    for r in rows:
        by_taxon[r['row']].append(r)
    taxa = [{'row': k, 'organism_name': v[0]['organism_name'], 'papers': len(v), **{
        x: n for x, n in _count(v).items() if x != 'total'}} for k, v in by_taxon.items()]
    decided = [t for t in taxa if t['own'] + t['other'] >= MIN_DECIDED]
    ranked = sorted(by_taxon.values(), key=len)
    parts = [ranked[len(ranked) * i // 4:len(ranked) * (i + 1) // 4] for i in range(4)]
    return {
        'taxonPaperPairs': _count(rows),
        'taxonPaperPairsWithAbstract': _count([r for r in rows if r['has_abstract']]),
        'records': _count(rows, lambda r: r['records']),
        'pairsByNumberOfPapersOfTheTaxon': [
            {'papersPerTaxon': [len(p[0]), len(p[-1])], 'taxa': len(p),
             **_count([r for v in p for r in v])} for p in parts if p],
        'taxaWithEnoughPapers': len(decided),
        'taxaMostlyNamingOtherSpecies': sum(t['other'] > t['own'] for t in decided),
        'minPapersNamingASpecies': MIN_DECIDED,
        'perTaxon': sorted(taxa, key=lambda t: (t['row'][0], int(t['row'][2:])))}


# --- command line ------------------------------------------------------------

def load_abstracts(snapshot, lotus_sha256):
    """DOI -> source -> (title, abstract) from a fetched snapshot, checked by hash."""
    manifest = json.loads((ROOT / 'data/manifests' / f'{snapshot}.json').read_text(encoding='utf-8'))
    if manifest['inputs']['lotusFrozenSha256'] != lotus_sha256:
        raise IntegrityError('Papers were fetched for another LOTUS file')
    responses = {}
    for e in manifest['responses']:
        path = RAW_ROOT / snapshot / e['file']
        if _hashes(path)['sha256'] != e['sha256']:
            raise IntegrityError('Snapshot response does not match its manifest')
        responses[e['file']] = json.loads(path.read_bytes())
    return abstracts(responses)


def _lotus(taxa):
    """(pairs, every organism name, organisms listed per compound and paper, SHA-256) from
    the manifest-verified canonical file."""
    from vietherb_enrichment.wikidata_names import _csv, _lotus_inputs
    from .feasibility import LOTUS_MANIFEST
    csv.field_size_limit(1 << 30)
    paths, _ = _lotus_inputs(LOTUS_MANIFEST)
    names, kept, records = set(), [], set()
    for row in _csv(paths['frozen']):
        qid, paper = (row[k].rsplit('/', 1)[-1] for k in ('organism_wikidata',
                                                          'reference_wikidata'))
        names.add(row['organism_name'])
        records.add((row['structure_inchikey'], paper, qid))
        if qid in taxa:
            kept.append(row)
    listed = collections.Counter((compound, paper) for compound, paper, _ in records)
    return pairs_from(kept, taxa), names, listed, _hashes(paths['frozen'])['sha256']


def _taxa():
    with open(TAXA, encoding='utf-8', newline='') as fh:
        return {r['qid']: {'row': f"{r['pool']}-{r['rank']}", 'name': r['organism_name']}
                for r in csv.DictReader(fh, delimiter='\t')}


def _own_names():
    """(QID -> {(genus, epithet)}, snapshots used): sheet name, GBIF and NCBI synonyms."""
    from vietherb_enrichment.pilot_synonyms import load_names, read_taxa
    taxa = read_taxa()
    names, snapshots = load_names(taxa)
    return {t['qid']: {b for b in map(binomial, [t['organism_name'], *names[t['qid']]]) if b}
            for t in taxa}, snapshots


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('fetch', 'analyze'))
    parser.add_argument('--id', required=True, help='e.g. pilot-papers-20261228')
    parser.add_argument('--source', choices=sorted(LICENSE), default='openalex', help='for fetch')
    args = parser.parse_args(argv)
    if not re.fullmatch('[a-z0-9-]+', args.id):
        raise IntegrityError('Id must be lowercase letters, digits and dashes')
    manifest_path, raw = ROOT / 'data/manifests' / f'{args.id}.json', RAW_ROOT / args.id
    taxa = _taxa()
    pairs, organisms, listed, lotus_sha256 = _lotus(taxa)
    dois = {p['doi'] for p in pairs.values()} - {''}
    if args.command == 'fetch':
        if manifest_path.exists():
            raise IntegrityError('Snapshot already exists and is immutable; use a new id')
        raw.mkdir(parents=True, exist_ok=True)

        def get(item):
            name, url = item
            body = download(url)
            json.loads(body)            # refuse to keep a response that is not JSON
            (raw / name).write_bytes(body)
            return {'file': name, 'retrievedUtc': datetime.now(timezone.utc).isoformat(),
                    **_hashes(raw / name)}
        requests = [r for r in probe_requests(dois) if r[0].startswith(args.source)]
        with ThreadPoolExecutor(2) as pool:
            responses = list(pool.map(get, requests))
        _dump(manifest_path, {
            'snapshot': args.id, 'source': args.source, 'license': LICENSE[args.source],
            'userAgent': USER_AGENT, 'inputs': {'lotusFrozenSha256': lotus_sha256,
                                                'taxaSha256': _hashes(TAXA)['sha256']},
            'requests': f'feasibility.probe_requests(DOIs of these taxa), {args.source} part only',
            'dois': len(dois), 'rawDir': f'data/raw/papers/{args.id}', 'responses': responses})
        print(json.dumps({'dois': len(dois), 'responses': len(responses)}))
        return
    texts = load_abstracts(args.id, lotus_sha256)
    own, synonym_snapshots = _own_names()
    known = known_epithets(organisms | {' '.join(b) for names in own.values() for b in names})
    rows = analyze(pairs, taxa, own, known, texts)
    result = {'snapshot': args.id, 'snapshotManifestSha256': _hashes(manifest_path)['sha256'],
              'synonymSnapshots': synonym_snapshots, 'taxa': len(taxa),
              'papers': len({p for _, p in pairs}),
              'compoundTaxonPairs': supported_pairs(rows, pairs),
              'compoundTaxonPairsFirstRanks': {'ranks': FIRST_RANKS, **supported_pairs(
                  rows, pairs, {q for q, t in taxa.items()
                                if int(t['row'][2:]) <= FIRST_RANKS[t['row'][0]]})},
              'recordsByOrganismsListedForTheSameCompoundAndPaper':
                  by_organisms_listed(rows, pairs, listed), **summarize(rows)}
    _dump(ROOT / 'data/profiles' / f'{args.id}.json', result)
    with open(ROOT / 'data/derived' / f'{args.id}.tsv', 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows({**r, 'title': r['title'] if r['kind'] == 'other' else ''} for r in rows)
    print(json.dumps({k: v for k, v in result.items() if k != 'perTaxon'}, indent=2))


if __name__ == '__main__':
    main()
