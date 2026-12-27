import unittest
from urllib.parse import parse_qs, urlparse

from vietherb_enrichment import vho_genera
from vietherb_enrichment.gbif_taxa import BACKBONE
from vietherb_ontology.pipeline import IntegrityError

VHO = 'http://www.semanticweb.org/metruoi/ontologies/2017/2/VHO#'


def genus(local, family='euphorbiaceae'):
    return {'iri': VHO + local, 'local': local, 'matchName': local,
            'rankHeuristic': 'genus', 'family': family}


def usage(key, name, status='ACCEPTED', family='Euphorbiaceae', genus=None, accepted=None,
          kingdom='Plantae', rank='GENUS'):
    out = {'key': key, 'scientificName': name, 'canonicalName': name.split()[0], 'rank': rank,
           'taxonomicStatus': status, 'kingdom': kingdom, 'family': family,
           'genus': genus or name.split()[0]}
    if accepted:
        out['acceptedKey'], out['accepted'] = accepted
    return out


# Shapes copied from real responses (GBIF backbone 2023-08-28, fetched 2026-12-28).
ANABAENA = [
    usage(3075098, 'Anabaena A.Juss.', 'SYNONYM', genus='Romanoa',
          accepted=(3061298, 'Romanoa Trevis.')),
    usage(3216923, 'Anabaena Bory ex Bornet & Flahault', kingdom='Bacteria', family='Nostocaceae')]
SAPIUM = [usage(5379830, 'Sapium Jacq.'),
          usage(3075445, 'Sapium P.Browne', 'SYNONYM', genus='Sebastiania',
                accepted=(3075433, 'Sebastiania Spreng.'))]


def page(usages, end=True):
    return {'offset': 0, 'limit': 100, 'endOfRecords': end, 'results': usages}


def lotus_row(qid, genus, family='Euphorbiaceae', kingdom='Archaeplastida'):
    return {'organism_wikidata': qid, 'organism_taxonomy_08genus': genus,
            'organism_taxonomy_06family': family, 'organism_taxonomy_02kingdom': kingdom}


class ClassifyTests(unittest.TestCase):
    def status(self, usages, family='euphorbiaceae'):
        status, targets = vho_genera.classify(usages, family)
        return status, [t['genus'] for t in targets]

    def test_plant_synonym_is_resolved_and_the_bacterium_is_ignored(self):
        self.assertEqual(self.status(ANABAENA), ('synonym', ['Romanoa']))

    def test_accepted_usage_wins_over_a_synonym_homonym(self):
        self.assertEqual(self.status(SAPIUM), ('accepted', ['Sapium']))

    def test_synonyms_with_different_accepted_usages_need_review(self):
        two = [usage(1, 'Xus A.', 'SYNONYM', genus='Yus', accepted=(10, 'Yus A.')),
               usage(2, 'Xus B.', 'HETEROTYPIC_SYNONYM', genus='Zus', accepted=(20, 'Zus B.'))]
        self.assertEqual(self.status(two), ('severalAccepted', ['Yus', 'Zus']))
        same = [two[0], usage(3, 'Xus C.', 'SYNONYM', genus='Yus', accepted=(10, 'Yus A.'))]
        self.assertEqual(self.status(same), ('synonym', ['Yus']))

    def test_pro_parte_synonym_is_never_a_plain_synonym(self):
        part = [usage(1, 'Xus A.', 'PROPARTE_SYNONYM', genus='Yus', accepted=(10, 'Yus A.'))]
        self.assertEqual(self.status(part), ('severalAccepted', ['Yus']))

    def test_other_family_is_reported_not_decided(self):
        other = [usage(1, 'Xus A.', family='Phyllanthaceae')]
        self.assertEqual(self.status(other), ('otherFamily', ['Xus']))
        # a usage in the VHO family is preferred to one elsewhere
        both = other + [usage(2, 'Xus B.', 'SYNONYM', genus='Yus', accepted=(10, 'Yus A.'))]
        self.assertEqual(self.status(both), ('synonym', ['Yus']))

    def test_conserved_family_names_compare_equal(self):
        self.assertEqual(self.status([usage(1, 'Aster L.', family='Asteraceae')], 'compositae'),
                         ('accepted', ['Aster']))

    def test_names_without_a_usable_plant_genus(self):
        self.assertEqual(self.status([]), ('notFound', []))
        self.assertEqual(self.status([usage(1, 'Xus', rank='SPECIES')]), ('notFound', []))
        self.assertEqual(self.status([usage(1, 'Xus A.', kingdom='Animalia')]),
                         ('otherKingdom', []))
        self.assertEqual(self.status([usage(1, 'Xus A.', 'DOUBTFUL')]), ('doubtfulOnly', []))
        self.assertEqual(self.status([usage(1, 'Xus A.', 'MISAPPLIED', accepted=(9, 'Yus'))]),
                         ('doubtfulOnly', []))


