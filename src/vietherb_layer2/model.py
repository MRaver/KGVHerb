"""Offline, content-addressed builder for layer-2 assertions with provenance.

See docs/KG_LAYER2_SCHEMA.md. An Assertion is source-independent; every source
that supports it contributes its own Evidence. Keys are SHA-256 of canonical
JSON with a version tag; a repeated key with a different payload is an error.
Nothing here touches layer 1: VHO classes are referenced by IRI and term key.
"""
import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

from rdflib import URIRef

from vietherb_ontology.pipeline import IntegrityError, canonical, digest, encode_term

ENTITY_KINDS = ('Taxon', 'Compound', 'Reference', 'VernacularName', 'ExternalId', 'VhoClass')
# type -> (subject kind, object kind, predicate)
ASSERTION_TYPES = {
    'FOUND_IN': ('Compound', 'Taxon', 'found_in'),
    'HAS_VERNACULAR_NAME': ('Taxon', 'VernacularName', 'has_vernacular_name'),
    'HAS_IDENTIFIER': ('Taxon', 'ExternalId', 'has_identifier'),
    'MAPPED_TO': ('Taxon', 'VhoClass', 'mapped_to'),
    'SAME_TAXON_AS': ('Taxon', 'Taxon', 'same_taxon_as'),
}
# Only plans built with `extended` hold these. They are kept apart because the snapshot
# imported on 2026-12-28 pins the counts of the kinds and types above, and its database has
# constraints for those only.
EXTENDED_KINDS = ('CompoundName', 'ChemicalClass')
EXTENDED_TYPES = {
    'HAS_COMPOUND_NAME': ('Compound', 'CompoundName', 'has_compound_name'),
    'HAS_CHEMICAL_CLASS': ('Compound', 'ChemicalClass', 'has_chemical_class'),
    'CLASS_MAPPED_TO': ('ChemicalClass', 'VhoClass', 'mapped_to'),
}
ALL_KINDS = ENTITY_KINDS + EXTENDED_KINDS
ALL_TYPES = {**ASSERTION_TYPES, **EXTENDED_TYPES}
CHEMICAL_LEVELS = ('pathway', 'superclass', 'class')      # of NPClassifier
EVIDENCE_TYPES = ('database-aggregation', 'knowledge-base', 'curated-dataset', 'reference-book',
                  'taxonomic-backbone', 'derived-mapping', 'model-prediction')
STATUSES = ('source-asserted', 'source-validated', 'heuristic-candidate', 'annotator-attested',
            'reviewed-accepted', 'reviewed-rejected')
TAXON_SCHEMES = ('wikidata', 'gbif', 'sciencedb', 'book')
INCHIKEY = re.compile(r'^[A-Z]{14}-[A-Z]{10}-[A-Z]$')
QID = re.compile(r'^Q[1-9][0-9]*$')
SHA256 = re.compile(r'^[0-9a-f]{64}$')


def _scalar_props(props):
    for k, v in props.items():
        if v is None or isinstance(v, (dict, set)) or (isinstance(v, float) and math.isnan(v)):
            raise IntegrityError(f'Property {k} must be a non-null scalar or list')
        if isinstance(v, list) and not all(isinstance(x, str) for x in v):
            raise IntegrityError(f'List property {k} must hold strings')


def _entity_id(kind, ident, props):
    if kind == 'Taxon':
        scheme, _, value = ident.partition(':')
        if scheme not in TAXON_SCHEMES or not value:
            raise IntegrityError('Taxon id must be <scheme>:<value> with a known scheme')
        if scheme == 'wikidata' and not QID.match(value):
            raise IntegrityError('Wikidata taxon id must be a QID')
    elif kind == 'Compound':
        if not INCHIKEY.match(ident):
            raise IntegrityError('Compound id must be a full InChIKey')
    elif kind == 'Reference':
        if not (ident.startswith('wikidata:') and QID.match(ident[9:])):
            raise IntegrityError('Reference id must be wikidata:<QID>')
    elif kind == 'VernacularName':
        text, lang = props.get('text'), props.get('lang')
        if not text or not lang or text != unicodedata.normalize('NFC', text).strip():
            raise IntegrityError('VernacularName needs NFC, trimmed text and a language')
        if ident != f'{lang}:{text}':
            raise IntegrityError('VernacularName id must be <lang>:<text>')
    elif kind == 'ExternalId':
        if ident != f"{props.get('scheme')}:{props.get('value')}" or not props.get('value'):
            raise IntegrityError('ExternalId id must be <scheme>:<value>')
    elif kind == 'VhoClass':
        if props.get('termKey') != encode_term(URIRef(ident))['key']:
            raise IntegrityError('VhoClass termKey must be the layer-1 key of its IRI')
    elif kind == 'CompoundName':
        if not ident or ident != props.get('text') or ident != unicodedata.normalize('NFC', ident).strip():
            raise IntegrityError('CompoundName id must be its NFC, trimmed text')
    elif kind == 'ChemicalClass':
        if (props.get('level') not in CHEMICAL_LEVELS or not props.get('name')
                or ident != f"npclassifier:{props['level']}:{props['name']}"):
            raise IntegrityError('ChemicalClass id must be npclassifier:<level>:<name>')
    else:
        raise IntegrityError('Unknown entity kind')


