"""Do the synonyms that make a pair `own` belong to that species only?

Some `own` pairs rest on a synonym: the text never writes the name LOTUS uses. Without its
author a binomial can stand for several species: Astragalus membranaceus Moench is a
synonym of A. trimestris, but papers mean A. membranaceus (Fisch.) Bunge. This asks the
GBIF backbone for every plant species called by such a binomial and sorts the pairs:

    thisSpeciesOnly      GBIF has the name for the recorded species only
    alsoAnotherSpecies   GBIF has it for another species too: a person must decide
    anotherSpeciesOnly   GBIF puts the name elsewhere (the synonym comes from NCBI)
    unknown              the name or the recorded species is not settled in GBIF

Doubtful GBIF names are ignored. Only species names are sent; the answers come from a live
service. Writes ambiguous_synonyms.tsv and .json next to this script.

    python -B tools/paper_species_checks_20261228/ambiguous_synonyms.py     (PYTHONPATH=src)
"""
import collections
import csv
import json
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from vietherb_benchmark import paper_species as ps
from vietherb_benchmark.feasibility import download

HERE = Path(__file__).resolve().parent
BACKBONE = 'd7dddbf4-2cf0-4f39-9b2a-bb099caae36c'
ORDER = ('thisSpeciesOnly', 'alsoAnotherSpecies', 'anotherSpeciesOnly', 'unknown')


def usages(name):
    """{accepted species key: its name} for one binomial."""
    query = urllib.parse.urlencode({'name': name, 'datasetKey': BACKBONE, 'limit': 100})
    found = json.loads(download(f'https://api.gbif.org/v1/species?{query}'))
    if not found['endOfRecords']:
        raise SystemExit(f'More than one page for {name}')
    return {str(u['speciesKey']): u['species'] for u in found['results']
            if u.get('kingdom') == 'Plantae' and u.get('rank') == 'SPECIES'
            and u.get('taxonomicStatus') != 'DOUBTFUL' and u.get('speciesKey')}


def main():
    with open(ps.TAXA, encoding='utf-8', newline='') as fh:
        recorded = {r['qid']: r['resolved_key'] for r in csv.DictReader(fh, delimiter='\t')}
    own, _ = ps._own_names()
    with open(ps.ROOT / 'data/derived/pilot-papers-20261228.tsv', encoding='utf-8',
              newline='') as fh:
        rows = [r for r in csv.DictReader(fh, delimiter='\t') if r['kind'] == 'own']
    used = {}               # pair -> synonyms it rests on; empty: the text has the LOTUS name
    for r in rows:
        sheet = ps.binomial(r['organism_name'])
        named = [tuple(n.split(' ', 1)) for n in r['species_named'].split('; ')]
        hits = {s for s in own[r['qid']] for g, e in named if g == s[0] and ps.same_epithet(e, s[1])}
        direct = any(g == sheet[0] and ps.same_epithet(e, sheet[1]) for g, e in named)
        used[r['qid'], r['reference']] = set() if direct else {' '.join(s) for s in hits}
    names = sorted({n for s in used.values() for n in s})
    with ThreadPoolExecutor(6) as pool:
        found = dict(zip(names, pool.map(usages, names)))

    def verdict(qid, name):
        keys = found[name]
        if not keys or not recorded[qid]:
            return 'unknown'
        if recorded[qid] in keys:
            return 'thisSpeciesOnly' if len(keys) == 1 else 'alsoAnotherSpecies'
        return 'anotherSpeciesOnly'
    pairs, records, table = collections.Counter(), collections.Counter(), {}
    safe = set()
    for r in rows:
        at = r['qid'], r['reference']
        best = min((verdict(r['qid'], n) for n in used[at]), key=ORDER.index, default='lotusName')
        pairs[best] += 1
        records[best] += int(r['records'])
        if best in ('lotusName', 'thisSpeciesOnly'):
            safe.add(at)
        for n in used[at]:
            line = table.setdefault((r['row'], n), {
                'row': r['row'], 'organism_name': r['organism_name'], 'synonym_in_text': n,
                'verdict': verdict(r['qid'], n), 'papers': 0,
                'gbif_species': '; '.join(sorted(found[n].values()))})
            line['papers'] += 1
    taxa = ps._taxa()
    lotus, _, _, _ = ps._lotus(taxa)
    strict = [{'qid': q, 'reference': p, 'kind': 'own' if (q, p) in safe else 'x'} for q, p in lotus]
    first = {q for q, t in taxa.items() if int(t['row'][2:]) <= ps.FIRST_RANKS[t['row'][0]]}
    result = {'ownPairs': dict(pairs), 'ownRecords': dict(records), 'synonymsLookedUp': len(names),
              'compoundTaxonPairsWithoutAmbiguousNames': ps.supported_pairs(strict, lotus),
              'sameForTheFirstRanks': ps.supported_pairs(strict, lotus, first)}
    lines = sorted(table.values(), key=lambda x: (ORDER.index(x['verdict']), -x['papers'], x['row']))
    with open(HERE / 'ambiguous_synonyms.tsv', 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(lines[0]), delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(lines)
    with open(HERE / 'ambiguous_synonyms.json', 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
