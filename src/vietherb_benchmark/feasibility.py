"""What can the pilot data support as benchmark questions? Measurement only.

counts : offline. Answer-set sizes behind each question type, from the layer-2 plan,
         with compound names and stereo variants from the LOTUS metadata export.
probe  : for a seeded sample of (compound, plant, paper) records, ask OpenAlex and
         Europe PMC for the paper's abstract.
match  : offline. Check by string match whether each abstract names the plant and the
         compound. Synonyms and plurals are missed, so the shares are lower bounds.

Vietnamese names are only counted, never printed or written: the book annotation is
blind to the Wikidata names. Abstracts stay in data/raw (git-ignored).
"""
import argparse
import collections
import csv
import hashlib
import html
import http.client
import json
import math
import random
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path

from vietherb_enrichment.acquire import USER_AGENT, _hashes
from vietherb_ontology.pipeline import IntegrityError

ROOT = Path(__file__).resolve().parents[2]
RAW_ROOT = ROOT / 'data/raw/textprobe'
LOTUS_MANIFEST = ROOT / 'data/manifests/lotus-frozen-260413.json'
WIKIDATA_NAMES = ROOT / 'data/derived/wikidata-vi-names-20261214.tsv'
SHORT_NAME = 30         # characters; longer names are systematic names nobody would type
DATABASE_CODE = re.compile(r'(CID|NPC|EINECS|CMNPD)[ -]?[\d-]+', re.IGNORECASE)    # not a name
SAMPLE_SIZE, SEED = 300, 20261228
MIN_ABSTRACT = 100      # characters
MAX_ATTEMPTS = 5        # downloads of one URL
OPENALEX = 'https://api.openalex.org/works'
EUROPE_PMC = 'https://www.ebi.ac.uk/europepmc/webservices/rest/search'
GREEK = {'α': 'alpha', 'β': 'beta', 'ß': 'beta', 'γ': 'gamma', 'δ': 'delta', 'ε': 'epsilon',
         'ζ': 'zeta', 'η': 'eta', 'κ': 'kappa', 'λ': 'lambda', 'ω': 'omega'}


# --- counts ------------------------------------------------------------------

def short_name(name):
    """A name a person might type: not a systematic name, and not 'CID 335652'."""
    return 0 < len(name) <= SHORT_NAME and not DATABASE_CODE.fullmatch(name)


def binned(sizes, edges):
    """{'1-10': n, ..., '>50': n} for upper edges (10, 50); a size of 0 gets its own bin."""
    sizes, out, low = list(sizes), {}, 1
    if 0 in sizes:
        out['0'] = sizes.count(0)
    for high in edges:
        out[str(low) if low == high else f'{low}-{high}'] = sum(low <= n <= high for n in sizes)
        low = high + 1
    out[f'>{edges[-1]}'] = sum(n > edges[-1] for n in sizes)
    return out


def occurrences(plan):
    """(entities by key, taxon -> compounds, compound -> taxa, pair -> papers)."""
    entity = {e['key']: e for e in plan.entities}
    pair = {a['key']: (a['subjectKey'], a['objectKey']) for a in plan.assertions
            if a['type'] == 'FOUND_IN'}
    of_taxon, of_compound = collections.defaultdict(set), collections.defaultdict(set)
    for compound, taxon in pair.values():
        of_taxon[taxon].add(compound)
        of_compound[compound].add(taxon)
    papers = {p: set() for p in pair.values()}
    for e in plan.evidences:
        if e['assertionKey'] in pair and e['citesKey']:
            papers[pair[e['assertionKey']]].add(e['citesKey'])
    return entity, of_taxon, of_compound, papers


def compound_fields(rows, inchikeys):
    """(InChIKey -> LOTUS name, InChIKey -> NPClassifier class); '' where the export has none."""
    names, classes = dict.fromkeys(inchikeys, ''), dict.fromkeys(inchikeys, '')
    for row in rows:
        key = row['structure_inchikey']
        if key in names:
            for table, column in ((names, 'structure_nameTraditional'),
                                  (classes, 'structure_taxonomy_npclassifier_03class')):
                value = row[column].strip()
                if value not in ('', 'NA'):
                    table[key] = value
    return names, classes