@dataclass(frozen=True)
class Plan:
    entities: tuple
    sources: tuple
    assertions: tuple
    evidences: tuple
    fingerprint: str

    def counts(self):
        out = {'entities': len(self.entities), 'sources': len(self.sources),
               'assertions': len(self.assertions), 'evidences': len(self.evidences)}
        for kind in ENTITY_KINDS:
            out[f'entity:{kind}'] = sum(e['kind'] == kind for e in self.entities)
        for t in ASSERTION_TYPES:
            out[f'assertion:{t}'] = sum(a['type'] == t for a in self.assertions)
        # Stored with a snapshot, so a plan without extended records must not change.
        out.update(Counter(f"entity:{e['kind']}" for e in self.entities
                           if e['kind'] in EXTENDED_KINDS))
        out.update(Counter(f"assertion:{a['type']}" for a in self.assertions
                           if a['type'] in EXTENDED_TYPES))
        for s in STATUSES:
            out[f'status:{s}'] = sum(e['status'] == s for e in self.evidences)
        return out


class Builder:
    def __init__(self):
        self._entities, self._sources, self._assertions, self._evidences = {}, {}, {}, {}
        self._slots = {}  # (assertion, source, locator) -> evidence key

    @staticmethod
    def _put(table, record):
        old = table.get(record['key'])
        if old is not None and canonical(old) != canonical(record):
            raise IntegrityError('Same key with a different payload')
        table[record['key']] = record
        return record['key']

    def entity(self, kind, ident, **props):
        _scalar_props(props)
        _entity_id(kind, ident, props)
        return self._put(self._entities, {'key': digest(['l2-entity-v1', kind, ident]),
                                          'kind': kind, 'id': ident, **props})

    def taxon(self, scheme, value, **props):
        return self.entity('Taxon', f'{scheme}:{value}', **props)

    def vernacular_name(self, text, lang):
        text = unicodedata.normalize('NFC', text).strip()
        return self.entity('VernacularName', f'{lang}:{text}', text=text, lang=lang)

    def vho_class(self, iri):
        return self.entity('VhoClass', iri, termKey=encode_term(URIRef(iri))['key'])

    def chemical_class(self, level, name):
        return self.entity('ChemicalClass', f'npclassifier:{level}:{name}', level=level, name=name)

    def ids(self, kind):
        """Ids of the entities of one kind added so far."""
        return {e['id'] for e in self._entities.values() if e['kind'] == kind}

    def source(self, artifact, version, license, manifest_sha256, citation=''):
        if not SHA256.match(manifest_sha256 or ''):
            raise IntegrityError('Source needs the SHA-256 of its manifest')
        record = {'key': digest(['l2-source-v1', artifact, manifest_sha256]),
                  'artifact': artifact, 'version': version, 'license': license,
                  'manifestSha256': manifest_sha256, 'citation': citation}
        return self._put(self._sources, record)

    def assertion(self, type_, subject_key, object_key, qualifiers=None):
        if type_ not in ALL_TYPES:
            raise IntegrityError('Unknown assertion type')
        s_kind, o_kind, predicate = ALL_TYPES[type_]
        s, o = self._entities.get(subject_key), self._entities.get(object_key)
        if s is None or o is None:
            raise IntegrityError('Assertion refers to an unknown entity')
        if s['kind'] != s_kind or o['kind'] != o_kind:
            raise IntegrityError('Assertion endpoints have the wrong kinds')
        if subject_key == object_key:
            raise IntegrityError('Assertion subject and object must differ')
        qualifiers = dict(qualifiers or {})
        _scalar_props(qualifiers)
        key = digest(['l2-assertion-v1', type_, subject_key, predicate, object_key, qualifiers])
        return self._put(self._assertions, {'key': key, 'type': type_, 'predicate': predicate,
                                            'subjectKey': subject_key, 'objectKey': object_key,
                                            'qualifiers': qualifiers})

    def evidence(self, assertion_key, source_key, locator, evidence_type, status, *,
                 method='', confidence=None, cites_key=None):
        if assertion_key not in self._assertions or source_key not in self._sources:
            raise IntegrityError('Evidence refers to an unknown assertion or source')
        if evidence_type not in EVIDENCE_TYPES or status not in STATUSES:
            raise IntegrityError('Evidence type or status outside the controlled vocabulary')
        if not locator:
            raise IntegrityError('Evidence needs a locator into its source')
        _scalar_props(locator)
        if confidence is not None and not (isinstance(confidence, float) and 0 <= confidence <= 1):
            raise IntegrityError('Confidence must be a float in [0, 1] or absent')
        if cites_key is not None and self._entities.get(cites_key, {}).get('kind') != 'Reference':
            raise IntegrityError('Evidence can only cite a Reference entity')
        record = {'assertionKey': assertion_key, 'sourceKey': source_key,
                  'locator': dict(locator), 'evidenceType': evidence_type, 'status': status,
                  'method': method, 'confidence': confidence, 'citesKey': cites_key}
        # The key covers the whole payload, so snapshots made with another method or
        # status hold different Evidence nodes instead of colliding. Within one plan
        # a source record may still say only one thing about an assertion.
        key = digest(['l2-evidence-v2', record])
        slot = canonical([assertion_key, source_key, locator])
        if self._slots.setdefault(slot, key) != key:
            raise IntegrityError('Same source record gives two different evidences')
        return self._put(self._evidences, {'key': key, **record})

    def build(self):
        supported = {e['assertionKey'] for e in self._evidences.values()}
        if set(self._assertions) - supported:
            raise IntegrityError('Every assertion needs at least one evidence')
        used = {a[k] for a in self._assertions.values() for k in ('subjectKey', 'objectKey')}
        used |= {e['citesKey'] for e in self._evidences.values() if e['citesKey']}
        if (set(self._entities) - used
                or set(self._sources) - {e['sourceKey'] for e in self._evidences.values()}):
            raise IntegrityError('Every entity and source must be reachable from an evidence')
        order = lambda table: tuple(table[k] for k in sorted(table))  # noqa: E731
        entities, sources = order(self._entities), order(self._sources)
        assertions, evidences = order(self._assertions), order(self._evidences)
        fingerprint = digest(['l2-plan-v1', [canonical(r) for r in
                                             (*entities, *sources, *assertions, *evidences)]])
        return Plan(entities, sources, assertions, evidences, fingerprint)


