"""Turn verified source artifacts into layer-2 assertions with evidence.

Each adapter is a pure function over rows that the caller has already read from
a manifest-verified file; it adds records to a Builder for a given set of
taxa (the pilot) and returns counts of what it kept and skipped.
"""
import collections
import json
import re
import unicodedata
from pathlib import Path

from vietherb_ontology.pipeline import IntegrityError

from vietherb_enrichment.acquire import _hashes
from vietherb_enrichment.book_sheet import row_names
from vietherb_enrichment.vho_chemistry import CLASS_NAME_METHOD, class_key

from .model import CHEMICAL_LEVELS

ENTITY_PREFIX = 'http://www.wikidata.org/entity/'
LOTUS_FILE = '260413_frozen.csv.gz'
LOTUS_METADATA_FILE = '260413_frozen_metadata.csv.gz'
WIKIDATA_NAME_METHOD = 'wikidata_names.categorize v1: vietnameseCandidate'
BOOK_ENTRY_METHOD = 'book_sheet v1: annotator found the entry by scientific name'
_QID = re.compile(r'^Q[1-9][0-9]*$')


def _qid(uri):
    q = uri[len(ENTITY_PREFIX):] if uri.startswith(ENTITY_PREFIX) else uri
    if not _QID.match(q):
        raise IntegrityError('Not a Wikidata item identifier')
    return q


def source_from_manifest(builder, manifest_path, *, artifact=None):
    """Register an L2Source pinned to the exact bytes of a committed manifest."""
    path = Path(manifest_path)
    manifest = json.loads(path.read_text(encoding='utf-8'))
    artifact = artifact or manifest.get('artifact') or manifest['snapshot']
    version = str(manifest.get('version') or manifest.get('snapshot') or '')
    citation = f"doi:{manifest['doi']}" if manifest.get('doi') else manifest.get('endpoint', '')
    return builder.source(artifact, version, manifest['license'], _hashes(path)['sha256'],
                          citation)


def lotus_occurrences(builder, frozen_rows, organism_qids, source_key):
    """FOUND_IN (compound -> taxon) per frozen triplet; one Evidence per reference.

    Multiple DOI rows of one triplet collapse into one Evidence; the DOIs are
    kept on the Reference entity. manual_validation == 'Y' -> source-validated.
    """
    wanted = set(organism_qids)
    triplets = collections.OrderedDict()
    dois = collections.defaultdict(set)
    names = {}
    skipped = 0
    for row in frozen_rows:
        org = _qid(row['organism_wikidata'])
        if org not in wanted:
            skipped += 1
            continue
        ref = _qid(row['reference_wikidata'])
        key = (row['structure_inchikey'], org, ref)
        t = triplets.setdefault(key, {'validated': False})
        t['validated'] |= row.get('manual_validation') == 'Y'
        doi = (row.get('reference_doi') or '').strip()
        if doi and doi != 'NA':
            dois[ref].add(doi.lower())
        names.setdefault(org, row['organism_name'])
    for (inchikey, org, ref), t in triplets.items():
        compound = builder.entity('Compound', inchikey)
        taxon = builder.taxon('wikidata', org, scientificName=names[org])
        reference = builder.entity('Reference', f'wikidata:{ref}', doi=sorted(dois[ref]))
        assertion = builder.assertion('FOUND_IN', compound, taxon)
        builder.evidence(assertion, source_key,
                         {'file': LOTUS_FILE, 'structure_inchikey': inchikey,
                          'organism_wikidata': org, 'reference_wikidata': ref},
                         'database-aggregation',
                         'source-validated' if t['validated'] else 'source-asserted',
                         cites_key=reference)
    found = {org for _, org, _ in triplets}
    return {'triplets': len(triplets), 'rowsOutsidePilot': skipped,
            'validatedTriplets': sum(t['validated'] for t in triplets.values()),
            'pilotTaxaWithOccurrences': len(found),
            'pilotTaxaWithoutOccurrences': len(wanted - found)}