class RequestTests(unittest.TestCase):
    def test_one_request_per_class_backbone_first(self):
        plan = vho_genera.request_plan([genus('anabaena'), genus('sapium')])
        self.assertEqual([name for name, _ in plan],
                         ['backbone-dataset.json', 'genus-anabaena.json', 'genus-sapium.json'])
        query = parse_qs(urlparse(plan[1][1]).query)
        self.assertEqual(query, {'name': ['Anabaena'], 'datasetKey': [BACKBONE], 'limit': ['100']})

    def test_only_genus_classes_are_requested(self):
        taxa = [genus('sapium'), genus('anabaena'),
                {**genus('euphorbiaceae'), 'rankHeuristic': 'family'},
                {**genus('euphorbia_hira'), 'rankHeuristic': 'species'}]
        self.assertEqual([t['local'] for t in vho_genera.genus_classes(taxa)],
                         ['anabaena', 'sapium'])


class AnalyzeTests(unittest.TestCase):
    def setUp(self):
        self.genera = [genus(n) for n in ('agaloma', 'anabaena', 'euphorbia', 'sapium', 'xus')]
        self.responses = {
            'genus-agaloma.json': page([usage(1, 'Agaloma Raf.', 'SYNONYM', genus='Euphorbia',
                                              accepted=(2, 'Euphorbia L.'))]),
            'genus-anabaena.json': page(ANABAENA),
            'genus-euphorbia.json': page([usage(2, 'Euphorbia L.')]),
            'genus-sapium.json': page(SAPIUM), 'genus-xus.json': page([])}
        self.lotus = vho_genera.lotus_genera([
            lotus_row('Q1', 'Euphorbia'), lotus_row('Q2', 'Euphorbia'), lotus_row('Q2', 'Euphorbia'),
            lotus_row('Q3', 'Romanoa'), lotus_row('Q4', 'Tilia', 'Malvaceae'),
            lotus_row('Q5', 'Anabaena', 'Nostocaceae', kingdom=''),
            lotus_row('Q6', 'NA'), lotus_row('Q7', 'Newgenus')])

    def test_lotus_index_keeps_plant_genera_only(self):
        self.assertEqual(set(self.lotus), {'euphorbia', 'romanoa', 'tilia', 'newgenus'})
        self.assertEqual(self.lotus['euphorbia'], {'Euphorbiaceae': {'Q1', 'Q2'}})

    def test_join_by_name_and_by_accepted_name(self):
        profile, rows = vho_genera.analyze(self.genera, self.responses, self.lotus)
        by = {r['vho_local']: r for r in rows}
        self.assertEqual(profile['status'], {'accepted': 2, 'notFound': 1, 'synonym': 2})
        self.assertEqual((by['anabaena']['lotus_organisms_by_name'],
                          by['anabaena']['lotus_organisms_by_accepted_name']), (0, 1))
        self.assertEqual(by['anabaena']['other_kingdoms'], 'Bacteria')
        self.assertEqual(by['agaloma']['accepted_genus_vho_iri'], VHO + 'euphorbia')
        self.assertEqual(by['anabaena']['accepted_genus_vho_iri'], '')
        self.assertEqual(by['euphorbia']['accepted_genus_vho_iri'], '')
        self.assertEqual(profile['statusAndLotus'],
                         {'accepted:byName': 1, 'accepted:none': 1, 'notFound:none': 1,
                          'synonym:byAcceptedNameOnly': 2})
        self.assertEqual(profile['synonymsWhoseAcceptedGenusIsAlsoAVhoClass'], 1)
        self.assertEqual(profile['lotusGeneraInTheVhoFamily'],
                         {'total': 3, 'sameNameAsAVhoClass': 1,
                          'acceptedNameOfAVhoClassOnly': ['romanoa'], 'neither': ['newgenus']})
        self.assertEqual([r['vho_local'] for r in profile['needsReview']], ['xus'])

    def test_same_genus_name_in_another_family_is_not_joined(self):
        lotus = vho_genera.lotus_genera([lotus_row('Q1', 'Sapium', 'Rosaceae')])
        _, rows = vho_genera.analyze([genus('sapium')], self.responses, lotus)
        self.assertEqual(rows[0]['lotus_organisms_by_name'], 0)

    def test_other_spellings_are_counted_not_used(self):
        responses = {'genus-xus.json': page([usage(1, 'Xusa A.')])}
        _, rows = vho_genera.analyze([genus('xus')], responses, self.lotus)
        self.assertEqual((rows[0]['status'], rows[0]['usages_with_other_spelling']),
                         ('notFound', 1))

    def test_truncated_page_is_refused(self):
        with self.assertRaises(IntegrityError):
            vho_genera.analyze([genus('sapium')], {'genus-sapium.json': page(SAPIUM, end=False)},
                               self.lotus)


if __name__ == '__main__':
    unittest.main()
