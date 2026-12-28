"""Blind annotation sheet for Vietnamese names from reference books (P2c-2).

Pools (deterministic, from the canonical LOTUS frozen list + metadata taxonomy):
  A: species-rank organisms of the focus family (Euphorbiaceae)
  B: species-rank organisms of other families that VHO also names
Both ranked by LOTUS reference count, then structure count, then QID.

Family names are compared through vho_taxa.family_key, so VHO compositae and
leguminosae cover LOTUS Asteraceae and Fabaceae (ICN Art. 18.5 names and their
nom. alt.). Sheet v1 (2026-12-14) compared exact names and so had no Asteraceae
or Fabaceae in pool B; v2 (2026-12-20) replaces it before any annotation.

The annotator walks each pool in rank order and records whether the species is
in the chosen book, with names and page. Selection rule for the pilot: the
first k rows per pool found in the book. Wikidata names are deliberately NOT
shown, so the book annotation can later serve as an unbiased reference.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from vietherb_ontology.pipeline import IntegrityError

from .lotus_profile import FOCUS_FAMILY
from .vho_taxa import family_key

ROOT = Path(__file__).resolve().parents[2]
POOL_SIZES = {'A': 150, 'B': 150}
SHEET_COLUMNS = ('pool', 'rank', 'qid', 'organism_name', 'family', 'genus', 'gbif_id',
                 'vho_link', 'lotus_references', 'lotus_structures',
                 'in_book', 'vietnamese_names', 'book_id', 'page', 'annotator_note')
ANNOTATION_COLUMNS = SHEET_COLUMNS[SHEET_COLUMNS.index('in_book'):]
GENERATED_COLUMNS = SHEET_COLUMNS[:SHEET_COLUMNS.index('in_book')]


def generated_digest(rows):
    """SHA-256 over the machine-made columns only: annotation and Excel's re-saving
    do not change it, editing or reordering the taxa does."""
    text = json.dumps([[str(r[c]) for c in GENERATED_COLUMNS] for r in rows], ensure_ascii=False)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def is_species_rank(name):
    """Binomial only: excludes genus/family-level organisms and infraspecific names."""
    parts = name.split()
    return len(parts) == 2 and parts[0][:1].isupper() and parts[1][:1].islower()


VHO_LINK_RULE = ('genus: candidate genus == VHO genus (lower-case) and that genus lies under '
                 'the candidate family; family: candidate family == VHO family after '
                 'family_key (ICN Art. 18.5 names folded onto their -aceae nom. alt.)')


def vho_link(cand, vho_genus, vho_family):
    """'genus', 'family' or 'none' (see VHO_LINK_RULE).

    vho_genus maps a VHO genus name to the VHO family above it: a genus name
    alone can be a homonym from another family or kingdom (VHO's plant genus
    anabaena, now Romanoa, vs the cyanobacterium Anabaena). vho_family holds
    family_key forms."""
    genus = (cand['genus'] or '').lower()
    family = family_key(cand['family'])
    if genus in vho_genus and family and family_key(vho_genus[genus]) == family:
        return 'genus'
    if family in vho_family:
        return 'family'
    return 'none'


def build_pools(candidates, vho_taxa, sizes=POOL_SIZES, focus_family=FOCUS_FAMILY):
    vho_family = {family_key(t['matchName']) for t in vho_taxa if t['rankHeuristic'] == 'family'}
    vho_genus = {t['matchName']: t.get('family', '') for t in vho_taxa
                 if t['rankHeuristic'] == 'genus'}
    pools = {'A': [], 'B': []}
    for qid, c in candidates.items():
        if not is_species_rank(c['organismName']):
            continue
        link = vho_link(c, vho_genus, vho_family)
        if c['family'] == focus_family:
            pools['A'].append((qid, c, link))
        elif link != 'none':
            pools['B'].append((qid, c, link))
    rows = []
    for pool in ('A', 'B'):
        ranked = sorted(pools[pool], key=lambda t: (-t[1]['references'], -t[1]['structures'],
                                                    int(t[0][1:])))
        for rank, (qid, c, link) in enumerate(ranked[:sizes[pool]], start=1):
            rows.append({'pool': pool, 'rank': rank, 'qid': qid,
                         'organism_name': c['organismName'], 'family': c['family'] or '',
                         'genus': c['genus'] or '', 'gbif_id': c['gbifid'] or '',
                         'vho_link': link, 'lotus_references': c['references'],
                         'lotus_structures': c['structures'],
                         **{k: '' for k in ANNOTATION_COLUMNS}})
    return rows, {p: len(v) for p, v in pools.items()}


def write_sheet(rows, path):
    path = Path(path)
    if path.exists():
        raise IntegrityError('Sheet exists and may hold annotations; refusing to overwrite')
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8-sig', newline='') as fh:  # BOM: Excel shows diacritics
        w = csv.DictWriter(fh, fieldnames=SHEET_COLUMNS, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def main(argv=None):
    from .vho_taxa import load_plant_taxa
    from .wikidata_names import _csv, _lotus_inputs, plant_candidates
    csv.field_size_limit(1 << 30)
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--lotus-manifest', type=Path,
                        default=ROOT / 'data/manifests/lotus-frozen-260413.json')
    parser.add_argument('--out', type=Path,
                        default=ROOT / 'data/annotation/book-names-sheet-v2.csv')
    parser.add_argument('--note', help='why this sheet version exists (stored in .meta.json)')
    args = parser.parse_args(argv)
    paths, info = _lotus_inputs(args.lotus_manifest)
    candidates, _ = plant_candidates(_csv(paths['frozen']), _csv(paths['metadata']))
    rows, pool_totals = build_pools(candidates, load_plant_taxa())
    write_sheet(rows, args.out)
    meta = {'sheet': args.out.name, 'lotusInput': info, 'poolSizes': POOL_SIZES,
            'poolTotalsBeforeCut': pool_totals, 'focusFamily': FOCUS_FAMILY,
            'ranking': 'LOTUS frozen references desc, structures desc, QID asc',
            'speciesRank': 'binomial names only', 'wikidataNamesShown': False,
            'vhoLinkRule': VHO_LINK_RULE, 'generatedColumnsSha256': generated_digest(rows)}
    if args.note:
        meta['note'] = args.note
    args.out.with_suffix('.meta.json').write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps({'rows': len(rows), 'poolTotalsBeforeCut': pool_totals}))


if __name__ == '__main__':
    main()