def vho_families(plan, vho_taxa):
    """VHO family name -> pilot taxa mapped to it or to a genus or species class under it."""
    entity = {e['key']: e for e in plan.entities}
    family = {t['iri']: t['family'] for t in vho_taxa}
    out = collections.defaultdict(set)
    for a in plan.assertions:
        if a['type'] == 'MAPPED_TO':
            name = family.get(entity[a['objectKey']]['id'])
            if name:
                out[name].add(a['subjectKey'])
    return out


def question_counts(plan, names, classes, vho_taxa):
    entity, of_taxon, of_compound, papers = occurrences(plan)
    ident = {key: e['id'] for key, e in entity.items()}
    short = {c for c in of_compound if short_name(names[ident[c]])}

    skeleton = collections.defaultdict(set)     # first InChIKey block: same connectivity
    for c in of_compound:
        skeleton[ident[c][:14]].add(c)
    variants = {s: cs for s, cs in skeleton.items() if len(cs) > 1}
    grows = sum(len(set().union(*(of_compound[v] for v in skeleton[ident[c][:14]])))
                > len(of_compound[c]) for c in short)

    by_family = vho_families(plan, vho_taxa)
    in_family = [len(of_compound[c] & taxa) for taxa in by_family.values() if len(taxa) >= 2
                 for c in short if of_compound[c] & taxa]

    named = [a for a in plan.assertions if a['type'] == 'HAS_VERNACULAR_NAME']
    bearers = collections.defaultdict(set)
    for a in named:
        bearers[a['objectKey']].add(a['subjectKey'])
    several = {c for c in short if len(of_compound[c]) > 1}
    small = [cs for cs in of_taxon.values() if len(cs) <= 20]
    in_paper, in_class = collections.Counter(), collections.Counter()
    for (c, taxon), cited in papers.items():
        in_paper.update((taxon, paper) for paper in cited)
        if classes[ident[c]]:
            in_class[taxon, classes[ident[c]]] += 1
    return {
        'compoundsOfATaxon': {'taxa': len(of_taxon),
                              'answerSize': binned(map(len, of_taxon.values()), (10, 20, 50, 200)),
                              'taxaWithUpTo20': len(small),
                              'ofThoseWithTwoVariantsOfOneSkeleton':
                                  sum(len({ident[c][:14] for c in cs}) < len(cs) for cs in small)},
        'compoundsOfATaxonInOnePaper': {'taxonPaperPairs': len(in_paper), 'answerSize':
                                        binned(in_paper.values(), (1, 10, 20))},
        'compoundsOfOneClassInATaxon': {
            'compoundsWithAnNpclassifierClass': sum(bool(classes[ident[c]]) for c in of_compound),
            'taxonClassPairs': len(in_class), 'taxa': len({t for t, _ in in_class}),
            'answerSize': binned(in_class.values(), (1, 10, 20))},
        'taxaOfACompound': {'compounds': len(of_compound), 'withAShortName': len(short),
                            'answerSizeForShortNames':
                                binned((len(of_compound[c]) for c in short), (1, 5, 20))},
        'papersOfACompoundInATaxon': {'pairs': len(papers), 'answerSize':
                                      binned(map(len, papers.values()), (1, 2, 5))},
        'compoundsSharedByTwoTaxa': {
            'taxonPairs': math.comb(len(of_taxon), 2),
            'answerSize': binned((len(x & y) for x, y in combinations(of_taxon.values(), 2)),
                                 (5, 20))},
        'taxaOfAVhoFamilyWithACompound': {
            'familiesWithTwoOrMoreTaxa': sum(len(t) >= 2 for t in by_family.values()),
            'familyCompoundPairs': len(in_family), 'answerSize': binned(in_family, (1, 5, 20))},
        'taxonOfAVietnameseName': {
            'source': 'Wikidata names, heuristic candidates; to be replaced by the book names',
            'taxaWithAName': len({a['subjectKey'] for a in named}), 'names': len(bearers),
            'namesSharedByTwoPilotTaxa': sum(len(t) > 1 for t in bearers.values())},
        'noRecord': {'pairsOfAShortNamedCompoundInTwoOrMoreTaxaWithATaxonThatLacksIt':
                     sum(len(of_taxon) - len(of_compound[c]) for c in several)},
        'compoundNames': {'compounds': len(of_compound),
                          'withAName': sum(bool(names[ident[c]]) for c in of_compound),
                          'withAShortName': len(short), 'shortNameLimit': SHORT_NAME},
        'stereoVariants': {
            'skeletons': len(skeleton), 'skeletonsWithSeveralInchikeys': len(variants),
            'compoundsInThem': sum(map(len, variants.values())),
            'shortNamedCompoundsThatGainTaxaIfVariantsAreMerged': grows}}


