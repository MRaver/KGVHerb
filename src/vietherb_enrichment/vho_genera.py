"""GBIF backbone status of the genus names used by VHO. Report only.

VHO places all its genus-rank classes under euphorbiaceae. Some of those names are
synonyms in the GBIF backbone (anabaena A.Juss. -> Romanoa Trevis.), and some are
placed in another family. This module counts them, and checks whether the accepted
name explains a VHO genus that has no exact-name match in LOTUS.

fetch   : GET /v1/species?name=<Genus>&datasetKey=<backbone> for every VHO genus
          class. Raw responses and manifest work as in gbif_taxa.fetch.
analyze : offline. Classify every name (see classify), then look up the VHO name
          and the accepted name among LOTUS plant genera.

Nothing here changes VHO, its IRIs, or the rules that map taxa to VHO classes.
"Synonym" is the opinion of one backbone version, not an error in VHO.
"""
import argparse
import collections
import csv
import json
import re
import urllib.parse
from pathlib import Path

from vietherb_ontology.pipeline import IntegrityError

from .acquire import _hashes
from .gbif_taxa import BACKBONE, fetch, load_responses
from .lotus_profile import VHO_KINGDOM, blank, iter_rows
from .vho_taxa import family_key

ROOT = Path(__file__).resolve().parents[2]
PLANTS = 'Plantae'
PAGE = 100
LOTUS_MANIFEST = ROOT / 'data/manifests/lotus-frozen-260413.json'


def genus_classes(vho_taxa):
    return sorted((t for t in vho_taxa if t['rankHeuristic'] == 'genus'),
                  key=lambda t: t['matchName'])


def request_plan(genera):
    """Deterministic list of (file name, API path) pairs, backbone record first."""
    return [('backbone-dataset.json', f'/dataset/{BACKBONE}')] + [
        (f"genus-{t['local']}.json", '/species?' + urllib.parse.urlencode(
            {'name': t['matchName'].capitalize(), 'datasetKey': BACKBONE, 'limit': PAGE}))
        for t in genera]


def _targets(usages):
    """Distinct accepted usages that these usages are, or point to."""
    found = {}
    for u in usages:
        accepted = u['taxonomicStatus'] == 'ACCEPTED'
        key = u['key'] if accepted else u.get('acceptedKey')
        found[key] = {'key': key, 'name': u['scientificName'] if accepted else u.get('accepted'),
                      'genus': u.get('genus', ''), 'family': u.get('family', '')}
    return [found[k] for k in sorted(found, key=str)]


def classify(usages, vho_family):
    """Status of one VHO genus name in the backbone, from its name usages.

    Only GENUS usages in kingdom Plantae count: the same spelling in another kingdom
    is an unrelated taxon. For a synonym the backbone reports the family of the
    accepted usage, so 'in the VHO family' is about that one (compared with family_key).

    accepted        : an ACCEPTED usage in the VHO family
    synonym         : no such usage; the synonyms in the VHO family share one accepted usage
                      (which the backbone may itself mark DOUBTFUL, as it does Euphorbia L.)
    severalAccepted : they lead to different accepted usages, or one is PROPARTE -> review
    otherFamily     : accepted or synonym usages exist, all in other plant families. Either
                      the family is drawn differently or the name is a homonym; not decided here
    doubtfulOnly    : plant usages exist but none is accepted or a synonym
    otherKingdom    : GENUS usages exist, none of them in Plantae
    notFound        : no GENUS usage of this name

    Returns (status, targets); targets are the accepted usages behind the status."""
    genus = [u for u in usages if u.get('rank') == 'GENUS']
    plants = [u for u in genus if u.get('kingdom') == PLANTS]
    if not plants:
        return ('otherKingdom' if genus else 'notFound'), []
    resolvable = [u for u in plants if u['taxonomicStatus'] == 'ACCEPTED'
                  or u['taxonomicStatus'].endswith('SYNONYM')]
    if not resolvable:
        return 'doubtfulOnly', []
    family = [u for u in resolvable if family_key(u.get('family')) == family_key(vho_family)]
    if not family:
        return 'otherFamily', _targets(resolvable)
    accepted = [u for u in family if u['taxonomicStatus'] == 'ACCEPTED']
    if accepted:
        return 'accepted', _targets(accepted)
    targets = _targets(family)
    if len(targets) > 1 or any(u['taxonomicStatus'] == 'PROPARTE_SYNONYM' for u in family):
        return 'severalAccepted', targets
    return 'synonym', targets


def lotus_genera(rows):
    """LOTUS genus name (lower case) -> family name -> organism QIDs; plant rows only."""
    found = collections.defaultdict(lambda: collections.defaultdict(set))
    for row in rows:
        genus, family = row['organism_taxonomy_08genus'], row['organism_taxonomy_06family']
        if row['organism_taxonomy_02kingdom'] == VHO_KINGDOM and not blank(genus):
            found[genus.lower()]['' if blank(family) else family].add(row['organism_wikidata'])
    return found


def _organisms(lotus, genus, family):
    """Organisms LOTUS lists under this genus name in this family."""
    return set().union(*(orgs for fam, orgs in lotus.get(genus.lower(), {}).items()
                         if family_key(fam) == family_key(family)))


