"""Re-query first authors and years for every row of docs/literature/matrix.csv (audit)."""
import csv
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

UA = {'User-Agent': 'kgvherb-research-client'}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


rows = list(csv.DictReader(open(sys.argv[1], encoding='utf-8-sig')))
res = {}
arx = [r for r in rows if r['identifier'].startswith('arxiv:')]
ids = ','.join(r['identifier'][6:] for r in arx)
xml = get('http://export.arxiv.org/api/query?' + urllib.parse.urlencode({'id_list': ids, 'max_results': 100}))
ns = {'a': 'http://www.w3.org/2005/Atom'}
root = ET.fromstring(xml)
by_id = {}
for e in root.findall('a:entry', ns):
    aid = e.find('a:id', ns).text.rsplit('/', 1)[-1]
    aid = re.sub(r'v\d+$', '', aid)
    authors = [a.find('a:name', ns).text for a in e.findall('a:author', ns)]
    by_id[aid] = {'first': authors[0] if authors else None, 'published': e.find('a:published', ns).text[:10],
                  'title': ' '.join(e.find('a:title', ns).text.split())}
for r in arx:
    res[r['id']] = by_id.get(r['identifier'][6:], 'MISSING')
for r in rows:
    ident = r['identifier']
    if ident.startswith('doi:'):
        time.sleep(0.5)
        try:
            m = json.loads(get('https://api.crossref.org/works/' + urllib.parse.quote(ident[4:])))['message']
            a = (m.get('author') or [{}])[0]
            issued = m.get('issued', {}).get('date-parts', [[None]])[0][0]
            res[r['id']] = {'first': (a.get('given'), a.get('family')), 'issued': issued,
                            'title': (m.get('title') or [''])[0][:90]}
        except Exception as exc:  # noqa: BLE001
            res[r['id']] = {'error': repr(exc)}
    elif ident.startswith('acl:'):
        time.sleep(0.5)
        try:
            bib = get('https://aclanthology.org/' + ident[4:] + '.bib').decode('utf-8')
            m = re.search(r'author\s*=\s*"([^"]+)"', bib, re.S)
            first = m.group(1).split(' and')[0].strip() if m else None
            y = re.search(r'year\s*=\s*"(\d{4})"', bib)
            res[r['id']] = {'firstBib': first, 'year': y.group(1) if y else None}
        except Exception as exc:  # noqa: BLE001
            res[r['id']] = {'error': repr(exc)}
for r in rows:
    print(r['id'], '| matrix:', r['first_author'], r['year'], '| source:', json.dumps(res.get(r['id']), ensure_ascii=False))