def record_twins(plan, min_overlap=0.9, min_papers=3):
    """Pilot taxa whose (compound, paper) records are nearly the same set.

    Overlap is |A & B| / |A | B|. min_papers keeps out taxa that merely appear together
    in one or two surveys. Such taxa are probably one plant under two names, but this
    says nothing about taxonomy: it only shows that their records are not independent."""
    entity, _, _, papers = occurrences(plan)
    records = collections.defaultdict(set)
    for (compound, taxon), cited in papers.items():
        records[taxon].update((compound, paper) for paper in cited)
    pairs, group = [], {}
    for a, b in combinations(sorted(records, key=lambda k: entity[k]['scientificName']), 2):
        shared = records[a] & records[b]
        overlap = len(shared) / len(records[a] | records[b])
        if overlap < min_overlap or len({paper for _, paper in shared}) < min_papers:
            continue
        pairs.append({'taxa': [entity[k]['scientificName'] for k in (a, b)],
                      'records': [len(records[a]), len(records[b])], 'shared': len(shared),
                      'papers': len({paper for _, paper in shared}), 'overlap': round(overlap, 2)})
        merged = group.get(a, {a}) | group.get(b, {b})
        group.update(dict.fromkeys(merged, merged))
    groups = {frozenset(g) for g in group.values()}
    return {'minOverlap': min_overlap, 'minPapers': min_papers, 'taxaInThem': len(group),
            'groups': len(groups), 'pairs': sorted(pairs, key=lambda x: -x['shared'])}


def shared_names(name_rows, pilot):
    """Vietnamese names that Wikidata gives to several LOTUS organisms. Counts only.

    Two items may be one species under two names, so this is an upper bound on real
    ambiguity."""
    bearers = collections.defaultdict(set)
    for r in name_rows:
        if r['category'] == 'vietnameseCandidate':
            text = unicodedata.normalize('NFC', r['value'])
            bearers[' '.join(text.split()).lower()].add(r['qid'])
    shared = [qids for qids in bearers.values() if len(qids) > 1]
    touching = [qids for qids in shared if qids & pilot]
    return {'names': len(bearers), 'sharedByTwoOrMoreOrganisms': len(shared),
            'ofThoseTouchingAPilotTaxon': len(touching),
            'organismsToAddForThose': len(set().union(*touching) - pilot)}


# --- text probe --------------------------------------------------------------

def sample_records(plan, names, size=SAMPLE_SIZE, seed=SEED):
    """Seeded simple random sample of FOUND_IN evidences (one compound, plant and paper)."""
    entity = {e['key']: e for e in plan.entities}
    pair = {a['key']: a for a in plan.assertions if a['type'] == 'FOUND_IN'}
    pool = sorted((e for e in plan.evidences if e['assertionKey'] in pair and e['citesKey']),
                  key=lambda e: e['key'])
    out = []
    for e in random.Random(seed).sample(pool, size):
        a = pair[e['assertionKey']]
        compound, taxon, paper = (entity[k] for k in (a['subjectKey'], a['objectKey'],
                                                      e['citesKey']))
        out.append({'evidence_key': e['key'], 'inchikey': compound['id'],
                    'compound_name': names[compound['id']], 'taxon': taxon['id'],
                    'scientific_name': taxon['scientificName'], 'reference': paper['id'],
                    'doi': min(paper.get('doi') or [''], key=str).lower()})
    return out, len(pool)


def _chunks(items, size):
    return [items[i:i + size] for i in range(0, len(items), size)]


def probe_requests(dois):
    """[(file name, URL)]. Only DOIs are sent."""
    dois = sorted(set(dois) - {''})
    # OpenAlex splits a filter at commas and pipes, so such DOIs are asked one by one.
    odd = [d for d in dois if re.search('[,|]', d)]
    out = [(f'openalex-{i:02}.json', OPENALEX + '?' + urllib.parse.urlencode(
        {'filter': 'doi:' + '|'.join(part), 'per-page': 50,
         'select': 'doi,title,abstract_inverted_index'}))
        for i, part in enumerate(_chunks([d for d in dois if d not in odd], 50))]
    out += [(f'openalex-odd-{i:02}.json', f'{OPENALEX}/doi:{urllib.parse.quote(d)}'
             '?select=doi,title,abstract_inverted_index') for i, d in enumerate(odd)]
    return out + [(f'europepmc-{i:02}.json', EUROPE_PMC + '?' + urllib.parse.urlencode(
        {'query': ' OR '.join(f'DOI:"{d}"' for d in part), 'resultType': 'core',
         'format': 'json', 'pageSize': 100})) for i, part in enumerate(_chunks(dois, 25))]


