"""Does Wikidata itself cite these papers for these statements?

LOTUS 260413 is an export of Wikidata. For a seeded sample of records whose paper names
only other species of the genus (`other`), and as many `own` records, this asks Wikidata
whether the statement "compound found in taxon (P703)" carries a reference "stated in
(P248)" that paper. It rules out that the export joined plants and papers wrongly.
Only Wikidata ids are sent. Writes wikidata_check.json next to this script.

    python -B tools/paper_species_checks_20261228/wikidata_check.py     (PYTHONPATH=src)
"""
import csv
import json
import random
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from vietherb_enrichment.acquire import USER_AGENT
from vietherb_enrichment.wikidata_names import ENDPOINT, _csv, _post

ROOT = Path(__file__).resolve().parents[2]
SAMPLE, SEED, BATCH = 100, 20261228, 50
QUERY = """SELECT ?c ?t ?p ?cited ?rank WHERE {
  VALUES (?c ?t ?p) { %s }
  OPTIONAL { ?c p:P703 ?s . ?s ps:P703 ?t ; wikibase:rank ?rank .
             BIND(EXISTS { ?s prov:wasDerivedFrom/pr:P248 ?p } AS ?cited) } }"""


def main():
    csv.field_size_limit(1 << 30)
    with open(ROOT / 'data/derived/pilot-papers-20261228.tsv', encoding='utf-8', newline='') as fh:
        kind = {(r['qid'], r['reference']): r['kind'] for r in csv.DictReader(fh, delimiter='\t')}
    pools = {'own': set(), 'other': set()}
    for row in _csv(ROOT / 'data/raw/lotus/260413/260413_frozen.csv.gz'):
        ids = [row[k].rsplit('/', 1)[-1] for k in ('structure_wikidata', 'organism_wikidata',
                                                   'reference_wikidata')]
        k = kind.get((ids[1], ids[2]))
        if k in pools:
            pools[k].add(tuple(ids))
    rng, out = random.Random(SEED), {}
    for k, pool in pools.items():
        sample = rng.sample(sorted(pool), SAMPLE)
        found = {}
        for i in range(0, SAMPLE, BATCH):
            part = sample[i:i + BATCH]
            values = ' '.join('(' + ' '.join(f'wd:{q}' for q in s) + ')' for s in part)
            body = _post(QUERY % values, urllib.request.urlopen, time.sleep)
            for b in json.loads(body)['results']['bindings']:
                key = tuple(b[x]['value'].rsplit('/', 1)[-1] for x in 'ctp')
                cited = b.get('cited', {}).get('value') == 'true'
                found[key] = 'cited' if cited or found.get(key) == 'cited' else (
                    'statementWithoutThisPaper' if 'cited' in b else 'noStatement')
        counts = {}
        for s in sample:
            counts[found.get(s, 'noStatement')] = counts.get(found.get(s, 'noStatement'), 0) + 1
        out[k] = {'sampled': SAMPLE, **counts,
                  'notCited': [list(s) for s in sample if found.get(s) != 'cited']}
    result = {'endpoint': ENDPOINT, 'seed': SEED,
              'retrievedUtc': datetime.now(timezone.utc).isoformat(), **out}
    with open(Path(__file__).with_suffix('.json'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
