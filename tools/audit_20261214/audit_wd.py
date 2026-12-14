"""Audit Wikidata P2c claims: viwiki share among Latin-copy-only taxa, page creators (sample),
and a random sample of vietnameseCandidate values for manual inspection."""
import collections
import csv
import glob
import json
import random
import sys
import time
import urllib.parse
import urllib.request

raw_dir, tsv_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
UA = {'User-Agent': 'kgvherb-research-client'}


def fetch_json(url, tries=5):
    import urllib.error
    for i in range(tries):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or i == tries - 1:
                raise
            wait = int(exc.headers.get('Retry-After') or 10)
            exc.close()
            time.sleep(min(max(wait, 5), 60))
kinds = collections.defaultdict(dict)
for f in sorted(glob.glob(raw_dir + '/batch-*.json')):
    for b in json.load(open(f, encoding='utf-8'))['results']['bindings']:
        q = b['item']['value'].rsplit('/', 1)[-1]
        k = b['kind']['value']
        v = b.get('value', {}).get('value')
        kinds[q].setdefault(k, set()).add(v)
tsv = list(csv.DictReader(open(tsv_path, encoding='utf-8'), delimiter='\t'))
non_latin = {r['qid'] for r in tsv}
vi_kinds = ('label@vi', 'altLabel@vi', 'P1843@vi', 'viwiki')
has_vi = {q for q, d in kinds.items() if any(k in d for k in vi_kinds)}
latin_only = has_vi - non_latin
print('items with any vi value', len(has_vi), '| latin-copy-only (not in TSV)', len(latin_only))
src = collections.Counter()
for q in latin_only:
    d = kinds[q]
    src['viwiki' if 'viwiki' in d else 'no-viwiki'] += 1
    src['label@vi' if 'label@vi' in d else 'no-label@vi'] += 1
print('latin-only by presence:', dict(src))

random.seed(20261214)
sample = random.sample(sorted(q for q in latin_only if 'viwiki' in kinds[q]), 40)
creators = []
for q in sample:
    title = sorted(kinds[q]['viwiki'])[0]
    url = 'https://vi.wikipedia.org/w/api.php?' + urllib.parse.urlencode({
        'action': 'query', 'prop': 'revisions', 'titles': title, 'rvlimit': 1, 'rvdir': 'newer',
        'rvprop': 'user|timestamp', 'format': 'json', 'formatversion': 2})
    time.sleep(1.5)
    try:
        page = fetch_json(url)
        rev = page['query']['pages'][0]['revisions'][0]
        creators.append((q, title, rev['user'], rev['timestamp']))
    except Exception as exc:  # noqa: BLE001
        creators.append((q, title, 'ERROR ' + repr(exc)[:80], None))
users = sorted({c[2] for c in creators if not c[2].startswith('ERROR')})
groups = {}
for i in range(0, len(users), 40):
    url = 'https://vi.wikipedia.org/w/api.php?' + urllib.parse.urlencode({
        'action': 'query', 'list': 'users', 'ususers': '|'.join(users[i:i + 40]),
        'usprop': 'groups', 'format': 'json', 'formatversion': 2})
    time.sleep(1.5)
    for u in fetch_json(url)['query']['users']:
        groups[u['name']] = u.get('groups', [])
bot = 0
for q, title, user, ts in creators:
    isbot = 'bot' in groups.get(user, []) or 'bot' in user.lower()
    bot += isbot
    print('  ', q, '|', title, '|', user, '|', ts, '|', 'BOT' if isbot else '')
print('creator is bot (flag or name):', bot, '/', len(creators))
print('creator groups:', {u: g for u, g in groups.items()})

cand = [r for r in tsv if r['category'] == 'vietnameseCandidate']
pairs = sorted({(r['organism_name'], r['value'], r['kind'], r['family']) for r in cand})
print('candidate value rows', len(cand), 'distinct (organism,value,kind) pairs', len(pairs))
smp = random.sample(pairs, 60)
with open(out_path, 'w', encoding='utf-8') as fh:
    for p in sorted(smp):
        fh.write('\t'.join(p) + '\n')
print('sample written', out_path)
