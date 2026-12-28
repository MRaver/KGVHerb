import json
import tempfile
import unittest
from pathlib import Path

from vietherb_layer2 import adapters
from vietherb_layer2.model import Builder
from vietherb_ontology.pipeline import IntegrityError, digest

SHA = 'a' * 64
IK1 = 'AAAAAAAAAAAAAA-BBBBBBBBBB-N'
IK2 = 'CCCCCCCCCCCCCC-DDDDDDDDDD-N'
E = 'http://www.wikidata.org/entity/'
VHO = 'http://www.semanticweb.org/metruoi/ontologies/2017/2/VHO#euphorbia'


def frozen(ik, org, ref, doi='', mv='NA', name='Ricinus communis'):
    return {'structure_inchikey': ik, 'organism_wikidata': E + org,
            'reference_wikidata': E + ref, 'reference_doi': doi, 'manual_validation': mv,
            'organism_name': name}


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.b = Builder()
        self.src = self.b.source('lotus-frozen-260413', '260413', 'CC-BY-4.0', SHA)

    def test_keys_are_content_addressed_and_source_independent(self):
        t = self.b.taxon('wikidata', 'Q1', scientificName='Ricinus communis')
        c = self.b.entity('Compound', IK1)
        a1 = self.b.assertion('FOUND_IN', c, t)
        other = self.b.source('other', 'v1', 'CC0-1.0', 'b' * 64)
        self.b.evidence(a1, self.src, {'row': 1}, 'database-aggregation', 'source-asserted')
        self.b.evidence(a1, other, {'row': 9}, 'knowledge-base', 'source-asserted')
        plan = self.b.build()
        self.assertEqual(len(plan.assertions), 1)
        self.assertEqual(len(plan.evidences), 2)  # corroboration = several evidences
        self.assertEqual(t, digest(['l2-entity-v1', 'Taxon', 'wikidata:Q1']))

    def test_conflicting_payload_for_same_key_is_rejected(self):
        self.b.taxon('wikidata', 'Q1', scientificName='Ricinus communis')
        with self.assertRaises(IntegrityError):
            self.b.taxon('wikidata', 'Q1', scientificName='Ricinus sp.')

    def test_identifier_and_vocabulary_validation(self):
        bad = [lambda: self.b.entity('Compound', 'not-an-inchikey'),
               lambda: self.b.taxon('ncbi', '123'),
               lambda: self.b.taxon('wikidata', 'P31'),
               lambda: self.b.entity('Reference', 'doi:10.1/x'),
               lambda: self.b.entity('Unknown', 'x'),
               lambda: self.b.entity('CompoundName', 'Rutin', text='rutin'),
               lambda: self.b.entity('CompoundName', ' Rutin', text=' Rutin'),
               lambda: self.b.chemical_class('kingdom', 'Flavonoids'),
               lambda: self.b.entity('ChemicalClass', 'Flavonoids', level='class', name='Flavonoids'),
               lambda: self.b.entity('VhoClass', VHO, termKey='0' * 64),
               lambda: self.b.source('x', 'v', 'CC0', 'short'),
               lambda: self.b.taxon('wikidata', 'Q1', scientificName=None)]
        for call in bad:
            with self.assertRaises(IntegrityError):
                call()

    def test_assertion_kinds_and_evidence_rules(self):
        t = self.b.taxon('wikidata', 'Q1', scientificName='Ricinus communis')
        c = self.b.entity('Compound', IK1)
        with self.assertRaises(IntegrityError):
            self.b.assertion('FOUND_IN', t, c)  # reversed endpoints
        with self.assertRaises(IntegrityError):
            self.b.assertion('TREATS', c, t)  # no clinical assertion types
        a = self.b.assertion('FOUND_IN', c, t)
        for kwargs in ({'evidence_type': 'clinical-trial', 'status': 'source-asserted'},
                       {'evidence_type': 'database-aggregation', 'status': 'proven'}):
            with self.assertRaises(IntegrityError):
                self.b.evidence(a, self.src, {'row': 1}, **kwargs)
        with self.assertRaises(IntegrityError):
            self.b.evidence(a, self.src, {}, 'database-aggregation', 'source-asserted')
        with self.assertRaises(IntegrityError):
            self.b.evidence(a, self.src, {'row': 1}, 'database-aggregation', 'source-asserted',
                            confidence=1.5)
        with self.assertRaises(IntegrityError):
            self.b.evidence(a, self.src, {'row': 1}, 'database-aggregation', 'source-asserted',
                            cites_key=t)

    def test_evidence_key_covers_the_payload_and_one_record_says_one_thing(self):
        def evidence(b, method):
            s = b.source('lotus', 'v', 'CC-BY-4.0', SHA)
            a = b.assertion('FOUND_IN', b.entity('Compound', IK1), b.taxon('wikidata', 'Q1'))
            return b.evidence(a, s, {'row': 1}, 'derived-mapping', 'source-asserted', method=method)
        self.assertNotEqual(evidence(Builder(), 'm1'), evidence(Builder(), 'm2'))
        b = Builder()
        self.assertEqual(evidence(b, 'm1'), evidence(b, 'm1'))
        with self.assertRaises(IntegrityError):
            evidence(b, 'm2')

    def test_unreachable_entity_blocks_build(self):
        a = self.b.assertion('FOUND_IN', self.b.entity('Compound', IK1),
                             self.b.taxon('wikidata', 'Q1'))
        self.b.evidence(a, self.src, {'row': 1}, 'database-aggregation', 'source-asserted')
        self.b.build()
        self.b.entity('Compound', IK2)
        with self.assertRaises(IntegrityError):
            self.b.build()

    def test_unsupported_assertion_blocks_build(self):
        t = self.b.taxon('wikidata', 'Q1', scientificName='Ricinus communis')
        self.b.assertion('FOUND_IN', self.b.entity('Compound', IK1), t)
        with self.assertRaises(IntegrityError):
            self.b.build()

    def test_vho_class_uses_layer1_term_key_and_names_are_nfc(self):
        from rdflib import URIRef
        from vietherb_ontology.pipeline import encode_term
        k = self.b.vho_class(VHO)
        n = self.b.vernacular_name('  Tha' + chr(0x302) + chr(0x300) + 'u d' + chr(0x1ea7) + 'u ', 'vi')  # NFD input
        plan_entities = {e['key']: e for e in self.b._entities.values()}
        self.assertEqual(plan_entities[k]['termKey'], encode_term(URIRef(VHO))['key'])
        self.assertEqual(plan_entities[n]['text'], 'Th' + chr(0x1ea7) + 'u d' + chr(0x1ea7) + 'u')
        self.assertEqual(plan_entities[n]['id'], 'vi:' + plan_entities[n]['text'])

    def test_fingerprint_is_order_independent(self):
        def build(order):
            b = Builder()
            s = b.source('lotus', 'v', 'CC-BY-4.0', SHA)
            for ik in order:
                c = b.entity('Compound', ik)
                t = b.taxon('wikidata', 'Q1', scientificName='R')
                b.evidence(b.assertion('FOUND_IN', c, t), s, {'ik': ik},
                           'database-aggregation', 'source-asserted')
            return b.build().fingerprint
        self.assertEqual(build([IK1, IK2]), build([IK2, IK1]))


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.b = Builder()
        self.src = self.b.source('lotus-frozen-260413', '260413', 'CC-BY-4.0', SHA)

    def test_lotus_triplets_dois_and_validation(self):
        rows = [frozen(IK1, 'Q1', 'Q100', '10.1/A'), frozen(IK1, 'Q1', 'Q100', '10.1/b'),
                frozen(IK1, 'Q1', 'Q101', mv='Y'), frozen(IK2, 'Q1', 'Q100'),
                frozen(IK2, 'Q9', 'Q100', name='Other plant')]
        stats = adapters.lotus_occurrences(self.b, rows, {'Q1', 'Q2'}, self.src)
        plan = self.b.build()
        self.assertEqual(stats, {'triplets': 3, 'rowsOutsidePilot': 1, 'validatedTriplets': 1,
                                 'pilotTaxaWithOccurrences': 1,
                                 'pilotTaxaWithoutOccurrences': 1})
        self.assertEqual(len(plan.assertions), 2)  # (IK1,Q1) and (IK2,Q1)
        self.assertEqual(len(plan.evidences), 3)  # one per reference
        ref = next(e for e in plan.entities if e['id'] == 'wikidata:Q100')
        self.assertEqual(ref['doi'], ['10.1/a', '10.1/b'])
        statuses = sorted(e['status'] for e in plan.evidences)
        self.assertEqual(statuses, ['source-asserted', 'source-asserted', 'source-validated'])
        self.assertTrue(all(e['citesKey'] for e in plan.evidences))

    def compound_row(self, key=IK1, name='Quercetin', levels=('NA', 'NA', 'NA'), org='Q1',
                     gbif='NA'):
        return {'structure_inchikey': key, adapters.COMPOUND_NAME_FIELD: name,
                **dict(zip(adapters.CLASS_FIELDS.values(), levels)),
                'organism_wikidata': E + org, 'organism_taxonomy_gbifid': gbif}

    def test_metadata_is_read_once_and_must_agree(self):
        self.assertEqual(adapters.CLASS_FIELDS['superclass'],
                         'structure_taxonomy_npclassifier_02superclass')
        rows = [self.compound_row(gbif='11'), self.compound_row(gbif='12'),
                self.compound_row(key=IK2, org='Q9', gbif='13')]
        compounds, gbif_ids = adapters.lotus_metadata(rows, {IK1}, {'Q1', 'Q2'})
        self.assertEqual(set(compounds), {IK1})
        self.assertEqual(compounds[IK1][adapters.CLASS_FIELDS['class']], '')
        self.assertEqual(gbif_ids, {'Q1': {'11', '12'}})
        filled = self.compound_row(name='NA', levels=('Terpenoids', 'NA', 'NA'))
        for order in ([rows[0], filled], [filled, rows[0]]):
            merged = adapters.lotus_metadata(order, {IK1}, set())[0][IK1]
            self.assertEqual((merged[adapters.COMPOUND_NAME_FIELD],
                              merged[adapters.CLASS_FIELDS['pathway']]), ('Quercetin', 'Terpenoids'))
        with self.assertRaises(IntegrityError):
            adapters.lotus_metadata([rows[0], self.compound_row(name='Rutin')], {IK1}, {'Q1'})

    def test_compound_names_classes_and_the_vho_class_of_the_same_name(self):
        rows = [self.compound_row(levels=('Shikimates $ Polyketides', 'Phenylpropanoids (C6-C3)',
                                          'Cinnamic acids')),
                self.compound_row(key=IK2, name='NA')]
        compounds, _ = adapters.lotus_metadata(rows, {IK1, IK2}, set())
        a = self.b.assertion('FOUND_IN', self.b.entity('Compound', IK2), self.b.taxon('wikidata', 'Q1'))
        self.b.evidence(a, self.src, {'row': 1}, 'database-aggregation', 'source-asserted')
        core = self.b.build().counts()
        self.assertFalse([k for k in core if 'Compound' in k and k != 'entity:Compound'])
        stats = adapters.lotus_compounds(self.b, compounds, self.src, {'phenylpropanoids': VHO})
        plan = self.b.build()
        self.assertEqual(stats, {'withName': 1, 'withoutName': 1, 'pathwayAssertions': 2,
                                 'superclassAssertions': 1, 'classAssertions': 1,
                                 'reachingVhoClass': 1, 'classesMapped': 1, 'vhoClassesReached': 1})
        counts = plan.counts()
        self.assertEqual((counts['entity:CompoundName'], counts['entity:ChemicalClass'],
                          counts['assertion:CLASS_MAPPED_TO']), (1, 4, 1))
        self.assertEqual({k: counts[k] for k in core if k.startswith('assertion:')},
                         {k: v for k, v in core.items() if k.startswith('assertion:')})
        predicted = [e for e in plan.evidences if e['evidenceType'] == 'model-prediction']
        self.assertEqual((len(predicted), {e['method'] for e in predicted}),
                         (4, {adapters.CLASS_METHOD}))

    def test_every_gbif_id_is_kept_and_a_known_one_adds_nothing(self):
        names = {'Q1': 'Euphorbia lathyris'}
        adapters.lotus_identifiers(self.b, {'Q1': {'11'}}, names, self.src)
        first = self.b.build()
        stats = adapters.lotus_identifiers(self.b, {'Q1': {'11', '12'}}, names, self.src)
        plan = self.b.build()
        self.assertEqual(stats, {'organisms': 1, 'identifiers': 2, 'organismsWithSeveral': 1})
        self.assertEqual((len(first.evidences), len(plan.evidences)), (1, 2))
        self.assertTrue(set(e['key'] for e in first.evidences) < set(e['key'] for e in plan.evidences))

    def test_wikidata_names_keep_only_vietnamese_candidates(self):
        self.b = Builder()  # without the unused LOTUS source
        wd = self.b.source('wikidata-vi-names-20261214', 's', 'CC0-1.0', 'c' * 64)
        rows = [{'qid': 'Q1', 'organism_name': 'Ricinus communis', 'family': 'Euphorbiaceae',
                 'kind': 'label@vi', 'value': 'Thầu dầu', 'category': 'vietnameseCandidate'},
                {'qid': 'Q1', 'organism_name': 'Ricinus communis', 'family': 'Euphorbiaceae',
                 'kind': 'viwiki', 'value': 'Thầu dầu', 'category': 'vietnameseCandidate'},
                {'qid': 'Q1', 'organism_name': 'Ricinus communis', 'family': 'Euphorbiaceae',
                 'kind': 'altLabel@vi', 'value': 'ricininae', 'category': 'asciiReview'},
                {'qid': 'Q7', 'organism_name': 'X y', 'family': 'F',
                 'kind': 'label@vi', 'value': 'Tên khác', 'category': 'vietnameseCandidate'}]
        stats = adapters.wikidata_names(self.b, rows, {'Q1'}, wd, 'wikidata-vi-names-20261214')
        plan = self.b.build()
        self.assertEqual(stats, {'kept': 2, 'skippedByCategory': {'asciiReview': 1}})
        self.assertEqual(len(plan.assertions), 1)  # same name from label and sitelink
        self.assertEqual(len(plan.evidences), 2)
        self.assertTrue(all(e['status'] == 'heuristic-candidate' for e in plan.evidences))

    def test_source_from_manifest_pins_manifest_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp, 'm.json')
            p.write_text(json.dumps({'artifact': 'lotus-frozen-260413', 'version': '260413',
                                     'license': 'CC-BY-4.0', 'doi': '10.5281/zenodo.19360665'}),
                         encoding='utf-8')
            b = Builder()
            key = adapters.source_from_manifest(b, p)
            src = b._sources[key]
            self.assertEqual(src['citation'], 'doi:10.5281/zenodo.19360665')
            p.write_text(p.read_text(encoding='utf-8') + ' ', encoding='utf-8')
            self.assertNotEqual(adapters.source_from_manifest(Builder(), p), key)


    def test_gbif_identifiers_synonyms_and_vho_mapping(self):
        gb = self.b.source('gbif-pilot-20261214', 's', 'CC-BY-4.0', 'd' * 64)
        base = {'organism_name': 'X', 'gbif_genus': '', 'gbif_family': '', 'vho_iri': '',
                'vho_match_rank': '', 'vho_method': ''}
        rows = [dict(base, qid='Q1', organism_name='Euphorbia hirta', lotus_gbif_id='3068937',
                     resolution='agree', resolved_key='3068937', lotus_key_status='ACCEPTED',
                     match_type='EXACT', vho_iri=VHO,
                     vho_match_rank='species', vho_method='exact', gbif_species='Euphorbia hirta',
                     gbif_genus='Euphorbia', gbif_family='Euphorbiaceae'),
                dict(base, qid='Q2', organism_name='Eichhornia crassipes', lotus_gbif_id='2765940',
                     resolution='agree', resolved_key='2765942', lotus_key_status='SYNONYM',
                     match_type='EXACT'),
                dict(base, qid='Q3', organism_name='Pontederia crassipes', lotus_gbif_id='2765942',
                     resolution='agree', resolved_key='2765942', lotus_key_status='ACCEPTED',
                     match_type='EXACT'),
                dict(base, qid='Q4', organism_name='No key', lotus_gbif_id='', resolved_key='',
                     resolution='unresolved', lotus_key_status='NO_LOTUS_GBIF_ID',
                     match_type='NONE')]
        stats = adapters.gbif_taxa(self.b, rows, {'Q1', 'Q2', 'Q3', 'Q4'}, gb, self.src,
                                   'gbif-pilot-20261214', '2023-08-28')
        plan = self.b.build()
        self.assertEqual(stats, {'hasIdentifier': 3, 'mappedTo:species': 1, 'mappedTo:none': 3,
                                 'needsReview:unresolved': 1, 'sameTaxonAs:agree': 3})
        same = [a for a in plan.assertions if a['type'] == 'SAME_TAXON_AS']
        self.assertEqual(len({a['objectKey'] for a in same}), 2)  # Q2 and Q3 share one
        mapped = next(e for e in plan.evidences if e['evidenceType'] == 'derived-mapping')
        self.assertEqual(mapped['status'], 'heuristic-candidate')
        self.assertEqual(mapped['locator']['gbifSpecies'], 'Euphorbia hirta')
        rel = next(a for a in plan.assertions if a['type'] == 'MAPPED_TO')
        self.assertEqual(rel['qualifiers'], {'matchRank': 'species'})

if __name__ == '__main__':
    unittest.main()
