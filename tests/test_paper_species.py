import unittest

from vietherb_benchmark import paper_species as ps

KNOWN = ps.known_epithets(['Croton cascarilloides', 'Croton zambesicus', 'Croton tonkinensis',
                           'Croton sparsiflorus', 'Euphorbia peplus', 'Citrus ×aurantium',
                           'Croton', 'Euphorbiaceae sp', 'Escherichia coli'])
OWN = {('Croton', 'cascarilloides'), ('Oxydectes', 'cascarilloides')}


class SpeciesNameTests(unittest.TestCase):
    def test_binomials(self):
        self.assertEqual(ps.binomial('Citrus × aurantium'), ('Citrus', 'aurantium'))
        self.assertEqual(ps.binomial('Citrus x aurantium'), ('Citrus', 'aurantium'))
        self.assertEqual(ps.binomial('Panax chin-seng'), ('Panax', 'chin-seng'))
        for name in ('Croton', 'Euphorbiaceae sp', '', 'Croton L.'):
            self.assertIsNone(ps.binomial(name), name)

    def test_spelling_variants_and_different_epithets(self):
        for a, b in (('corylifolia', 'corylifolium'), ('jolkini', 'jolkinii'),
                     ('mongolicus', 'mongholicus'), ('philippinensis', 'philippensis'),
                     ('inoxia', 'innoxia'), ('burmanni', 'burmannii')):
            self.assertTrue(ps.same_epithet(a, b), (a, b))
        for a, b in (('hirta', 'hirsuta'), ('trimestris', 'membranaceus'), ('esula', 'exigua'),
                     ('cascarilloides', 'zambesicus'), ('retusa', 'rigida')):
            self.assertFalse(ps.same_epithet(a, b), (a, b))


class ClassifyTests(unittest.TestCase):
    def kind(self, text, own=OWN):
        return ps.classify(text, own, KNOWN)

    def test_other_species_of_the_genus(self):
        self.assertEqual(self.kind('Diterpenes from the leaves of Croton zambesicus'),
                         ('other', {('Croton', 'zambesicus')}))
        self.assertEqual(self.kind('CROTON TONKINENSIS Gagnep.')[0], 'other')

    def test_missing_space_and_abbreviated_genus(self):
        self.assertEqual(self.kind('Crotsparine, an alkaloid fromCroton sparsiflorus Morong')[0],
                         'other')
        self.assertEqual(self.kind('Croton species. C. zambesicus was extracted.')[0], 'other')
        # an initial alone proves nothing: C. zambesicus could belong to another genus
        self.assertEqual(self.kind('Extracts of C. zambesicus')[0], 'none')

    def test_recorded_species_wins_over_others(self):
        self.assertEqual(self.kind('Croton zambesicus and Croton cascarilloides')[0], 'own')
        self.assertEqual(self.kind('Croton cascarilloide, a misspelling')[0], 'own')
        self.assertEqual(self.kind('Oxydectes cascarilloides, a synonym')[0], 'own')

    def test_words_that_are_not_species(self):
        self.assertEqual(self.kind('Krystallisierte a-Jonyliden-crotonsäure')[0], 'none')
        self.assertEqual(self.kind('Croton species of Brazil')[0], 'none')
        self.assertEqual(self.kind('Croton oil and the crotonic acid')[0], 'none')

    def test_no_text(self):
        self.assertEqual(self.kind(' . '), ('noText', set()))


