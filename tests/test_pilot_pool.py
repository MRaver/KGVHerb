import csv
import tempfile
import unittest
from pathlib import Path

from vietherb_enrichment import pilot_pool as pp
from vietherb_ontology.pipeline import IntegrityError


def cand(name, family, genus, refs, structs=1, gbif='1'):
    return {'organismName': name, 'family': family, 'genus': genus, 'species': name,
            'gbifid': gbif, 'references': refs, 'structures': structs}


VHO = [{'matchName': 'euphorbiaceae', 'rankHeuristic': 'family'},
       {'matchName': 'euphorbia', 'rankHeuristic': 'genus', 'family': 'euphorbiaceae'},
       {'matchName': 'annonaceae', 'rankHeuristic': 'family'}]


class PoolTests(unittest.TestCase):
    def setUp(self):
        self.c = {
            'Q1': cand('Euphorbia hirta', 'Euphorbiaceae', 'Euphorbia', 38),
            'Q2': cand('Ricinus communis', 'Euphorbiaceae', 'Ricinus', 29),
            'Q3': cand('Euphorbia', 'Euphorbiaceae', 'Euphorbia', 99),  # genus-level
            'Q4': cand('Euphorbia esula subsp. x', 'Euphorbiaceae', 'Euphorbia', 50),
            'Q5': cand('Annona muricata', 'Annonaceae', 'Annona', 10),
            'Q6': cand('Zea mays', 'Poaceae', 'Zea', 176),  # family not in VHO
            'Q7': cand('Annona squamosa', 'Annonaceae', 'Annona', 10, structs=5),
        }

    def test_species_rank_is_binomial_only(self):
        self.assertTrue(pp.is_species_rank('Ricinus communis'))
        for name in ('Euphorbia', 'Euphorbiaceae', 'Euphorbia esula subsp. x', 'euphorbia hirta'):
            self.assertFalse(pp.is_species_rank(name))

    def test_pools_ranking_and_vho_link(self):
        rows, totals = pp.build_pools(self.c, VHO, sizes={'A': 5, 'B': 5})
        self.assertEqual(totals, {'A': 2, 'B': 2})
        a = [r for r in rows if r['pool'] == 'A']
        b = [r for r in rows if r['pool'] == 'B']
        self.assertEqual([r['qid'] for r in a], ['Q1', 'Q2'])
        self.assertEqual([r['vho_link'] for r in a], ['genus', 'family'])
        self.assertEqual([r['qid'] for r in b], ['Q7', 'Q5'])  # tie broken by structures
        self.assertEqual([r['rank'] for r in b], [1, 2])
        self.assertTrue(all(r['in_book'] == '' and r['vietnamese_names'] == '' for r in rows))

    def test_family_names_fold_and_genus_link_needs_the_same_family(self):
        vho = VHO + [{'matchName': 'compositae', 'rankHeuristic': 'family'},
                     {'matchName': 'anabaena', 'rankHeuristic': 'genus', 'family': 'euphorbiaceae'}]
        c = dict(self.c,
                 Q8=cand('Artemisia annua', 'Asteraceae', 'Artemisia', 155),  # VHO: compositae
                 # same genus spelling as a VHO genus, but another family: no genus link
                 Q9=cand('Euphorbia fakeana', 'Annonaceae', 'Euphorbia', 1))
        rows, totals = pp.build_pools(c, vho, sizes={'A': 5, 'B': 5})
        b = {r['qid']: r['vho_link'] for r in rows if r['pool'] == 'B'}
        self.assertEqual(totals, {'A': 2, 'B': 4})
        self.assertEqual(b, {'Q8': 'family', 'Q7': 'family', 'Q5': 'family', 'Q9': 'family'})
        self.assertEqual(pp.vho_link(cand('Anabaena x', 'Nostocaceae', 'Anabaena', 1),
                                     {'anabaena': 'euphorbiaceae'}, {'euphorbiaceae'}), 'none')

    def test_pool_cut(self):
        rows, _ = pp.build_pools(self.c, VHO, sizes={'A': 1, 'B': 1})
        self.assertEqual([r['qid'] for r in rows], ['Q1', 'Q7'])

    def test_sheet_has_no_wikidata_names_and_is_never_overwritten(self):
        rows, _ = pp.build_pools(self.c, VHO, sizes={'A': 5, 'B': 5})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'sheet.csv'
            pp.write_sheet(rows, path)
            with open(path, encoding='utf-8-sig', newline='') as fh:
                header = next(csv.reader(fh))
            self.assertEqual(tuple(header), pp.SHEET_COLUMNS)
            self.assertFalse(any('wikidata' in h or 'label' in h for h in header))
            self.assertTrue(path.read_bytes().startswith(b'\xef\xbb\xbf'))
            with self.assertRaises(IntegrityError):
                pp.write_sheet(rows, path)


if __name__ == '__main__':
    unittest.main()
