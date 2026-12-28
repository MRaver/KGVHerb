"""Do common names hide the recorded species in the `other` pairs?

paper_species looks for scientific names only. A text that says "tomato" next to "Solanum
tuberosum" is then sorted as `other` for tomato. This counts the `other` pairs whose title
or abstract contains an English common name of the recorded species, from the hand-written
list below. It is an upper bound: "sage" can also be the other species of the text, and
names that cover a whole genus (licorice, basil) are listed too. Offline; prints the
counts and writes common_names.tsv next to this script.

    python -B tools/paper_species_checks_20261228/common_names.py     (PYTHONPATH=src)
"""
import collections
import csv
import json
import re
from pathlib import Path

from vietherb_benchmark.feasibility import abstracts

ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT = 'pilot-papers-20261228'
COMMON = {
    'Vitis vinifera': 'grape|wine', 'Camellia sinensis': 'tea', 'Panax ginseng': 'korean ginseng|red ginseng|white ginseng|asian ginseng|ginseng root',
    'Solanum lycopersicum': 'tomato|tomatoes', 'Zea mays': 'maize|corn', 'Nicotiana tabacum': 'tobacco', 'Morus alba': 'mulberry|mori',
    'Glycine max': 'soybean|soybeans|soya|soy', 'Citrus reticulata': 'mandarin|mandarins|tangerine|tangerines|ponkan',
    'Citrus deliciosa': 'mandarin|mandarins|tangerine|tangerines', 'Salvia officinalis': 'sage', 'Artemisia annua': 'qinghao|sweet wormwood|annual wormwood',
    'Phaseolus vulgaris': 'bean|beans', 'Capsicum annuum': 'pepper|peppers|paprika', 'Pisum sativum': 'pea|peas', 'Salvia miltiorrhiza': 'danshen|dan-shen|tanshen|dan shen',
    'Olea europaea': 'olive|olives', 'Glycyrrhiza glabra': 'licorice|liquorice', 'Humulus lupulus': 'hop|hops', 'Allium sativum': 'garlic',
    'Solanum tuberosum': 'potato|potatoes', 'Sophora flavescens': 'kushen|ku-shen|kurara', 'Zingiber officinale': 'ginger', 'Piper nigrum': 'black pepper|white pepper|pepper',
    'Brassica oleracea': 'cabbage|broccoli|cauliflower|kale|brussels', 'Daucus carota': 'carrot|carrots', 'Papaver somniferum': 'opium',
    'Oryza sativa': 'rice', 'Medicago sativa': 'alfalfa|lucerne', 'Citrus maxima': 'pummelo|pomelo|shaddock', 'Citrus grandis': 'pummelo|pomelo|shaddock',
    'Allium cepa': 'onion|onions', 'Curcuma longa': 'turmeric', 'Glycyrrhiza uralensis': 'licorice|liquorice', 'Helianthus annuus': 'sunflower',
    'Brassica rapa': 'turnip|turnips|chinese cabbage|pak choi|field mustard', 'Annona squamosa': 'sugar apple|custard apple|sweetsop', 'Citrus medica': 'citron',
    'Punica granatum': 'pomegranate', 'Piper longum': 'long pepper', 'Cannabis sativa': 'hemp|marijuana|cannabis', 'Rosmarinus officinalis': 'rosemary',
    'Prunus avium': 'cherry|cherries', 'Triticum aestivum': 'wheat', 'Valeriana officinalis': 'valerian', 'Annona muricata': 'soursop|graviola',
    'Gossypium hirsutum': 'cotton', 'Garcinia mangostana': 'mangosteen', 'Annona cherimola': 'cherimoya', 'Poncirus trifoliata': 'trifoliate orange',
    'Coffea arabica': 'coffee', 'Citrus unshiu': 'satsuma|unshu|unshiu|mikan', 'Hordeum vulgare': 'barley', 'Foeniculum vulgare': 'fennel',
    'Vicia faba': 'broad bean|faba bean|field bean', 'Brassica napus': 'rape|rapeseed|canola|oilseed', 'Solanum melongena': 'eggplant|aubergine',
    'Aconitum carmichaelii': 'fuzi|chuan-wu|chuanwu', 'Matricaria chamomilla': 'chamomile|camomile', 'Chamomilla recutita': 'chamomile|camomile',
    'Glycyrrhiza inflata': 'licorice|liquorice', 'Lupinus albus': 'white lupin', 'Lupinus luteus': 'yellow lupin', 'Malus pumila': 'apple|apples', 'Malus domestica': 'apple|apples',
    'Mangifera indica': 'mango', 'Prunus persica': 'peach|peaches', 'Artemisia capillaris': 'inchinko|yin chen|yinchen', 'Raphanus sativus': 'radish|radishes',
    'Tanacetum parthenium': 'feverfew', 'Tanacetum vulgare': 'tansy', 'Trifolium pratense': 'red clover', 'Senna alexandrina': 'senna', 'Apium graveolens': 'celery',
    'Digitalis purpurea': 'foxglove', 'Digitalis lanata': 'foxglove', 'Achillea millefolium': 'yarrow', 'Panax quinquefolius': 'american ginseng', 'Artemisia dracunculus': 'tarragon',
    'Ocimum basilicum': 'basil', 'Annona reticulata': 'custard apple', 'Ipomoea batatas': 'sweet potato', 'Mentha piperita': 'peppermint', 'Strychnos nux-vomica': 'nux vomica|nux-vomica',
    'Sesamum indicum': 'sesame', 'Paeonia lactiflora': 'peony', 'Astragalus mongholicus': 'huang-qi|huangqi|astragali', 'Astragalus membranaceus': 'huang-qi|huangqi|astragali',
    'Sophora tonkinensis': 'shan-dou-gen|shandougen', 'Schisandra chinensis': 'omija|wuweizi|gomishi', 'Scutellaria baicalensis': 'huang-qin|huangqin|baikal skullcap|chinese skullcap',
    'Manihot esculenta': 'cassava', 'Ricinus communis': 'castor', 'Croton tiglium': 'croton oil', 'Croton eluteria': 'cascarilla', 'Euphorbia lathyris': 'caper spurge',
    'Euphorbia esula': 'leafy spurge', 'Euphorbia kansui': 'kansui|kan-sui|gansui', 'Euphorbia fischeriana': 'langdu|lang-du|lang du', 'Euphorbia ebracteolata': 'langdu|lang-du|lang du',
}