def download(url, opener=urllib.request.urlopen, sleep=time.sleep):
    request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
    for attempt in range(MAX_ATTEMPTS):
        try:
            with opener(request, timeout=60) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return b'{}'
            if exc.code not in (429, 500, 502, 503, 504) or attempt == MAX_ATTEMPTS - 1:
                raise
            exc.close()
        # a reset while connecting comes wrapped in URLError, one while reading does not
        except (urllib.error.URLError, http.client.IncompleteRead, ConnectionError, TimeoutError):
            if attempt == MAX_ATTEMPTS - 1:
                raise
        sleep(5 * 2 ** attempt)


def from_inverted_index(index):
    words = {pos: word for word, places in (index or {}).items() for pos in places}
    return ' '.join(words[i] for i in sorted(words))


def strip_markup(text):
    text = re.sub(r'</?(?:i|b|u|em|strong|sub|sup)\b[^>]*>', '', text or '')
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', text)).split())


def abstracts(responses):
    """DOI -> source -> (title, abstract), from the parsed response of every file."""
    out = collections.defaultdict(dict)
    for name, body in responses.items():
        if name.startswith('openalex'):
            for w in body.get('results', [body] if body.get('doi') else []):
                doi = (w.get('doi') or '').lower().removeprefix('https://doi.org/')
                out[doi]['openalex'] = (strip_markup(w.get('title')), strip_markup(
                    from_inverted_index(w.get('abstract_inverted_index'))))
        else:
            if body['hitCount'] > len(body['resultList']['result']):
                raise IntegrityError('Europe PMC returned more hits than one page')
            for r in body['resultList']['result']:
                out[(r.get('doi') or '').lower()]['europepmc'] = (
                    strip_markup(r.get('title')), strip_markup(r.get('abstractText')))
    return out


def plain(text):
    text = unicodedata.normalize('NFKC', text).lower()
    return ''.join(GREEK.get(ch, ch) for ch in text)


def names_compound(text, name):
    """The whole name occurs in the text, whatever separates its letter and digit runs."""
    tokens = re.findall('[a-z0-9]+', plain(name))
    return bool(tokens) and re.search('(?<![a-z0-9])' + '[^a-z0-9]*'.join(tokens)
                                      + '(?![a-z0-9])', plain(text)) is not None


def written(name):
    """How texts write a compound name, as a pattern for Python and for the browser: (+)-beta-Amyrin
    also finds β-amyrin. A stereo mark in front does not count, as in `names_compound`."""
    letter = {word: ''.join(g for g in GREEK if GREEK[g] == word) for word in GREEK.values()}
    words = re.compile('|'.join(sorted(letter, key=len, reverse=True)))
    bracket = r'[(\[]?' if re.match(r'[(\[]\w', name) else ''                  # (6)-gingerol, [6]-gingerol
    return bracket + r'[\W_]*'.join(words.sub(lambda m: f'(?:{m[0]}|[{letter[m[0]]}])', token)
                         for token in re.findall('[a-z0-9]+', plain(name))) or '(?!)'


def names_taxon(text, scientific_name):
    """'species' (genus may be abbreviated), 'genus' if only the genus occurs, else ''."""
    genus, epithet = [t for t in scientific_name.replace('×', ' ').split() if t != 'x'][:2]
    g, initial, e = re.escape(genus), re.escape(genus[0]), re.escape(epithet)
    if re.search(rf'\b(?:{g}\s+|{initial}\.\s*|{initial}\s+){e}\b', text, re.IGNORECASE):
        return 'species'
    return 'genus' if re.search(rf'\b{g}\b', text, re.IGNORECASE) else ''


def wilson(hits, n, z=1.959964):
    """95% interval of a proportion, in percent."""
    p, d = hits / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(100 * (mid - half), 1), round(100 * (mid + half), 1)]