COMPOUND_NAME_FIELD = 'structure_nameTraditional'
CLASS_FIELDS = {level: f'structure_taxonomy_npclassifier_{n:02d}{level}'
                for n, level in enumerate(CHEMICAL_LEVELS, start=1)}
CLASS_METHOD = 'NPClassifier (neural network on the structure), as distributed by LOTUS'


def _given(value):
    return '' if value in (None, 'NA') else value.strip()


def lotus_metadata(metadata_rows, inchikeys, organism_qids):
    """What one pass over the LOTUS metadata says about the pilot:
    ({InChIKey: {field: value}}, {organism QID: every GBIF id}). The file repeats a compound
    in each of its records. A few records leave a field blank that others fill: the value
    is taken. Two different values are an error."""
    fields = (COMPOUND_NAME_FIELD, *CLASS_FIELDS.values())
    compounds, gbif_ids = {}, collections.defaultdict(set)
    for row in metadata_rows:
        key = row['structure_inchikey']
        if key in inchikeys:
            record = compounds.setdefault(key, dict.fromkeys(fields, ''))
            for f in fields:
                value = _given(row[f])
                if value and record[f] not in ('', value):
                    raise IntegrityError('LOTUS metadata disagree about a compound')
                record[f] = record[f] or value
        organism = _qid(row['organism_wikidata'])
        if organism in organism_qids and _given(row['organism_taxonomy_gbifid']):
            gbif_ids[organism].add(_given(row['organism_taxonomy_gbifid']))
    return compounds, dict(gbif_ids)


def lotus_compounds(builder, compounds, source_key, vho_classes):
    """HAS_COMPOUND_NAME, HAS_CHEMICAL_CLASS and CLASS_MAPPED_TO.

    The class comes from NPClassifier: a prediction from the structure, not something the
    cited paper says. All three levels are kept, and ' $ ' separates several classes of one
    level. `vho_classes` ({class_key: IRI}) links a class to the VHO class of the same name.
    """
    c, mapped = collections.Counter(), {}
    for inchikey, record in compounds.items():
        compound = builder.entity('Compound', inchikey)
        name = unicodedata.normalize('NFC', record[COMPOUND_NAME_FIELD]).strip()
        if name:
            a = builder.assertion('HAS_COMPOUND_NAME', compound,
                                  builder.entity('CompoundName', name, text=name))
            builder.evidence(a, source_key,
                             {'file': LOTUS_METADATA_FILE, 'structure_inchikey': inchikey,
                              'field': COMPOUND_NAME_FIELD},
                             'database-aggregation', 'source-asserted')
        c['withName' if name else 'withoutName'] += 1
        reached = False
        for level, field in CLASS_FIELDS.items():
            for value in filter(None, record[field].split(' $ ')):
                chemical = builder.chemical_class(level, value)
                a = builder.assertion('HAS_CHEMICAL_CLASS', compound, chemical)
                builder.evidence(a, source_key,
                                 {'file': LOTUS_METADATA_FILE, 'structure_inchikey': inchikey,
                                  'field': field},
                                 'model-prediction', 'source-asserted', method=CLASS_METHOD)
                c[f'{level}Assertions'] += 1
                iri = vho_classes.get(class_key(value))
                if iri:
                    reached = True
                    mapped[level, value] = (chemical, iri)
        c['reachingVhoClass'] += reached
    for (level, value), (chemical, iri) in sorted(mapped.items()):
        a = builder.assertion('CLASS_MAPPED_TO', chemical, builder.vho_class(iri))
        builder.evidence(a, source_key, {'level': level, 'name': value, 'classKey': class_key(value)},
                         'derived-mapping', 'heuristic-candidate', method=CLASS_NAME_METHOD)
    return {**dict(sorted(c.items())), 'classesMapped': len(mapped),
            'vhoClassesReached': len({iri for _, iri in mapped.values()})}