def main():
    manifest = json.loads((ROOT / f'data/manifests/{SNAPSHOT}.json').read_bytes())
    raw = ROOT / 'data/raw/papers' / SNAPSHOT
    texts = abstracts({e['file']: json.loads((raw / e['file']).read_bytes())
                       for e in manifest['responses']})
    with open(ROOT / f'data/derived/{SNAPSHOT}.tsv', encoding='utf-8', newline='') as fh:
        rows = [r for r in csv.DictReader(fh, delimiter='\t') if r['kind'] == 'other']
    hits, pairs, records = [], collections.Counter(), collections.Counter()
    for r in rows:
        text = ' . '.join(texts.get(r['doi'], {}).get('openalex', ('', '')))
        names = COMMON.get(r['organism_name'])
        found = names and re.search(rf'\b(?:{names})\b', text, re.IGNORECASE)
        kind = 'commonNameInText' if found else 'notInText' if names else 'noCommonNameListed'
        pairs[kind] += 1
        records[kind] += int(r['records'])
        if found:
            hits.append({'row': r['row'], 'organism_name': r['organism_name'], 'doi': r['doi'],
                         'records': r['records'], 'found': found.group(0).lower(),
                         'species_named': r['species_named'], 'title': r['title']})
    with open(Path(__file__).with_suffix('.tsv'), 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(hits[0]), delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(hits)
    print(json.dumps({'otherPairs': dict(pairs), 'otherRecords': dict(records)}, indent=2))


if __name__ == '__main__':
    main()
