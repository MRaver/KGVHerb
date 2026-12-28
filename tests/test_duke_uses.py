import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from vietherb_enrichment import duke_uses as du
from vietherb_enrichment.acquire import _hashes
from vietherb_ontology.pipeline import IntegrityError

REFERENCES = [
    {'REFERENCE': 'Burkill, 1966', 'LONGREF': 'Burkill, I. H. 1966. A Dictionary.'},
    {'REFERENCE': 'NAS', 'LONGREF': 'Lost Crops of the Incas.'},
    {'REFERENCE': 'WOI', 'LONGREF': 'ANON. 1948-1976. The Wealth of India.'},
    {'REFERENCE': 'Two', 'LONGREF': 'One work.'},
    {'REFERENCE': 'T.wo', 'LONGREF': 'Another work.'},
]


def record(taxon, use, ref='Burkill,1966', country='Malaya', ethno='1'):
    return {'TAXON': taxon, 'ACTIVITY': use, 'REFERENCE': ref, 'COUNTRY': country, 'ETHNO': ethno}


def taxon(pool, rank, qid, name, key):
    return {'pool': pool, 'rank': rank, 'qid': qid, 'organism_name': name, 'resolved_key': key}


class NameTests(unittest.TestCase):
    def test_species_name(self):
        self.assertEqual(du.species_name('Euphorbia hirta L.'), 'euphorbia hirta')
        self.assertEqual(du.species_name('Rosa x centifolia'), 'rosa centifolia')
        self.assertEqual(du.species_name('Citrus × aurantium L.'), 'citrus aurantium')
        for not_a_species in ('', None, 'Euphorbia', 'Euphorbia sp.', 'Euphorbia spp', 'Euphorbia L.'):
            self.assertEqual(du.species_name(not_a_species), '')

    def test_synonym_table_must_cover_the_same_taxa(self):
        taxa = [taxon('A', '1', 'Q1', 'Croton draco', '10')]
        rows = [{'qid': 'Q1', 'other_names': 'Croton draco Schltdl.; Oxydectes draco (Schltdl.) Kuntze'}]
        self.assertEqual(du.names_by_row(taxa, rows), {'Q1': ('croton draco', {'oxydectes draco'})})
        with self.assertRaises(IntegrityError):
            du.names_by_row(taxa, [{'qid': 'Q2', 'other_names': ''}])

    def test_species_with_name_ignores_doubtful_and_other_ranks(self):
        usage = {'kingdom': 'Plantae', 'rank': 'SPECIES', 'taxonomicStatus': 'SYNONYM', 'speciesKey': 7}
        response = {'endOfRecords': True, 'results': [
            usage, {**usage, 'speciesKey': 8, 'taxonomicStatus': 'DOUBTFUL'},
            {**usage, 'speciesKey': 9, 'rank': 'VARIETY'}, {**usage, 'speciesKey': 10, 'kingdom': 'Fungi'},
            {k: v for k, v in usage.items() if k != 'speciesKey'}]}
        self.assertEqual(du.species_with_name(response), {'7'})
        with self.assertRaises(IntegrityError):
            du.species_with_name({**response, 'endOfRecords': False})

    def test_synonym_basis(self):
        self.assertEqual(du.synonym_basis('7', {'7'}), 'synonym')
        self.assertEqual(du.synonym_basis('7', {'7', '8'}), 'sharedName')
        self.assertEqual(du.synonym_basis('7', {'8'}), 'sharedName')
        self.assertEqual(du.synonym_basis('', {'8'}), 'unchecked')
        self.assertEqual(du.synonym_basis('7', set()), 'unchecked')


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.index = du.reference_index(REFERENCES)

    def test_punctuation_may_differ_but_not_the_case(self):
        self.assertEqual(du.resolve_reference('Burkill,1966', self.index),
                         ('listed', 'Burkill, I. H. 1966. A Dictionary.'))
        self.assertEqual(du.resolve_reference('Nas', self.index), ('unresolved', ''))

    def test_code_shared_by_two_works_stays_unresolved(self):
        self.assertEqual(du.resolve_reference('Two', self.index), ('unresolved', ''))

    def test_volume_codes(self):
        self.assertEqual(du.resolve_reference('Woi.10', self.index),
                         ('woiVolume', 'ANON. 1948-1976. The Wealth of India. Volume 10.'))
        self.assertEqual(du.resolve_reference('Eb24: 255', self.index),
                         ('economicBotany', 'Economic Botany 24, page 255.'))
        for code in ('Woi.12', 'Woi.Syria', 'Eb24:', 'Eb23: Xyz'):
            self.assertEqual(du.resolve_reference(code, self.index)[0], 'unresolved')
        self.assertEqual(du.resolve_reference(' ', self.index), ('empty', ''))

    def test_region_kind(self):
        self.assertEqual([du.region_kind(x) for x in ('China', 'German', 'Elsewhere', '')],
                         ['place', 'language', 'unspecified', 'unspecified'])


