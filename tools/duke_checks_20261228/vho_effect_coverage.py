"""How much of the recorded uses can be tied to the `effect` classes of VHO?

Reads the draft table data/annotation/duke-use-vho-effect-draft.tsv (written by Claude,
not reviewed). `relation`:
    same      the use word and the class name the same action (Vermifuge, anthelmintic)
    against   the use is a complaint, the class the effect against it (Fever, antipyretic).
              This is an interpretation: a plant used for fever is not a proven antipyretic.
`Word(*)` covers every use of that form, e.g. Cancer(Breast). Checks that every class exists
below vho:effect, then counts records and (species, use) pairs. Writes vho_effect_coverage.json.

    python -B tools/duke_checks_20261228/vho_effect_coverage.py     (PYTHONPATH=src)
"""
import collections
import csv
import json
from pathlib import Path

from rdflib import Graph, RDFS, URIRef

from vietherb_enrichment.duke_uses import FIRST_RANKS, ROOT

HERE = Path(__file__).resolve().parent
TABLE = ROOT / 'data/annotation/duke-use-vho-effect-draft.tsv'
USES = ROOT / 'data/derived/duke-uses-20261228.tsv'


def tsv(path):
    with open(path, encoding='utf-8', newline='') as fh:
        return list(csv.DictReader(fh, delimiter='\t'))


def effect_classes():
    graph, out = Graph(), {}
    graph.parse(ROOT / 'src/VHO.owl')
    local = lambda iri: iri.rsplit('#', 1)[-1]      # keeps 'attractant/repellent' whole  # noqa: E731
    todo = [c for c in graph.objects(None, RDFS.subClassOf) if local(c) == 'effect'][:1]
    while todo:
        for child in graph.subjects(RDFS.subClassOf, todo.pop()):
            out[local(child)] = URIRef(child)
            todo.append(child)
    return out


def lookup(table, use):
    return table.get(use) or (table.get(use.split('(')[0] + '(*)') if '(' in use else None)


def main():
    classes, table = effect_classes(), {}
    for r in tsv(TABLE):
        if r['vho_effect'] not in classes or r['relation'] not in ('same', 'against'):
            raise SystemExit(f'Bad line: {r}')
        if table.setdefault(r['use'], r) is not r:
            raise SystemExit(f"Use listed twice: {r['use']}")
    lines = [x for x in tsv(USES) if x['name_basis'] in ('sheetName', 'synonym')]
    result = {'vhoEffectClasses': len(classes), 'usesInDraftTable': len(table),
              'effectClassesReached': len({r['vho_effect'] for r in table.values()})}
    for label, keep in (('allRows', lambda row: True),
                        ('firstRanks', lambda row: int(row[2:]) <= FIRST_RANKS[row[0]])):
        pairs = {(x['row'], x['use']) for x in lines if keep(x['row'])}
        kinds = collections.Counter((lookup(table, use) or {}).get('relation', 'noClass')
                                    for _, use in pairs)
        result[label] = {'pairs': len(pairs), **dict(sorted(kinds.items())),
                         'taxaWithSame': len({row for row, use in pairs
                                              if (lookup(table, use) or {}).get('relation') == 'same'}),
                         'taxaWithAnyClass': len({row for row, use in pairs if lookup(table, use)})}
    left = collections.Counter(use for _, use in {(x['row'], x['use']) for x in lines}
                               if not lookup(table, use))
    result['mostFrequentUsesWithoutClass'] = dict(
        sorted(left.items(), key=lambda kv: (-kv[1], kv[0]))[:25])
    (HERE / 'vho_effect_coverage.json').write_text(json.dumps(result, indent=2) + '\n',
                                                   encoding='utf-8', newline='\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
