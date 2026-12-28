"""Are the uses in Dr. Duke's table really in the book it cites?

Checked on one source, because its full text is public and out of copyright: P. C. Standley,
Trees and Shrubs of Mexico (1920-1926), cited by 1,873 records. A species is looked up by
its numbered heading in the OCR text.

    sample : 30 random records (seed 20261228) with the sentences that mention the use.
             The judgement of each is in standley_reading.tsv (read by Claude, not yet by
             a person).
    place  : of the records with COUNTRY = Mexico whose sentence names a place, how many
             name only another place than Mexico?

The book text is downloaded to data/raw/standley/ (git-ignored) on the first run.

    python -B tools/duke_checks_20261228/standley_check.py sample|place     (PYTHONPATH=src)
"""
import bisect
import collections
import json
import random
import re
import sys
import urllib.request
from pathlib import Path

from vietherb_enrichment.acquire import USER_AGENT, _hashes
from vietherb_enrichment.duke_uses import ROOT, read_source, species_name

HERE = Path(__file__).resolve().parent
URL = 'https://archive.org/download/treesshrubsofmex01stan/treesshrubsofmex01stan_djvu.txt'
SHA256 = '105e8b6d8b3daf4f704c442420c278519ac7916fb29efdcea2b37061e24ea09a'
OTHER = (r'\b(?:West Indies|Cuba|Jamaica|Porto Rico|Santo Domingo|Haiti|Martinique|Guadeloupe|Brazil|'
         r'Peru|Colombia|Venezuela|Ecuador|Argentina|Bolivia|Chile|Guiana|Costa Rica|Nicaragua|'
         r'Salvador|Guatemala|Honduras|Panama|India|China|Philippines|Africa|Europe|France|Spain|'
         r'Hawaii|United States|Texas|California|NEWMEX|Arizona|Florida)\b')
MEXICO = (r'Mexic|Sinaloa|Oaxaca|Veracruz|Yucat|Guerrero|Jalisco|Durango|Tamaulipas|Sonora|Chihuahua|'
          r'Coahuila|Nuevo Le|San Luis Potos|Michoac|Puebla|Chiapas|Tabasco|Morelos|Hidalgo|'
          r'Guanajuato|Quer.taro|Tepic|Nayarit|Colima|Zacatecas|Aguascalientes|Baja|Palmer')


def book():
    path = ROOT / 'data/raw/standley/treesshrubsofmex01stan_djvu.txt'
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        request = urllib.request.Request(URL, headers={'User-Agent': USER_AGENT})
        with urllib.request.urlopen(request, timeout=100) as response:
            path.write_bytes(response.read())
    if _hashes(path)['sha256'] != SHA256:
        raise SystemExit('The book text differs from the one that was read')
    text = re.sub(r'-\s*\n\s*', '', path.read_text(encoding='utf-8', errors='replace'))
    return re.sub(r'\s+', ' ', text)


class Index:
    def __init__(self, text):
        self.text, self.heads, marks = text, collections.defaultdict(list), set()
        for m in re.finditer(r'\b\d{1,3}[a-z]?\.\s?([A-Z][a-z]+ [a-z][a-z\-]+)\b', text):
            self.heads[m[1].lower()].append(m.start())
            marks.add(m.start())
        marks |= {m.start() for m in re.finditer(r'\b\d{1,3}\.\s?[A-Z]{4,} ', text)}   # next genus
        self.marks = sorted(marks)

    def section(self, name):
        start = self.heads[name][0]
        i = bisect.bisect_right(self.marks, start)
        end = self.marks[i] if i < len(self.marks) else len(self.text)
        return self.text[start:min(end, start + 9000)]

    def sentences(self, name, use):
        stems = [w[:5] for w in re.sub('[^a-z]', ' ', use.lower()).split()]
        return [s.strip() for s in re.split(r'(?<=[.;])\s', self.section(name))
                if any(w in s.lower() for w in stems)]


def main(command):
    index = Index(book())
    cited = [r for r in read_source()[0] if r['REFERENCE'].strip() == 'Standley']
    found = [r for r in cited if len(index.heads.get(species_name(r['TAXON']), ())) == 1]
    if command == 'sample':
        print(len(cited), 'records cite the book;', len(found), 'have exactly one heading in it')
        random.seed(20261228)
        for n, r in enumerate(random.sample(found, 30), start=1):
            hits = index.sentences(species_name(r['TAXON']), r['ACTIVITY'])
            print(f"[{n}] ETHNO {r['ETHNO']} | {r['TAXON']} | {r['ACTIVITY']} | {r['COUNTRY']}\n     ",
                  ' // '.join(h[:300] for h in hits[:3]) or '(word not in the section, read it)')
        return
    count, only_other = collections.Counter(), []
    for r in found:
        if r['COUNTRY'] != 'Mexico':
            continue
        hits = [h.replace('New Mexico', 'NEWMEX')
                for h in index.sentences(species_name(r['TAXON']), r['ACTIVITY'])]
        mexico = any(re.search(MEXICO, h) for h in hits)
        other = [bool(re.search(OTHER, h)) for h in hits]
        kind = ('wordNotFound' if not hits else 'mexicoAndOther' if mexico and any(other) else
                'mexico' if mexico else 'onlyAnotherPlace' if all(other) else
                'noPlace' if not any(other) else 'unclear')
        count[kind] += 1
        if kind == 'onlyAnotherPlace':
            only_other.append({'ethno': r['ETHNO'], 'taxon': r['TAXON'], 'use': r['ACTIVITY'],
                               'sentence': hits[0][:300]})
    result = {'recordsCitingTheBook': len(cited), 'withOneHeading': len(found),
              'countryMexico': dict(sorted(count.items())),
              'examples': random.Random(20261228).sample(only_other, 12)}
    (HERE / 'standley_place.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n',
                                              encoding='utf-8', newline='\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main(sys.argv[1])