class MatchTests(unittest.TestCase):
    def setUp(self):
        self.taxa = [taxon('A', '1', 'Q1', 'Mallotus nudiflorus', '10'),
                     taxon('B', '40', 'Q2', 'Piper retrofractum', '20')]
        self.names = du.names_by_row(self.taxa, [
            {'qid': 'Q1', 'other_names': 'Trewia nudiflora L.'},
            {'qid': 'Q2', 'other_names': 'Piper longum L. [NCBI]; Piper chaba Hunter'}])
        self.recorded = du.by_species([
            record('Trewia nudiflora', 'Bile', ethno='1'),
            record('Mallotus nudiflorus', 'Bile', ref='Eb24: 255', country='India', ethno='2'),
            record('Piper longum', 'Cough', ref='Nas', country='German', ethno='3'),
            record('Piper sp.', 'Cough', ethno='4')])
        self.keys = {'trewia nudiflora': {'10'}, 'piper longum': {'20', '21'}}
        self.lines = du.match(self.taxa, self.names, self.recorded, self.keys,
                              du.reference_index(REFERENCES))

    def test_only_recorded_synonyms_need_a_check(self):
        self.assertEqual(du.synonyms_to_check(self.names, self.recorded),
                         ['piper longum', 'trewia nudiflora'])
        plan = du.request_plan(['piper longum'])
        self.assertEqual(plan[1][0], 'name-piper-longum.json')
        self.assertTrue(plan[1][1].endswith('&name=Piper%20longum'))

    def test_lines_say_what_the_match_rests_on(self):
        self.assertEqual([(x['row'], x['duke_taxon'], x['name_basis'], x['ethno_id']) for x in self.lines],
                         [('A-1', 'Mallotus nudiflorus', 'sheetName', 2),
                          ('A-1', 'Trewia nudiflora', 'synonym', 1),
                          ('B-40', 'Piper longum', 'sharedName', 3)])

    def test_summary(self):
        s = du.summarize(self.lines, self.taxa)
        self.assertEqual(s['sheetNameOnly'], {'taxa': 1, 'taxaWith5Uses': 0, 'records': 1, 'pairs': 1,
                                              'pairsWith2References': 0})
        self.assertEqual(s['withUnsharedSynonyms'], {'taxa': 1, 'taxaWith5Uses': 0, 'records': 2,
                                                     'pairs': 1, 'pairsWith2References': 1})
        self.assertEqual(s['withEveryName']['taxa'], 2)
        self.assertEqual(s['recordsByNameBasis'],
                         {'sheetName': 1, 'synonym': 1, 'sharedName': 1, 'unchecked': 0})
        self.assertEqual(s['recordsByReferenceStatus'], {'economicBotany': 1, 'listed': 1})
        self.assertEqual(du.summarize(self.lines, self.taxa[:1])['withEveryName']['taxa'], 1)


class SourceTests(unittest.TestCase):
    def test_archive_is_checked_before_it_is_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with zipfile.ZipFile(root / 'tables.zip', 'w') as z:
                z.writestr('ETHNOBOT.csv', 'ETHNO,TAXON\n1,Croton draco\n')
                z.writestr('REFERENCES.csv', 'REFERENCE,LONGREF\nX,Y\n')
            manifest = root / 'm.json'
            entry = {'name': 'tables.zip', 'rawPath': 'tables.zip', **_hashes(root / 'tables.zip')}
            manifest.write_text(json.dumps({'files': [entry]}), encoding='utf-8')
            records, references = du.read_source(manifest, root)
            self.assertEqual((records[0]['TAXON'], references[0]['LONGREF']), ('Croton draco', 'Y'))
            (root / 'tables.zip').write_bytes(b'changed')
            with self.assertRaises(IntegrityError):
                du.read_source(manifest, root)


if __name__ == '__main__':
    unittest.main()