def lotus_identifiers(builder, gbif_ids, organism_names, source_key):
    """HAS_IDENTIFIER for every GBIF id LOTUS gives an organism. gbif_taxa states the first
    one already; repeating it adds nothing, because record and assertion are the same."""
    for qid, values in sorted(gbif_ids.items()):
        taxon = builder.taxon('wikidata', qid, scientificName=organism_names[qid])
        for value in sorted(values):
            _gbif_identifier(builder, taxon, qid, value, source_key)
    return {'organisms': len(gbif_ids), 'identifiers': sum(map(len, gbif_ids.values())),
            'organismsWithSeveral': sum(len(v) > 1 for v in gbif_ids.values())}


def _gbif_identifier(builder, taxon, qid, value, source_key):
    ext = builder.entity('ExternalId', f'gbif:{value}', scheme='gbif', value=value)
    a = builder.assertion('HAS_IDENTIFIER', taxon, ext)
    builder.evidence(a, source_key,
                     {'file': LOTUS_METADATA_FILE, 'organism_wikidata': qid,
                      'field': 'organism_taxonomy_gbifid'},
                     'database-aggregation', 'source-asserted')


def wikidata_names(builder, tsv_rows, organism_qids, source_key, snapshot_id):
    """HAS_VERNACULAR_NAME from the derived name table; vietnameseCandidate only."""
    wanted = set(organism_qids)
    kept, skipped = 0, collections.Counter()
    for row in tsv_rows:
        if row['qid'] not in wanted:
            continue
        if row['category'] != 'vietnameseCandidate':
            skipped[row['category']] += 1
            continue
        taxon = builder.taxon('wikidata', row['qid'], scientificName=row['organism_name'])
        name = builder.vernacular_name(row['value'], 'vi')
        assertion = builder.assertion('HAS_VERNACULAR_NAME', taxon, name)
        builder.evidence(assertion, source_key,
                         {'snapshot': snapshot_id, 'qid': row['qid'], 'kind': row['kind'],
                          'value': row['value']},
                         'knowledge-base', 'heuristic-candidate', method=WIKIDATA_NAME_METHOD)
        kept += 1
    return {'kept': kept, 'skippedByCategory': dict(sorted(skipped.items()))}


def gbif_taxa(builder, tsv_rows, organism_qids, gbif_source, lotus_source, snapshot_id,
              backbone_version):
    """HAS_IDENTIFIER (LOTUS gbifid), SAME_TAXON_AS (-> backbone accepted usage) and
    MAPPED_TO (-> VHO species/genus/family class, see gbif_taxa.map_to_vho) from the
    derived GBIF table.

    gbif:<key> taxa carry no name: the API mixes canonical and authored names
    across synonym/accepted records, which would make one key's payload differ.
    """
    wanted = set(organism_qids)
    c = collections.Counter()
    for row in tsv_rows:
        if row['qid'] not in wanted:
            continue
        gbif_id = row['lotus_gbif_id']
        if not (gbif_id or row['vho_iri'] or row['resolution'] in ('agree', 'matchOnly')):
            # Nothing to state: creating the taxon here would leave it without evidence.
            c[f"needsReview:{row['resolution']}"] += 1
            c['mappedTo:none'] += 1
            continue
        taxon = builder.taxon('wikidata', row['qid'], scientificName=row['organism_name'])
        if gbif_id:
            _gbif_identifier(builder, taxon, row['qid'], gbif_id, lotus_source)
            c['hasIdentifier'] += 1
        if row['resolution'] in ('agree', 'matchOnly'):
            accepted = builder.taxon('gbif', row['resolved_key'])
            a = builder.assertion('SAME_TAXON_AS', taxon, accepted,
                                  {'backboneVersion': backbone_version})
            builder.evidence(a, gbif_source,
                             {'snapshot': snapshot_id, 'qid': row['qid'],
                              'lotusGbifId': gbif_id, 'lotusKeyStatus': row['lotus_key_status'],
                              'matchType': row['match_type']},
                             'taxonomic-backbone', 'source-asserted',
                             method=f"gbif_taxa.resolve v1: {row['resolution']}")
            c[f"sameTaxonAs:{row['resolution']}"] += 1
        else:
            c[f"needsReview:{row['resolution']}"] += 1
        if row['vho_iri']:
            vho = builder.vho_class(row['vho_iri'])
            a = builder.assertion('MAPPED_TO', taxon, vho, {'matchRank': row['vho_match_rank']})
            builder.evidence(a, gbif_source,
                             {'snapshot': snapshot_id, 'qid': row['qid'],
                              'gbifSpecies': row.get('gbif_species', ''),  # absent in older tables
                              'gbifGenus': row['gbif_genus'], 'gbifFamily': row['gbif_family']},
                             'derived-mapping', 'heuristic-candidate', method=row['vho_method'])
            c[f"mappedTo:{row['vho_match_rank']}"] += 1
        else:
            c['mappedTo:none'] += 1
    return dict(sorted(c.items()))