def listed_species(rows, records):
    """(InChIKey, paper QID) -> {organism QID: name} that LOTUS lists for a sampled pair."""
    found = {(r['inchikey'], r['reference'].split(':', 1)[1]): {} for r in records}
    for row in rows:
        key = (row['structure_inchikey'], row['reference_wikidata'].rsplit('/', 1)[-1])
        if key in found:
            found[key][row['organism_wikidata'].rsplit('/', 1)[-1]] = row['organism_name']
    return found


def match_records(records, texts, listed):
    rows = []
    for r in records:
        found = {s: t for s, t in texts.get(r['doi'], {}).items()} if r['doi'] else {}
        body = ' \n '.join(f'{title}. {abstract}' for title, abstract in found.values())
        name = r['compound_name']
        in_text = names_taxon(body, r['scientific_name'])
        organisms = listed[r['inchikey'], r['reference'].split(':', 1)[1]]
        congeners = sorted({n for q, n in organisms.items() if f'wikidata:{q}' != r['taxon']
                            and n.split()[0] == r['scientific_name'].split()[0] and ' ' in n})
        rows.append({**r, **{f'abstract_{s}': int(len(found.get(s, ('', ''))[1]) >= MIN_ABSTRACT)
                             for s in ('openalex', 'europepmc')},
                     'short_name': int(0 < len(name) <= SHORT_NAME),
                     'names_taxon': in_text,
                     'names_compound': int(bool(name) and names_compound(body, name)),
                     'congeners_listed': ' | '.join(congeners),
                     'only_congener_in_text': ' | '.join(
                         n for n in congeners if in_text != 'species'
                         and names_taxon(body, n) == 'species')})
    return rows


def summarize(rows):
    def share(test, among=lambda r: True):
        base = [r for r in rows if among(r)]
        hits = sum(map(bool, map(test, base)))
        return {'hits': hits, 'of': len(base), 'percent': round(100 * hits / len(base), 1),
                'wilson95': wilson(hits, len(base))} if base else {'hits': 0, 'of': 0}

    def any_abstract(r):
        return r['abstract_openalex'] or r['abstract_europepmc']

    def both(r):
        return r['names_taxon'] == 'species' and r['names_compound']
    return {'records': len(rows), 'papers': len({r['doi'] for r in rows if r['doi']}),
            'abstractInOpenAlex': share(lambda r: r['abstract_openalex']),
            'abstractInEuropePmc': share(lambda r: r['abstract_europepmc']),
            'abstractInEither': share(any_abstract),
            'textNamesTheSpecies': share(lambda r: r['names_taxon'] == 'species'),
            'textNamesOnlyTheGenus': share(lambda r: r['names_taxon'] == 'genus'),
            'textNamesTheCompound': share(lambda r: r['names_compound']),
            'textNamesSpeciesAndCompound': share(both),
            'lotusListsACongenerForTheSameCompoundAndPaper': share(lambda r: r['congeners_listed']),
            'textNamesOnlySuchACongener': share(lambda r: r['only_congener_in_text']),
            'sameAmongShortNamedCompoundsWithAnAbstract':
                share(both, lambda r: r['short_name'] and any_abstract(r))}


# --- command line ------------------------------------------------------------

def _lotus_metadata():
    """(rows, SHA-256) of the verified LOTUS metadata export."""
    from vietherb_enrichment.lotus_profile import iter_rows
    manifest = json.loads(LOTUS_MANIFEST.read_text(encoding='utf-8'))
    entry = next(f for f in manifest['files'] if f['name'].endswith('_frozen_metadata.csv.gz'))
    if _hashes(ROOT / entry['rawPath'])['sha256'] != entry['sha256']:
        raise IntegrityError('Local LOTUS file does not match its manifest')
    return iter_rows(ROOT / entry['rawPath']), entry['sha256']


def first_ranks(sheet_rows, limits):
    """QIDs of the first ranks of each pool, e.g. {'A': 48, 'B': 32}."""
    return sorted((r['qid'] for r in sheet_rows if int(r['rank']) <= limits.get(r['pool'], 0)),
                  key=lambda q: int(q[1:]))