class PairTests(unittest.TestCase):
    TAXA = {'Q1': {'row': 'A-1', 'name': 'Croton cascarilloides'},
            'Q2': {'row': 'A-2', 'name': 'Croton zambesicus'}}

    @staticmethod
    def lotus(qid, paper, compound, doi):
        return {'organism_wikidata': f'http://www.wikidata.org/entity/{qid}',
                'reference_wikidata': f'http://www.wikidata.org/entity/{paper}',
                'structure_inchikey': compound, 'reference_doi': doi}

    def test_pairs_merge_rows_and_ignore_other_taxa(self):
        pairs = ps.pairs_from([self.lotus('Q1', 'P1', 'X', '10.1/B'),
                               self.lotus('Q1', 'P1', 'Y', '10.1/a'),
                               self.lotus('Q1', 'P1', 'Y', 'NA'),
                               self.lotus('Q9', 'P1', 'Z', '10.1/a')], self.TAXA)
        self.assertEqual(pairs, {('Q1', 'P1'): {'doi': '10.1/a', 'compounds': {'X', 'Y'}}})

    def test_the_same_paper_is_judged_per_taxon(self):
        pairs = ps.pairs_from([self.lotus('Q1', 'P1', 'X', '10.1/a'),
                               self.lotus('Q2', 'P1', 'X', '10.1/a'),
                               self.lotus('Q2', 'P1', 'Y', '10.1/a'),
                               self.lotus('Q1', 'P2', 'X', '')], self.TAXA)
        own = {'Q1': OWN, 'Q2': {('Croton', 'zambesicus')}}
        rows = ps.analyze(pairs, self.TAXA, own, KNOWN,
                          {'10.1/a': {'openalex': ('Diterpenes from Croton zambesicus', 'x' * 99)}})
        self.assertEqual([(r['row'], r['kind'], r['records'], r['has_abstract']) for r in rows],
                         [('A-1', 'other', 1, 0), ('A-1', 'noText', 1, 0), ('A-2', 'own', 2, 0)])
        s = ps.summarize(rows)
        self.assertEqual(s['taxonPaperPairs'], {'own': 1, 'other': 1, 'none': 0, 'noText': 1,
                                                'total': 3, 'otherOfOwnAndOther': 50.0})
        self.assertEqual(s['records']['own'], 2)
        self.assertEqual((s['taxaWithEnoughPapers'], s['taxaMostlyNamingOtherSpecies']), (0, 0))
        self.assertEqual([t['row'] for t in s['perTaxon']], ['A-1', 'A-2'])

    def test_supported_pairs_need_one_paper_that_names_the_species(self):
        pairs = {('Q1', 'P1'): {'doi': '', 'compounds': {'X', 'Y'}},
                 ('Q1', 'P2'): {'doi': '', 'compounds': {'X'}},
                 ('Q2', 'P1'): {'doi': '', 'compounds': {'X'}}}
        rows = [{'qid': 'Q1', 'reference': 'P1', 'kind': 'other'},
                {'qid': 'Q1', 'reference': 'P2', 'kind': 'own'},
                {'qid': 'Q2', 'reference': 'P1', 'kind': 'none'}]
        self.assertEqual(ps.supported_pairs(rows, pairs), {
            'pairs': 3, 'withAPaperNamingTheSpecies': 1, 'taxa': 2, 'taxaWithSuchAPair': 1})
        self.assertEqual(ps.supported_pairs(rows, pairs, {'Q2'}), {
            'pairs': 1, 'withAPaperNamingTheSpecies': 0, 'taxa': 1, 'taxaWithSuchAPair': 0})

    def test_records_grouped_by_organisms_listed(self):
        pairs = {('Q1', 'P1'): {'doi': '', 'compounds': {'X', 'Y'}},
                 ('Q2', 'P1'): {'doi': '', 'compounds': {'X'}}}
        rows = [{'qid': 'Q1', 'reference': 'P1', 'kind': 'other'},
                {'qid': 'Q2', 'reference': 'P1', 'kind': 'own'}]
        out = ps.by_organisms_listed(rows, pairs, {('X', 'P1'): 26, ('Y', 'P1'): 1})
        self.assertEqual([(b['organismsListed'], b['own'], b['other'], b['total']) for b in out],
                         [([1, 1], 0, 1, 1), ([21, None], 1, 1, 2)])


if __name__ == '__main__':
    unittest.main()
