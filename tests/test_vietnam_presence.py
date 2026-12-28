import csv
import unittest

from vietherb_enrichment import vietnam_presence as vp
from vietherb_enrichment.book_sheet import SHEET
from vietherb_ontology.pipeline import IntegrityError


def taxon(pool, rank, key, resolution='agree'):
    return {'pool': pool, 'rank': str(rank), 'qid': f'Q{rank}', 'organism_name': f'Genus sp{rank}',
            'resolved_key': key, 'resolution': resolution}


def distributions(*entries, end=True):
    return {'endOfRecords': end, 'results': [
        {'source': source, 'locationId': area, **({'establishmentMeans': means} if means else {})}
        for source, area, means in entries]}


class PresenceTests(unittest.TestCase):
    def test_wcvp_status(self):
        w = vp.WCVP
        self.assertEqual(vp.wcvp_status(distributions((w, vp.AREA, None))), 'native')
        self.assertEqual(vp.wcvp_status(distributions((w, vp.AREA, 'INTRODUCED'))), 'introduced')
        self.assertEqual(vp.wcvp_status(distributions((w, 'TDWG:FRA', None))), 'no')
        self.assertEqual(vp.wcvp_status(distributions(('Another list', vp.AREA, None))), 'noData')
        self.assertEqual(vp.wcvp_status(distributions((w + ': Fabaceae', vp.AREA, None))), 'native')
        with self.assertRaises(IntegrityError):
            vp.wcvp_status(distributions((w, vp.AREA, None), end=False))
        with self.assertRaises(IntegrityError):
            vp.wcvp_status(distributions((w, vp.AREA, 'EXTINCT')))

    def test_other_lists_write_the_country_in_different_ways(self):
        def lists(**record):
            return vp.other_lists({'endOfRecords': True, 'results': [record]})
        for text, expected in (('Laos [c]; Vietnam [c]; Java', [vp.COL]), ('S-Vietnam', [vp.COL]),
                               ('Laos; ?Vietnam; Java', []), ('Laos; Java', [])):
            self.assertEqual(lists(source=vp.COL, locality=text), expected, text)
        self.assertEqual(lists(source='GRIIS', locationId='Vietnam', country='VN'), ['GRIIS'])
        self.assertEqual(lists(source='WoRMS', locality='Vietnam'), ['WoRMS'])
        self.assertEqual(lists(source='GRIIS', locality='Laos', country='LA'), [])
        self.assertEqual(lists(source=vp.WCVP, locationId=vp.AREA, locality='Vietnam'), [])

    def test_request_plan_groups_the_occurrence_counts(self):
        taxa = [taxon('A', n, str(1000 + n)) for n in range(1, 82)] + [taxon('B', 1, '', 'conflict')]
        plan = vp.request_plan(taxa)
        self.assertEqual(plan[0][0], 'backbone-dataset.json')
        self.assertEqual([name for name, _ in plan[1:3]], ['occurrences-1.json', 'occurrences-2.json'])
        self.assertEqual(plan[1][1].count('taxonKey='), 80)
        self.assertEqual(len([n for n, _ in plan if n.startswith('distributions-')]), 81)

    def test_any_source_is_enough(self):
        taxa = [taxon('A', 1, '11'), taxon('A', 2, '12'), taxon('A', 3, '13'),
                taxon('A', 4, '', 'conflict'), taxon('A', 5, '15')]
        responses = {
            'backbone-dataset.json': {},
            'occurrences-1.json': {'facets': [{'counts': [{'name': '12', 'count': 5}]}]},
            'distributions-11.json': distributions((vp.WCVP, vp.AREA, None)),
            'distributions-12.json': distributions((vp.WCVP, 'TDWG:FRA', None)),
            'distributions-13.json': distributions((vp.WCVP, 'TDWG:FRA', None)),
            'distributions-15.json': distributions((vp.WCVP, 'TDWG:FRA', None),
                                                   ('GRIIS', vp.AREA, 'INTRODUCED'))}
        rows = vp.analyze(taxa, responses)
        self.assertEqual([r['in_vietnam'] for r in rows],
                         ['present', 'present', 'absent', 'undecided', 'present'])
        self.assertEqual([r['gbif_records_vietnam'] for r in rows], [0, 5, 0, '', 0])
        self.assertEqual(rows[4]['other_lists_vietnam'], 'GRIIS')

    def test_feasibility_gives_the_rank_that_fills_the_quota(self):
        kinds = ['present', 'absent', 'undecided', 'present', 'present']
        rows = [{'row': f'A-{n}', 'in_vietnam': k, 'wcvp_vietnam': 'native' if k == 'present' else 'no',
                 'other_lists_vietnam': '', 'gbif_records_vietnam': 0}
                for n, k in enumerate(kinds, start=1)]
        got = vp.feasibility(list(reversed(rows)), {'A': 3})['A']
        self.assertEqual((got['present'], got['absent'], got['undecided']), (3, 1, 1))
        self.assertEqual(got['rankWhenFullIfAllPresentAreInTheBook'], 5)
        self.assertEqual(got['sameWithUndecided'], 4)
        self.assertIsNone(vp.feasibility(rows, {'A': 4})['A']['rankWhenFullIfAllPresentAreInTheBook'])

    def test_the_pilot_takes_the_first_present_species_of_each_pool(self):
        species = [{'pool': pool, 'rank': str(n), 'organism_name': name} for pool, n, name in (
            ('A', 10, 'Zz a'), ('A', 2, 'Mm b'), ('A', 1, 'Aa c'), ('A', 11, 'Bb d'), ('B', 1, 'Cc e'), ('B', 2, 'Dd f'))]
        presence = [{'row': row, 'in_vietnam': kind} for row, kind in (
            ('A-10', 'present'), ('A-2', 'present'), ('A-1', 'undecided'), ('A-11', 'present'), ('B-1', 'absent'), ('B-2', 'present'))]
        got = vp.pilot(species, presence, {'A': 2, 'B': 1})
        self.assertEqual([r['organism_name'] for r in got], ['Dd f', 'Mm b', 'Zz a'])
        with self.assertRaises(IntegrityError):
            vp.pilot(species, presence, {'A': 2, 'B': 2})

    def test_the_sheet_in_use_is_the_pilot_of_the_rule(self):
        with open(vp.SPECIES, encoding='utf-8-sig', newline='') as fh:
            species = list(csv.DictReader(fh))
        with open(vp.ROOT / 'data/derived/vietnam-presence-20261228.tsv', encoding='utf-8', newline='') as fh:
            expected = [r['qid'] for r in vp.pilot(species, list(csv.DictReader(fh, delimiter='\t')))]
        with open(SHEET, encoding='utf-8-sig', newline='') as fh:
            self.assertEqual([r['qid'] for r in csv.DictReader(fh)], expected)
        self.assertEqual(len(expected), 80)


if __name__ == '__main__':
    unittest.main()