def _inputs(limits=None):
    from vietherb_layer2 import build
    csv.field_size_limit(1 << 30)
    sheet = ROOT / 'data/annotation/book-names-sheet-v2.csv'
    qids, books, _ = build.select_pilot(sheet)
    if limits:
        with open(sheet, encoding='utf-8-sig', newline='') as fh:
            qids = first_ranks(csv.DictReader(fh), limits)
    plan, _ = build.build_plan(qids, books=books)
    rows, sha256 = _lotus_metadata()
    names, classes = compound_fields(rows, [e['id'] for e in plan.entities
                                            if e['kind'] == 'Compound'])
    return plan, names, classes, {'layer2Plan': plan.fingerprint, 'lotusMetadataSha256': sha256}


def _dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8',
                    newline='\n')


def main(argv=None):
    from vietherb_enrichment.vho_taxa import load_plant_taxa
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('counts', 'probe', 'match'))
    parser.add_argument('--id', required=True, help='e.g. benchmark-counts-20261228')
    parser.add_argument('--first', nargs=2, type=int, metavar=('A', 'B'),
                        help='counts only: use the first A and B ranks of the two pools, '
                             'as if the book had all of them')
    args = parser.parse_args(argv)
    if not re.fullmatch('[a-z0-9-]+', args.id):
        raise IntegrityError('Id must be lowercase letters, digits and dashes')
    profile = ROOT / 'data/profiles' / f'{args.id}.json'
    manifest_path = ROOT / 'data/manifests' / f'{args.id}.json'
    if args.command == 'counts':
        limits = dict(zip('AB', args.first)) if args.first else None
        plan, names, classes, inputs = _inputs(limits)
        if limits:
            inputs['firstRanksOfEachPool'] = limits
        pilot = {e['id'].split(':', 1)[1] for e in plan.entities
                 if e['kind'] == 'Taxon' and e['id'].startswith('wikidata:')}
        with open(WIKIDATA_NAMES, encoding='utf-8', newline='') as fh:
            shared = shared_names(csv.DictReader(fh, delimiter='\t'), pilot)
        inputs['wikidataNamesSha256'] = _hashes(WIKIDATA_NAMES)['sha256']
        result = {'inputs': inputs, **question_counts(plan, names, classes, load_plant_taxa()),
                  'vietnameseNamesSharedAcrossLotus': shared,
                  'taxaWithTheSameRecords': record_twins(plan)}
        _dump(profile, result)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    if args.command == 'probe':
        if manifest_path.exists():
            raise IntegrityError('Snapshot already exists and is immutable; use a new id')
        plan, names, _, inputs = _inputs()
        records, pool = sample_records(plan, names)
        raw = RAW_ROOT / args.id
        raw.mkdir(parents=True, exist_ok=True)

        def fetch(item):
            name, url = item
            body = download(url)
            json.loads(body)        # refuse to keep a response that is not JSON
            (raw / name).write_bytes(body)
            return {'file': name, 'url': url, 'retrievedUtc':
                    datetime.now(timezone.utc).isoformat(), **_hashes(raw / name)}
        with ThreadPoolExecutor(3) as pool_:
            responses = list(pool_.map(fetch, probe_requests(r['doi'] for r in records)))
        _dump(manifest_path, {
            'snapshot': args.id, 'inputs': inputs, 'userAgent': USER_AGENT,
            'sample': {'population': pool, 'size': len(records), 'seed': SEED,
                       'method': 'random.Random(seed).sample over FOUND_IN evidences sorted by key'},
            'rawDir': f'data/raw/textprobe/{args.id}', 'records': records, 'responses': responses})
        print(json.dumps({'records': len(records), 'responses': len(responses)}))
        return
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    responses = {}
    for e in manifest['responses']:
        body = (RAW_ROOT / args.id / e['file']).read_bytes()
        if hashlib.sha256(body).hexdigest() != e['sha256']:
            raise IntegrityError('Snapshot response does not match its manifest')
        responses[e['file']] = json.loads(body)
    lotus, sha256 = _lotus_metadata()
    if sha256 != manifest['inputs']['lotusMetadataSha256']:
        raise IntegrityError('Sample was drawn from another LOTUS file')
    rows = match_records(manifest['records'], abstracts(responses),
                         listed_species(lotus, manifest['records']))
    result = {'snapshot': args.id, 'snapshotManifestSha256': _hashes(manifest_path)['sha256'],
              'sample': manifest['sample'], **summarize(rows)}
    _dump(profile, result)
    with open(ROOT / 'data/derived' / f'{args.id}.tsv', 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
