import csv
import gzip
import io
import tempfile
import unittest
from pathlib import Path

from rdflib import Graph, RDFS, URIRef

from vietherb_enrichment import lotus_profile as lp
from vietherb_enrichment.vho_taxa import PLANT_ROOT, VHO_NS, plant_taxa, rank_heuristic
from vietherb_ontology.pipeline import IntegrityError

HEADER = ['structure_inchikey', 'organism_wikidata', 'reference_wikidata', 'organism_name',
          'manual_validation', 'organism_taxonomy_02kingdom', *lp.FILL_COLUMNS]


def row(ik, org, ref, family='Euphorbiaceae', genus='Euphorbia', species='Euphorbia hirta',
        doi='10.1/x', validation='NA'):
    return {'structure_inchikey': ik, 'organism_wikidata': org, 'reference_wikidata': ref,
            'organism_name': species, 'manual_validation': validation,
            'organism_taxonomy_02kingdom': 'Archaeplastida', 'reference_doi': doi,
            'structure_nameTraditional': 'name', 'organism_taxonomy_gbifid': '1',
            'organism_taxonomy_ncbiid': '', 'organism_taxonomy_06family': family,
            'organism_taxonomy_08genus': genus, 'organism_taxonomy_09species': species}


ROWS = [row('A', 'Q1', 'R1'), row('A', 'Q1', 'R1', doi='10.1/y'),  # same triplet, 2 DOIs
        row('B', 'Q1', 'R2'), row('C', 'Q2', 'R3', genus='Acalypha', species='Acalypha indica'),
        row('D', 'Q3', 'R4', family='Annonaceae', genus='Annona', species='Annona muricata',
            doi='NA', validation='Y')]
TAXA = [{'iri': 'x', 'local': n, 'rankHeuristic': rank_heuristic(n),
         'matchName': n.replace('_', ' ').lower()}
        for n in ('euphorbiaceae', 'rosaceae', 'acalypha', 'adelia', 'euphorbia_hirta')]


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.result = lp.profile(iter(ROWS), TAXA, top_n=5)

    def test_counts_rows_and_unique_triplets(self):
        self.assertEqual(self.result['rows'], 5)
        self.assertEqual(self.result['uniqueTriplets'], 4)
        self.assertEqual(self.result['rowsBeyondUniqueTriplets'], 1)

    def test_na_counts_as_missing(self):
        self.assertEqual(self.result['fillCounts']['reference_doi'], 4)
        self.assertEqual(self.result['fillCounts']['organism_taxonomy_ncbiid'], 0)
        self.assertEqual(self.result['manualValidation'], {'NA': 4, 'Y': 1})

    def test_focus_family_and_species_ranking(self):
        f = self.result['focusFamily']
        self.assertEqual((f['rows'], f['organisms'], f['structures'], f['references'], f['species']),
                         (4, 2, 3, 3, 2))
        top = self.result['focusTopSpeciesByReferences']
        self.assertEqual([t['species'] for t in top], ['Euphorbia hirta', 'Acalypha indica'])
        self.assertEqual((top[0]['references'], top[0]['structures']), (2, 2))

    def test_vho_overlap_is_name_level_by_rank(self):
        o = self.result['vhoOverlap']
        self.assertEqual((o['family']['vhoNames'], o['family']['matchedInLotus']), (2, 1))
        self.assertEqual(o['family']['unmatchedSample'], ['rosaceae'])
        self.assertEqual((o['genus']['matchedInLotus'], o['genus']['lotusOrganismsUnderMatched']), (1, 1))
        self.assertEqual(o['species']['matchedInLotus'], 1)

    def test_missing_columns_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'bad.csv.gz'
            with gzip.open(p, 'wt', encoding='utf-8', newline='') as fh:
                fh.write('structure_inchikey,organism_name\nA,B\n')
            with self.assertRaises(IntegrityError):
                list(lp.iter_rows(p))

    def test_iter_rows_reads_gzip_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'ok.csv.gz'
            with gzip.open(p, 'wt', encoding='utf-8', newline='') as fh:
                w = csv.DictWriter(fh, fieldnames=HEADER)
                w.writeheader()
                w.writerows(ROWS)
            self.assertEqual(len(list(lp.iter_rows(p))), 5)


class VhoTaxaTests(unittest.TestCase):
    def test_rank_heuristic(self):
        self.assertEqual(rank_heuristic('euphorbiaceae'), 'family')
        self.assertEqual(rank_heuristic('Leguminosae'), 'family')
        self.assertEqual(rank_heuristic('acalypha'), 'genus')
        self.assertEqual(rank_heuristic('euphorbia_hira'), 'species')

    def test_plant_taxa_only_under_plant_root(self):
        g = Graph()
        fam, gen, other = (URIRef(VHO_NS + n) for n in ('euphorbiaceae', 'acalypha', 'rutin'))
        g.add((fam, RDFS.subClassOf, PLANT_ROOT))
        g.add((gen, RDFS.subClassOf, fam))
        g.add((other, RDFS.subClassOf, URIRef(VHO_NS + 'metabolite')))
        taxa = plant_taxa(g)
        self.assertEqual([t['local'] for t in taxa], ['acalypha', 'euphorbiaceae'])
        self.assertEqual({t['rankHeuristic'] for t in taxa}, {'genus', 'family'})


if __name__ == '__main__':
    unittest.main()
