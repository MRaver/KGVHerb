"""How many of ALL LOTUS Euphorbiaceae species (not only the first 150 of pool A) are
recorded in Vietnam? One GBIF request, kept in the result file.

    fetch    : ask GBIF for the species of the family with occurrence records in Vietnam
    analyze  : offline (about 10 s, reads LOTUS); compare with every candidate of pool A

LOTUS gives a GBIF id for most organisms. When that id is a synonym in GBIF the species is
missed, so the count is a lower bound; `foundAmongFirst150` against the 49 species that
vietnam_presence finds by records shows by how much.
"""
import csv
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from vietherb_enrichment.acquire import USER_AGENT  # noqa: E402
from vietherb_enrichment.pilot_pool import build_pools  # noqa: E402
from vietherb_enrichment.vho_taxa import load_plant_taxa  # noqa: E402
from vietherb_enrichment.wikidata_names import _csv, _lotus_inputs, plant_candidates  # noqa: E402

RESULT = Path(__file__).with_suffix('.json')
EUPHORBIACEAE = 4691      # GBIF /species/match?rank=FAMILY&strict=true&name=Euphorbiaceae
URL = ('https://api.gbif.org/v1/occurrence/search?country=VN&limit=0'
       f'&familyKey={EUPHORBIACEAE}&facet=speciesKey&facetLimit=1000')


def save(value):
    RESULT.write_text(json.dumps(value, indent=1) + '\n', encoding='utf-8', newline='\n')


def fetch():
    if RESULT.exists():
        sys.exit(f'{RESULT.name} exists; it is not overwritten')
    request = urllib.request.Request(URL, headers={'User-Agent': USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        body = json.loads(response.read())
    species = {c['name']: c['count'] for c in body['facets'][0]['counts']}
    if len(species) >= 1000:
        sys.exit('The facet is cut at 1000 species')
    save({'url': URL, 'fetchedUtc': datetime.now(timezone.utc).isoformat(),
          'records': body['count'], 'recordsPerSpeciesKey': species})


def analyze():
    result = json.loads(RESULT.read_text(encoding='utf-8'))
    csv.field_size_limit(1 << 30)
    paths, info = _lotus_inputs(ROOT / 'data/manifests/lotus-frozen-260413.json')
    candidates, _ = plant_candidates(_csv(paths['frozen']), _csv(paths['metadata']))
    rows, totals = build_pools(candidates, load_plant_taxa(), sizes={'A': 10 ** 6, 'B': 0})
    here = [r for r in rows if r['gbif_id'] in result['recordsPerSpeciesKey']]
    later = [r for r in here if r['rank'] > 150]
    result['counts'] = {
        'lotus': info['files'], 'speciesInLotus': totals['A'],
        'withoutGbifId': sum(not r['gbif_id'] for r in rows),
        'familySpeciesRecordedInVietnam': len(result['recordsPerSpeciesKey']),
        'recordedInVietnam': len(here), 'foundAmongFirst150': len(here) - len(later),
        'beyondRank150': len(later),
        'beyondRank150WithAtMost10Structures': sum(r['lotus_structures'] <= 10 for r in later),
        'beyondRank150MostReferences': max(r['lotus_references'] for r in later)}
    result['beyondRank150'] = [
        [r['rank'], r['organism_name'], r['lotus_references'], r['lotus_structures']] for r in later]
    save(result)
    print(json.dumps(result['counts'], indent=1))


if __name__ == '__main__':
    {'fetch': fetch, 'analyze': analyze}[sys.argv[1]]()
