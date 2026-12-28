"""How far do cue words get on the yes and trap questions of group V, without any reading?

The words are those of section 4 of docs/annotation/SOURCE_LABEL_GUIDE.md, which was written
before this test; nothing was tuned here. The rule looks at the sentences that name the compound
and says "có" when words for "found in the plant" outnumber the others.
Labels: named_together_reading.tsv (one reader, an LLM; not gold). Needs data/raw/papers.

    $env:PYTHONPATH='src'; .\\venv\\Scripts\\python.exe -B tools/benchmark_checks_20261228/cue_words.py
"""
import csv
import json
import re
from pathlib import Path

from vietherb_benchmark import text_pairs as tp
from vietherb_benchmark.feasibility import plain

FOUND = (r'isolat|constituent|identif|detect|contain|component|compris|composition|content of|major|found in|present in|'
         r'from the (?:leaves|roots?|seeds?|fruits?|bark|flowers?|aerial|latex|rhizomes?|stems?|whole)')
OTHER = (r'treated with|supplement|elicit|administ|\bfed\b|feeding|induced|equivalents?|scaveng|assay|control|'
         r'esters? of|derivatives? of|standard|inhibitor of|compared (?:with|to)|'
         r'cataly|convert|transferase|synthase|biosynthe|pathway|precursor|transgenic|overexpress|expressed in|enzyme')


def says(title, abstract, compound):
    name = re.compile('(?<![a-z0-9])' + '[^a-z0-9]*'.join(re.findall('[a-z0-9]+', plain(compound))) + '(?![a-z0-9])')
    sentences = [title, *re.split(r'(?<=[.;])\s+(?=[A-Z(\[])', abstract)]
    text = ' '.join([s for s in sentences if name.search(plain(s))] or sentences).lower()
    return 'có' if len(re.findall(FOUND, text)) > len(re.findall(OTHER, text)) else 'không'


def share(answers, label):
    """Right answers among the pairs with this label, in percent."""
    right = [given == label for given, truth in answers if truth == label]
    return round(100 * sum(right) / len(right))


def main():
    texts = tp.load_texts()
    with open(Path(__file__).with_name('named_together_reading.tsv'), encoding='utf-8', newline='') as fh:
        rows = [r for r in csv.DictReader(fh, delimiter='\t') if r['kept_by_final_rules'] == '1'
                and r['read_before'] == '0' and r['by_guide'] in ('có', 'không')]
    cue = [says(*texts[r['doi']], r['compound']) for r in rows]
    record = ['có' if r['kind'] == 'recorded' else 'không' for r in rows]
    rules = {'cueWords': cue, 'theKgHasARecord': record,
             'either': ['có' if 'có' in x else 'không' for x in zip(cue, record)],
             'bothOfThem': ['có' if set(x) == {'có'} else 'không' for x in zip(cue, record)]}
    out = {'pairs': {k: sum(r['by_guide'] == k for r in rows) for k in ('có', 'không')}}
    for name, given in rules.items():
        answers = list(zip(given, (r['by_guide'] for r in rows)))
        yes, trap = share(answers, 'có'), share(answers, 'không')
        out[name] = {'rightOnYesPercent': yes, 'rightOnTrapsPercent': trap, 'meanPercent': (yes + trap) / 2}
    Path(__file__).with_suffix('.json').write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n',
                                                   encoding='utf-8', newline='\n')
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
