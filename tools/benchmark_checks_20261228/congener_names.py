"""Are the 18 "text names only a congener" cases of the text probe one species under two names?

Reads data/derived/benchmark-text-probe-20261228.tsv, looks up both names in the GBIF
backbone and in the Catalogue of Life, and writes congener_names.tsv next to this file.
The answers come from live services: a later run can differ. Only species names are sent.
"""
import collections
import csv
import json
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROBE = HERE.parents[1] / 'data/derived/benchmark-text-probe-20261228.tsv'
GBIF = 'https://api.gbif.org/v1/species/match?'
COL = 'https://api.checklistbank.org/dataset/3LR/match/nameusage?'  # 3LR: latest COL release


def get(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'research-data-client'})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read())


def gbif(name):
    """Accepted species name, or '' if the name itself is not matched exactly at species rank."""
    m = get(GBIF + urllib.parse.urlencode({'name': name, 'kingdom': 'Plantae', 'strict': 'true'}))
    return m['species'] if m.get('matchType') == 'EXACT' and m.get('rank') == 'SPECIES' else ''


def col(name):
    m = get(COL + urllib.parse.urlencode({'scientificName': name, 'rank': 'species',
                                          'kingdom': 'Plantae'}))
    usage = m.get('usage') or {}
    if not m.get('match') or usage.get('rank') != 'species':
        return ''
    if 'accepted' in usage['status']:
        return usage['name']
    accepted = (usage.get('classification') or [{}])[0]     # parent of a synonym
    return accepted['name'] if accepted.get('rank') == 'species' else ''


def verdict(a, b):
    return 'unresolved' if not a or not b else 'same species' if a == b else 'different species'


def main():
    with open(PROBE, encoding='utf-8', newline='') as fh:
        pairs = [(r['scientific_name'], other, r['doi']) for r in csv.DictReader(fh, delimiter='\t')
                 for other in r['only_congener_in_text'].split(' | ') if other]
    names = sorted({n for a, b, _ in pairs for n in (a, b)})
    with ThreadPoolExecutor(4) as pool:
        found = {source.__name__: dict(zip(names, pool.map(source, names)))
                 for source in (gbif, col)}
    rows = []
    for a, b, doi in pairs:
        row = {'recorded_by_lotus': a, 'named_in_text': b, 'doi': doi}
        for source, accepted in found.items():
            row |= {f'{source}_recorded': accepted[a], f'{source}_named': accepted[b],
                    f'{source}_verdict': verdict(accepted[a], accepted[b])}
        rows.append(row)
    with open(HERE / 'congener_names.tsv', 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    for source in found:
        print(source, dict(collections.Counter(r[f'{source}_verdict'] for r in rows)))


if __name__ == '__main__':
    main()