def rebuild(entities, sources, assertions, evidences):
    """Re-derive a Plan from plain records, re-checking every key and rule."""
    b = Builder()

    def same(key, record):
        if key != record['key']:
            raise IntegrityError('Record key does not match its content')
    for r in entities:
        same(b.entity(r['kind'], r['id'],
                      **{k: v for k, v in r.items() if k not in ('key', 'kind', 'id')}), r)
    for r in sources:
        same(b.source(r['artifact'], r['version'], r['license'], r['manifestSha256'],
                      r['citation']), r)
    for r in assertions:
        key = b.assertion(r['type'], r['subjectKey'], r['objectKey'], r['qualifiers'])
        same(key, r)
        if b._assertions[key] != r:
            raise IntegrityError('Assertion record altered')
    for r in evidences:
        same(b.evidence(r['assertionKey'], r['sourceKey'], r['locator'], r['evidenceType'],
                        r['status'], method=r['method'], confidence=r['confidence'],
                        cites_key=r['citesKey']), r)
    return b.build()


def verify_plan(plan):
    """Refuse a plan whose records no longer reproduce its fingerprint."""
    try:
        fresh = rebuild(plan.entities, plan.sources, plan.assertions, plan.evidences)
    except (KeyError, TypeError) as exc:
        raise IntegrityError('Malformed plan record') from exc
    if fresh != plan:
        raise IntegrityError('Plan content does not match its fingerprint')
    return plan


def subset(plan, per_type):
    """Up to per_type evidences of every assertion type, with all they refer to."""
    by_key = {a['key']: a for a in plan.assertions}
    taken, evidences = dict.fromkeys(ALL_TYPES, 0), []
    for e in plan.evidences:
        type_ = by_key[e['assertionKey']]['type']
        if taken[type_] < per_type:
            taken[type_] += 1
            evidences.append(e)
    a_keys = {e['assertionKey'] for e in evidences}
    assertions = [a for a in plan.assertions if a['key'] in a_keys]
    used = {a[k] for a in assertions for k in ('subjectKey', 'objectKey')}
    used |= {e['citesKey'] for e in evidences if e['citesKey']}
    s_keys = {e['sourceKey'] for e in evidences}
    return rebuild([e for e in plan.entities if e['key'] in used],
                   [s for s in plan.sources if s['key'] in s_keys], assertions, evidences)
