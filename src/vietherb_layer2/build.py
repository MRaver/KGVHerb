"""Build an offline layer-2 plan for a set of pilot taxa and report it.

Inputs are re-verified against their committed manifests before use. Output is
a summary JSON (counts, fingerprint, adapter stats) and optionally the full
plan as JSON Lines; nothing is written to Neo4j.
"""
import argparse
import csv
import json
from pathlib import Path

from vietherb_ontology.pipeline import IntegrityError

from vietherb_enrichment.acquire import _hashes
from vietherb_enrichment.book_sheet import load_frozen
from vietherb_enrichment.vho_chemistry import load_chemical_classes
from vietherb_enrichment.wikidata_names import _csv, _lotus_inputs

from . import adapters
from .model import Builder

ROOT = Path(__file__).resolve().parents[2]
LOTUS_MANIFEST = ROOT / 'data/manifests/lotus-frozen-260413.json'
WD_SNAPSHOT = 'wikidata-vi-names-20261214'
GBIF_SNAPSHOT = 'gbif-pilot-20261220'  # for sheet v2; gbif-pilot-20261214 was for sheet v1
EXTENDED_HELP = ('also compound names, chemical classes and every GBIF id; gives another plan, '
                 'and importing it needs two more constraints')


def pilot_qids_from_sheet(path, pools=('A', 'B')):
    with open(path, encoding='utf-8-sig', newline='') as fh:
        return sorted({r['qid'] for r in csv.DictReader(fh) if r['pool'] in pools},
                      key=lambda q: int(q[1:]))


def _verified_table(root, snapshot):
    manifest = root / 'data/manifests' / f'{snapshot}.json'
    profile = json.loads((root / 'data/profiles' / f'{snapshot}.json').read_text(encoding='utf-8'))
    if profile['snapshotManifestSha256'] != _hashes(manifest)['sha256']:
        raise IntegrityError('Derived table was built from a different snapshot manifest')
    return manifest, profile, root / 'data/derived' / f'{snapshot}.tsv'


def select_pilot(sheet, book_snapshot=None, root=ROOT):
    """(QIDs, books argument of build_plan, name of the pilot's source).

    With a frozen book annotation the pilot is the one it pins; without, every row
    of the sheet (provisional, for trial builds)."""
    if not book_snapshot:
        return pilot_qids_from_sheet(sheet), None, Path(sheet).name
    path = root / 'data/manifests' / f'{book_snapshot}.json'
    manifest, pilot = load_frozen(path, root / 'data/annotation')
    return ([r['qid'] for r in pilot], (pilot, manifest, _hashes(path)['sha256']),
            book_snapshot)


def build_plan(qids, *, wd_snapshot=WD_SNAPSHOT, gbif_snapshot=GBIF_SNAPSHOT,
               lotus_manifest=LOTUS_MANIFEST, root=ROOT, books=None, extended=False):
    """(Plan, adapter statistics). `extended` only adds records: without it the plan is the
    one imported on 2026-12-28."""
    b = Builder()
    paths, _ = _lotus_inputs(lotus_manifest)
    lotus_src = adapters.source_from_manifest(b, lotus_manifest)
    stats = {'lotus': adapters.lotus_occurrences(b, _csv(paths['frozen']), qids, lotus_src)}

    wd_manifest, _, wd_table = _verified_table(root, wd_snapshot)
    wd_src = adapters.source_from_manifest(b, wd_manifest, artifact=wd_snapshot)
    with open(wd_table, encoding='utf-8', newline='') as fh:
        stats['wikidataNames'] = adapters.wikidata_names(
            b, csv.DictReader(fh, delimiter='\t'), qids, wd_src, wd_snapshot)

    gb_manifest, gb_profile, gb_table = _verified_table(root, gbif_snapshot)
    gb_src = adapters.source_from_manifest(b, gb_manifest, artifact=gbif_snapshot)
    with open(gb_table, encoding='utf-8', newline='') as fh:
        gbif_rows = list(csv.DictReader(fh, delimiter='\t'))
    stats['gbif'] = adapters.gbif_taxa(b, gbif_rows, qids, gb_src, lotus_src, gbif_snapshot,
                                       gb_profile['backbone']['pubDate'][:10])
    if books:
        stats['books'] = adapters.book_names(b, *books)
    if extended:
        inchikeys = b.ids('Compound')
        compounds, gbif_ids = adapters.lotus_metadata(_csv(paths['metadata']), inchikeys, set(qids))
        stats['lotusCompounds'] = {
            'withoutMetadata': len(inchikeys - set(compounds)),
            **adapters.lotus_compounds(b, compounds, lotus_src, load_chemical_classes())}
        stats['lotusIdentifiers'] = adapters.lotus_identifiers(
            b, gbif_ids, {r['qid']: r['organism_name'] for r in gbif_rows}, lotus_src)
    return b.build(), stats


def main(argv=None):
    csv.field_size_limit(1 << 30)
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--sheet', type=Path, default=ROOT / 'data/annotation/book-names-sheet-v2.csv',
                        help='take pilot QIDs from this sheet (provisional until annotated)')
    parser.add_argument('--gbif-snapshot', default=GBIF_SNAPSHOT,
                        help='GBIF snapshot made for that sheet')
    parser.add_argument('--book-snapshot',
                        help='frozen book annotation (book-names-YYYYMMDD): its pilot replaces '
                             'the whole sheet, and its names are added')
    parser.add_argument('--extended', action='store_true', help=EXTENDED_HELP)
    parser.add_argument('--out', type=Path, default=ROOT / '.tmp/layer2-plan-summary.json')
    parser.add_argument('--jsonl', type=Path, help='also write every record as JSON Lines')
    args = parser.parse_args(argv)
    qids, books, pilot_source = select_pilot(args.sheet, args.book_snapshot)
    plan, stats = build_plan(qids, gbif_snapshot=args.gbif_snapshot, books=books,
                             extended=args.extended)
    summary = {'pilotTaxa': len(qids), 'pilotSource': pilot_source,
               'gbifSnapshot': args.gbif_snapshot, 'extended': args.extended,
               'fingerprint': plan.fingerprint, 'counts': plan.counts(), 'adapters': stats}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    if args.jsonl:
        with open(args.jsonl, 'w', encoding='utf-8', newline='\n') as fh:
            for table in ('sources', 'entities', 'assertions', 'evidences'):
                for record in getattr(plan, table):
                    fh.write(json.dumps({'table': table, **record}, ensure_ascii=False) + '\n')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
