"""Is a species that title and abstract do not name mentioned anywhere in the article?

Takes the (taxon, paper) pairs classified by vietherb_benchmark.paper_species, finds the
papers with open full text in Europe PMC, and searches the whole article for the recorded
species and all its GBIF and NCBI synonyms. `own` pairs are the control: there the species
should be found. The reference list is searched apart, because citing a title about a
species is not reporting a compound from it.

Writes fulltext_check.tsv next to this file; fulltext_reading.tsv records how Claude read
the `other` pairs whose article does name the species (to be checked by a person).
Articles go to data/raw (git-ignored). Only DOIs and PMC ids are sent. The first run takes
about 4 minutes, most of it waiting for Europe PMC.
"""
import collections
import csv
import json
import random
import re
import sys
import urllib.error
import urllib.parse
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from vietherb_benchmark import paper_species as ps  # noqa: E402
from vietherb_benchmark.feasibility import EUROPE_PMC, _chunks, abstracts, download  # noqa: E402

RAW = ROOT / 'data/raw/papers/pilot-fulltext-20261228'
SNAPSHOT = 'pilot-papers-20261228'
CONTROL, SEED = 150, 20261228       # pairs drawn from each of `own` and `none`


def open_articles(dois):
    """DOI -> PMC id of the open-access articles."""
    def ask(part):
        query = '(' + ' OR '.join(f'DOI:"{d}"' for d in part) + ') AND OPEN_ACCESS:y'
        body = download(EUROPE_PMC + '?' + urllib.parse.urlencode(
            {'query': query, 'resultType': 'lite', 'format': 'json', 'pageSize': 100}))
        return [(r['doi'].lower(), r['pmcid']) for r in json.loads(body)['resultList']['result']
                if r.get('doi') and r.get('pmcid')]
    with ThreadPoolExecutor(6) as pool:
        return dict(x for part in pool.map(ask, _chunks(sorted(dois), 40)) for x in part)


def article(pmcid):
    """(text without the reference list, reference list), or None if there is no XML."""
    path = RAW / f'{pmcid}.xml'
    if not path.exists():
        try:
            path.write_bytes(download(f'https://www.ebi.ac.uk/europepmc/webservices/rest/'
                                      f'{pmcid}/fullTextXML'))
        except urllib.error.HTTPError:
            return None
    try:
        root = ET.fromstring(path.read_bytes())
    except ET.ParseError:
        return None
    if root.find('.//body') is None:
        return None
    refs = ' '.join(' '.join(x.itertext()) for x in root.iter('ref-list'))
    for parent in list(root.iter()):
        for child in list(parent):
            if child.tag == 'ref-list':
                parent.remove(child)
    return re.sub(r'\s+', ' ', ' '.join(root.itertext())), re.sub(r'\s+', ' ', refs)


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    taxa = ps._taxa()
    pairs, organisms, _, _ = ps._lotus(taxa)
    own, _ = ps._own_names()
    known = ps.known_epithets(organisms | {' '.join(b) for n in own.values() for b in n})
    texts = abstracts({p.name: json.loads(p.read_bytes())
                       for p in (ps.RAW_ROOT / SNAPSHOT).glob('*.json')})
    rows = ps.analyze(pairs, taxa, own, known, texts)
    pmc = open_articles({r['doi'] for r in rows} - {''})
    chosen = {k: [r for r in rows if r['kind'] == k and r['doi'] in pmc]
              for k in ('other', 'own', 'none')}
    print('open articles', len(pmc), '| pairs with one:', {k: len(v) for k, v in chosen.items()})
    for k in ('own', 'none'):
        chosen[k] = random.Random(SEED).sample(chosen[k], min(CONTROL, len(chosen[k])))
    ids = sorted({pmc[r['doi']] for v in chosen.values() for r in v})
    with ThreadPoolExecutor(6) as pool:
        articles = dict(zip(ids, pool.map(article, ids)))
    out, summary = [], collections.defaultdict(collections.Counter)
    for k, v in chosen.items():
        for r in v:
            found = articles[pmc[r['doi']]]
            where = 'no full text'
            if found:
                body, refs = (ps.classify(t, own[r['qid']], known)[0] == 'own' for t in found)
                where = 'text' if body else 'reference list only' if refs else 'nowhere'
            summary[k][where] += 1
            out.append({**{f: r[f] for f in ('row', 'organism_name', 'doi', 'kind', 'records',
                                             'species_named')},
                        'pmcid': pmc[r['doi']], 'species_found_in': where, 'title': r['title']})
    with open(HERE / 'fulltext_check.tsv', 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]), delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(sorted(out, key=lambda r: (r['kind'], r['row'], r['doi'])))
    for k, c in summary.items():
        print(k, dict(c))


if __name__ == '__main__':
    main()
