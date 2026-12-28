"""Does LOTUS hold what NPClassifier says, also where a compound has several classes?

Takes the pilot compounds from the plan of 300 species, draws 40 of those with several classes
and 20 with one (seeded), adds glucose, and asks the public service at npclassifier.gnps2.org
for the classes of the SMILES that LOTUS stores. Only SMILES are sent.

    $env:PYTHONPATH='src'; .\\venv\\Scripts\\python.exe -B tools/layer2_checks_20261228/npclassifier_probe.py
"""
import csv
import json
import random
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from vietherb_benchmark.feasibility import download
from vietherb_enrichment.wikidata_names import _csv, _lotus_inputs
from vietherb_layer2.adapters import CLASS_FIELDS
from vietherb_layer2.build import LOTUS_MANIFEST, build_plan, pilot_qids_from_sheet

ROOT = Path(__file__).resolve().parents[2]
SERVICE = 'https://npclassifier.gnps2.org/classify?'
GLUCOSE, SEED = 'WQZGKKKJIJFFOK-GASJEMHNSA-N', 20261228


def labels(value):
    return sorted(x for x in value.split(' $ ') if x not in ('', 'NA'))


def main():
    csv.field_size_limit(1 << 30)
    plan, _ = build_plan(pilot_qids_from_sheet(ROOT / 'data/annotation/book-names-sheet-v2.csv'))
    pilot = {e['id'] for e in plan.entities if e['kind'] == 'Compound'}
    paths, _ = _lotus_inputs(LOTUS_MANIFEST)
    stored = {}
    for row in _csv(paths['metadata']):
        key = row['structure_inchikey']
        if key in pilot and labels(row[CLASS_FIELDS['class']]):
            stored.setdefault(key, {'name': row['structure_nameTraditional'],
                                    'smiles': row['structure_smiles'],
                                    'lotus': {k: labels(row[f]) for k, f in CLASS_FIELDS.items()}})
    several = sorted(k for k, v in stored.items() if len(v['lotus']['class']) > 1)
    one = sorted(k for k, v in stored.items() if len(v['lotus']['class']) == 1)
    rng = random.Random(SEED)
    chosen = [GLUCOSE, *rng.sample(several, 40), *rng.sample(one, 20)]

    def ask(key):
        answer = json.loads(download(SERVICE + urllib.parse.urlencode({'smiles': stored[key]['smiles']})))
        return {k: sorted(answer.get(f'{k}_results') or []) for k in CLASS_FIELDS}
    with ThreadPoolExecutor(3) as pool:
        served = dict(zip(chosen, pool.map(ask, chosen)))
    different = {k: {**stored[k], 'service': served[k]} for k in chosen if served[k] != stored[k]['lotus']}
    result = {'service': SERVICE, 'retrievedUtc': datetime.now(timezone.utc).isoformat(), 'seed': SEED,
              'pilotCompounds': len(pilot), 'withAClass': len(stored), 'withSeveralClasses': len(several),
              'asked': len(chosen), 'identical': len(chosen) - len(different),
              'glucose': {**stored[GLUCOSE], 'service': served[GLUCOSE]}, 'different': different}
    out = Path(__file__).with_suffix('.json')
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