def book_citation(book):
    """'Authors (year). Title. Edition. Publisher. ISBN x' from a books.csv row."""
    parts = [f"{book['authors']} ({book['year']})", book['title'], book['edition'],
             book['publisher'], f"ISBN {book['isbn']}" if book['isbn'] else '']
    return '. '.join(p for p in parts if p)


def book_names(builder, pilot_rows, manifest, manifest_sha256):
    """Entries and Vietnamese names read in printed books, from a frozen sheet
    (book_sheet.load_frozen); one L2Source per book.

    The entry found in a book is a Taxon of its own, book:<bookId>/<QID> (schema
    rule 3: no silent merge). SAME_TAXON_AS carries the annotator's judgement that
    it is the LOTUS organism, and HAS_VERNACULAR_NAME hangs off the entry. The
    sheet has no column for the scientific name as printed, so none is claimed:
    the locator keeps the name that was looked up and the annotator's note.
    """
    books = {b['book_id']: b for b in manifest['books']}
    c = collections.Counter()
    for row in pilot_rows:
        lotus_taxon = builder.taxon('wikidata', row['qid'], scientificName=row['organism_name'])
        pages = dict(zip((b.strip() for b in row['book_id'].split(';')),
                         (p.strip() for p in row['page'].split(';'))))
        names = collections.defaultdict(list)
        for name, book_id, _ in row_names(row):
            names[book_id].append(name)
        c['taxa'] += 1
        for book_id, page in pages.items():
            if book_id not in books:
                raise IntegrityError('Annotation cites a book outside the frozen manifest')
            book = books[book_id]
            source = builder.source(f'book:{book_id}', book['edition'] or book['year'],
                                    manifest['license'], manifest_sha256, book_citation(book))
            entry = builder.taxon('book', f"{book_id}/{row['qid']}")
            locator = {'snapshot': manifest['snapshot'], 'row': f"{row['pool']}-{row['rank']}",
                       'qid': row['qid'], 'bookId': book_id, 'page': page}
            same = {**locator, 'lookedUpName': row['organism_name']}
            if row['annotator_note']:
                same['annotatorNote'] = row['annotator_note']
            builder.evidence(builder.assertion('SAME_TAXON_AS', entry, lotus_taxon), source, same,
                             'reference-book', 'annotator-attested', method=BOOK_ENTRY_METHOD)
            c['entries'] += 1
            c['entriesWithoutName'] += not names[book_id]
            for name in names[book_id]:
                assertion = builder.assertion('HAS_VERNACULAR_NAME', entry,
                                              builder.vernacular_name(name, 'vi'))
                builder.evidence(assertion, source, {**locator, 'value': name},
                                 'reference-book', 'annotator-attested')
                c['names'] += 1
    return {k: c[k] for k in ('taxa', 'entries', 'entriesWithoutName', 'names')}