def analyze(genera, responses, lotus):
    """(profile, rows). lotus is the result of lotus_genera."""
    classes = {t['matchName']: t for t in genera}
    rows, tally, reach = [], collections.Counter(), collections.Counter()
    for t in genera:
        body = responses[f"genus-{t['local']}.json"]
        if not body['endOfRecords']:
            raise IntegrityError('More name usages than one page; raise PAGE')
        usages = [u for u in body['results']
                  if (u.get('canonicalName') or '').lower() == t['matchName']]
        status, targets = classify(usages, t['family'])
        by_name = _organisms(lotus, t['matchName'], t['family'])
        by_target = set().union(*(_organisms(lotus, x['genus'], x['family']) for x in targets))
        same = {x['genus'].lower() for x in targets} - {t['matchName']}
        tally[status] += 1
        found = ('byName' if by_name else 'byAcceptedNameOnly' if by_target else 'none')
        reach[f'{status}:{found}'] += 1
        rows.append({
            'vho_iri': t['iri'], 'vho_local': t['local'], 'vho_family': t['family'],
            'status': status,
            'accepted_key': ' | '.join(str(x['key']) for x in targets),
            'accepted_name': ' | '.join(x['name'] or '' for x in targets),
            'accepted_genus': ' | '.join(x['genus'] for x in targets),
            'accepted_family': ' | '.join(x['family'] for x in targets),
            'accepted_genus_vho_iri': ' | '.join(classes[g]['iri'] for g in sorted(same)
                                                 if g in classes),
            'genus_usages': sum(u.get('rank') == 'GENUS' for u in usages),
            'other_kingdoms': ' | '.join(sorted({u.get('kingdom') or 'unknown' for u in usages
                                                 if u.get('rank') == 'GENUS'} - {PLANTS})),
            'usages_with_other_spelling': len(body['results']) - len(usages),
            'lotus_organisms_by_name': len(by_name),
            'lotus_organisms_by_accepted_name': len(by_target)})
    families = {family_key(t['family']) for t in genera}
    lotus_focus = {g for g, fams in lotus.items() if families & {family_key(f) for f in fams}}
    explained = {x.lower() for r in rows for x in r['accepted_genus'].split(' | ') if x}
    profile = {
        'vhoGenusClasses': len(rows), 'policy': ' '.join(classify.__doc__.split()),
        'status': dict(sorted(tally.items())),
        'statusAndLotus': dict(sorted(reach.items())),
        'synonymsWhoseAcceptedGenusIsAlsoAVhoClass':
            sum(r['status'] == 'synonym' and bool(r['accepted_genus_vho_iri']) for r in rows),
        'lotusGeneraInTheVhoFamily': {
            'total': len(lotus_focus), 'sameNameAsAVhoClass': len(lotus_focus & set(classes)),
            'acceptedNameOfAVhoClassOnly': sorted((lotus_focus - set(classes)) & explained),
            'neither': sorted(lotus_focus - set(classes) - explained)},
        'needsReview': [{k: r[k] for k in ('vho_local', 'status', 'accepted_name',
                                           'accepted_family', 'other_kingdoms')}
                        for r in rows if r['status'] not in ('accepted', 'synonym')]}
    return profile, rows


def main(argv=None):
    from .vho_taxa import load_plant_taxa
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('fetch', 'analyze'))
    parser.add_argument('--snapshot', required=True, help='e.g. gbif-vho-genera-20261228')
    args = parser.parse_args(argv)
    if not re.fullmatch(r'[a-z0-9-]+', args.snapshot):
        raise IntegrityError('Snapshot id must be lowercase letters, digits and dashes')
    genera = genus_classes(load_plant_taxa())
    if args.command == 'fetch':
        m = fetch(args.snapshot, request_plan(genera),
                  input_info={'ontology': 'src/VHO.owl',
                              'ontologySha256': _hashes(ROOT / 'src/VHO.owl')['sha256'],
                              'vhoGenusClasses': len(genera)})
        print(json.dumps({'snapshot': m['snapshot'], 'responses': len(m['responses']),
                          'backbone': m['backbone']}, ensure_ascii=False))
        return
    manifest_path = ROOT / 'data/manifests' / f'{args.snapshot}.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if manifest['input'].get('ontologySha256') != _hashes(ROOT / 'src/VHO.owl')['sha256']:
        raise IntegrityError('Snapshot was fetched for another ontology file')
    lotus_manifest = json.loads(LOTUS_MANIFEST.read_text(encoding='utf-8'))
    entry = next(f for f in lotus_manifest['files']
                 if f['name'].endswith('_frozen_metadata.csv.gz'))
    if _hashes(ROOT / entry['rawPath'])['sha256'] != entry['sha256']:
        raise IntegrityError('Local LOTUS file does not match its manifest')
    profile, rows = analyze(genera, load_responses(manifest),
                            lotus_genera(iter_rows(ROOT / entry['rawPath'])))
    out = ROOT / 'data/profiles' / f'{args.snapshot}.json'
    out.write_text(json.dumps({
        'snapshot': args.snapshot, 'snapshotManifestSha256': _hashes(manifest_path)['sha256'],
        'backbone': manifest['backbone'], 'license': manifest['license'],
        'lotus': {'artifact': lotus_manifest['artifact'], 'doi': lotus_manifest['doi'],
                  'license': lotus_manifest['license'], 'file': entry['name'],
                  'sha256': entry['sha256']},
        **profile}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    with open(ROOT / 'data/derived' / f'{args.snapshot}.tsv', 'w', encoding='utf-8',
              newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print(json.dumps({k: v for k, v in profile.items() if k not in ('policy', 'needsReview')},
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
