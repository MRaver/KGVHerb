import io
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from vietherb_enrichment import pilot_synonyms as ps
from vietherb_ontology.pipeline import IntegrityError

NCBI_XML = '''<?xml version="1.0" ?><TaxaSet>
<Taxon><TaxId>99</TaxId><ScientificName>Euphorbia hirta</ScientificName>
 <OtherNames><Synonym>Euphorbia pilulifera</Synonym><Synonym>Euphorbiaceae himalaya</Synonym>
  <GenbankCommonName>secret spurge</GenbankCommonName>
  <Name><ClassCDE>authority</ClassCDE><DispName>Euphorbia pilulifera L., 1753</DispName></Name>
  <Name><ClassCDE>authority</ClassCDE><DispName>Euphorbia hirta var. typica L.C.Wheeler</DispName></Name>
  <Name><ClassCDE>misspelling</ClassCDE><DispName>Euphorbia pillulifera</DispName></Name>
 </OtherNames><AkaTaxIds><TaxId>7</TaxId></AkaTaxIds>
 <LineageEx><Taxon><TaxId>1</TaxId><ScientificName>root</ScientificName></Taxon></LineageEx>
</Taxon></TaxaSet>'''


def taxon(rank, name, key='', species='', resolution='agree'):
    return {'pool': 'A', 'rank': str(rank), 'qid': f'Q{rank}', 'organism_name': name,
            'resolved_key': key, 'gbif_species': species, 'resolution': resolution}


def usage(name, author='', rank='SPECIES', status='SYNONYM', **extra):
    return {'canonicalName': name, 'authorship': author, 'rank': rank,
            'taxonomicStatus': status, **extra}


def page(*usages, end=True):
    return {'endOfRecords': end, 'results': list(usages)}


def rows(taxa, responses, ncbi=None, ids=None):
    return ps.analyze(taxa, ps.names_by_taxon(taxa, responses, ncbi or {}, ids or {}))


class GbifNameTests(unittest.TestCase):
    def test_one_request_per_accepted_key_and_none_for_review_cases(self):
        plan = ps.request_plan([taxon(1, 'Xus a', '20', 'Xus a'), taxon(2, 'Xus b', '3', 'Xus b'),
                                taxon(3, 'Xus c', '20', 'Xus a'),
                                taxon(4, 'Xus d', resolution='conflict')])
        self.assertEqual([name for name, _ in plan],
                         ['backbone-dataset.json', 'synonyms-3.json', 'synonyms-20.json'])
        self.assertEqual(plan[1][1], '/species/3/synonyms?limit=1000')

    def test_only_other_binomials_are_listed_with_their_authors(self):
        row, = rows([taxon(1, 'Euphorbia hirta', '9', 'Euphorbia hirta')], {'synonyms-9.json': page(
            usage('Euphorbia gemella', 'Lag.', vernacularName='secret'),
            usage('Euphorbia gemella', 'Pers.'), usage('Chamaesyce hirta', '(L.) Millsp.'),
            usage('Euphorbia capitata', 'Lam.', status='PROPARTE_SYNONYM'),
            usage('Euphorbia bancana', 'Miq.', origin='EX_AUTHOR_SYNONYM'),
            usage('Euphorbia hirta', 'L.'), usage('Euphorbia'), usage(None),
            usage('Euphorbia hirta typica', rank='VARIETY'))})
        self.assertEqual(row['other_names'], 'Chamaesyce hirta (L.) Millsp.; Euphorbia capitata '
                                             'Lam. p.p.; Euphorbia gemella Lag. / Pers.')
        self.assertNotIn('secret', str(row))

    def test_accepted_name_is_offered_when_the_sheet_uses_a_synonym(self):
        row, = rows([taxon(1, 'Chamomilla recutita', '9', 'Matricaria chamomilla')],
                    {'synonyms-9.json': page()})
        self.assertEqual(row['other_names'], 'Matricaria chamomilla')

    def test_unresolved_taxa_keep_their_row_with_a_note(self):
        row, = rows([taxon(1, 'Citrus grandis', resolution='conflict')], {})
        self.assertEqual((row['other_names'], bool(row['note'])), ('', True))

    def test_truncated_page_is_refused(self):
        with self.assertRaises(IntegrityError):
            rows([taxon(1, 'Xus a', '9', 'Xus a')], {'synonyms-9.json': page(end=False)})


class NcbiTests(unittest.TestCase):
    def test_ncbi_fills_the_gaps_of_gbif(self):
        ncbi = ps.parse_ncbi(NCBI_XML)
        self.assertEqual(ncbi.keys(), {'99', '7'})      # merged id, but not the lineage
        row, = rows([taxon(1, 'Euphorbia hirta', '9', 'Euphorbia hirta')],
                    {'synonyms-9.json': page(usage('Euphorbia gemella', 'Lag.'))}, ncbi,
                    {'Q1': ['7']})
        self.assertEqual(row['other_names'],
                         'Euphorbia gemella Lag.; Euphorbia pilulifera L., 1753 [NCBI]')
        self.assertNotIn('secret', str(row))

    def test_authors_of_varieties_are_not_authors_of_the_species(self):
        names = ps.ncbi_names(ET.fromstring(NCBI_XML).find('Taxon'))
        self.assertEqual(names, {'Euphorbia hirta': set(),
                                 'Euphorbia pilulifera': {'L., 1753'}})

    def test_ids_come_from_the_lotus_metadata(self):
        lotus = [{'organism_wikidata': f'http://www.wikidata.org/entity/{q}',
                  'organism_taxonomy_ncbiid': i}
                 for q, i in (('Q1', '20'), ('Q1', '3'), ('Q1', '20'), ('Q2', 'NA'), ('Q9', '5'))]
        self.assertEqual(ps.lotus_ncbi_ids(lotus, {'Q1', 'Q2'}), {'Q1': ['3', '20']})

    def test_snapshot_is_complete_immutable_and_checked(self):
        sent = []

        def opener(request, timeout):
            sent.append(request.data)
            return io.BytesIO(NCBI_XML.encode())
        with tempfile.TemporaryDirectory() as d:
            where = {'raw_root': Path(d), 'manifest_dir': Path(d), 'opener': opener}
            with self.assertRaises(IntegrityError):     # 8 is not in the answer
                ps.fetch_ncbi('ncbi-x', {'Q1': ['7', '8']}, **where)
            manifest = ps.fetch_ncbi('ncbi-x', {'Q1': ['99', '7']}, **where)
            self.assertIn(b'id=7%2C99', sent[-1])
            self.assertEqual(json.loads((Path(d) / 'ncbi-x.json').read_text('utf-8')), manifest)
            self.assertEqual(ps.load_ncbi(manifest, Path(d)).keys(), {'99', '7'})
            with self.assertRaises(IntegrityError):
                ps.fetch_ncbi('ncbi-x', {'Q1': ['7']}, **where)
            (Path(d) / 'ncbi-x' / manifest['response']['file']).write_bytes(b'<TaxaSet/>')
            with self.assertRaises(IntegrityError):
                ps.load_ncbi(manifest, Path(d))


class RelatedRowTests(unittest.TestCase):
    def test_shared_names_are_flagged_on_both_rows(self):
        taxa = [taxon(1, 'Euphorbia fischeriana', '9', 'Euphorbia fischeriana'),
                taxon(2, 'Euphorbia lathyris', '8', 'Euphorbia lathyris'),
                taxon(3, 'Euphorbia hirta', '7', 'Euphorbia hirta')]
        out = rows(taxa, {'synonyms-9.json': page(usage('Euphorbia lathyris', 'Georgi')),
                          'synonyms-8.json': page(), 'synonyms-7.json': page()})
        self.assertEqual([r['related_rows'] for r in out],
                         ['A-2 Euphorbia lathyris', 'A-1 Euphorbia fischeriana', ''])
        self.assertEqual(out[0]['other_names'], 'Euphorbia lathyris Georgi')

    def test_rows_of_one_accepted_species_are_related(self):
        out = rows([taxon(1, 'Xus a', '9', 'Xus c'), taxon(2, 'Xus b', '9', 'Xus c')],
                   {'synonyms-9.json': page()})
        self.assertEqual([r['related_rows'] for r in out], ['A-2 Xus b', 'A-1 Xus a'])


if __name__ == '__main__':
    unittest.main()
