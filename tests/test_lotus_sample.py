import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from vietherb_benchmark import lotus_sample as ls


def rows(*kinds, records=1):
    return [{'qid': f'Q{i}', 'reference': f'P{i}', 'kind': k, 'records': records, 'papers_of_species': 1 + i, 'has_abstract': 1}
            for i, k in enumerate(kinds)]


class Frame(unittest.TestCase):
    lotus = [('a', 'Q1', 'Croton tiglium', 'P1', '10.1/x'), ('b', 'Q1', 'Croton tiglium', 'P1', '10.1/x'),
             ('a', 'Q1', 'Croton tiglium', 'P1', '10.1/x'), ('a', 'Q2', 'Croton', 'P1', '10.1/x'),
             ('a', 'Q3', 'Aspergillus niger', 'P1', '10.1/x'), ('a', 'Q4', 'Vitex negundo', 'P1', '10.1/x'),
             ('a', 'Q5', 'Mentha × piperita', 'P2', '')]

    def test_keeps_plants_with_a_species_name_outside_the_graph(self):
        pairs = ls.frame(self.lotus, {'Q1', 'Q2', 'Q4', 'Q5'}, {'Q4'})
        self.assertEqual(pairs, {('Q1', 'P1'): {'name': 'Croton tiglium', 'doi': '10.1/x', 'records': 2},
                                 ('Q5', 'P2'): {'name': 'Mentha × piperita', 'doi': '', 'records': 1}})

    def test_the_draw_depends_on_the_seed_only(self):
        pairs = {(f'Q{i}', f'P{i}'): None for i in range(50)}
        again = dict(reversed(list(pairs.items())))
        self.assertEqual(ls.draw(pairs, 5), ls.draw(again, 5))
        self.assertEqual(len(set(ls.draw(pairs, 50))), 50)


class Names(unittest.TestCase):
    taxon = ET.fromstring('<Taxon><TaxId>1</TaxId><ScientificName>Croton tiglium</ScientificName><OtherNames>'
                          '<Synonym>Tiglium officinale</Synonym></OtherNames></Taxon>')
    synonyms = {'endOfRecords': True, 'results': [{'canonicalName': 'Croton acutus', 'rank': 'SPECIES', 'authorship': 'Thunb.'}]}

    def test_synonyms_of_gbif_and_ncbi(self):
        match = {'matchType': 'EXACT', 'usageKey': 5, 'acceptedUsageKey': 7, 'species': 'Croton tiglium'}
        self.assertEqual(ls.accepted_key(match), 7)
        self.assertEqual(ls.own_names('Croton tiglium', match, self.synonyms, self.taxon),
                         {('Croton', 'tiglium'), ('Croton', 'acutus'), ('Tiglium', 'officinale')})

    def test_a_name_that_gbif_does_not_match_exactly_gets_no_synonyms_from_it(self):
        match = {'matchType': 'HIGHERRANK', 'usageKey': 5, 'species': 'Croton other'}
        self.assertIsNone(ls.accepted_key(match))
        self.assertEqual(ls.own_names('Croton tiglium', match, self.synonyms, None), {('Croton', 'tiglium')})


class Counts(unittest.TestCase):
    def test_shares_of_pairs_and_records(self):
        found = ls.counts(rows('own', 'own', 'other', 'none') + rows('other', records=7))
        self.assertEqual((found['pairs'], found['other'], found['otherOfAll']['percent']), (5, 2, 40.0))
        self.assertEqual(found['otherOfOwnAndOther']['percent'], 50.0)
        self.assertEqual((found['records']['other'], found['records']['total']), (8, 11))
        self.assertEqual(found['records']['otherOfAll']['percent'], 72.7)
        low, high = found['records']['otherOfAll']['interval']
        self.assertTrue(low < 72.7 < high)

    def test_bins_by_papers_of_the_species(self):
        found = ls.summarize(rows(*['own'] * 12))
        self.assertEqual([(b['papersOfTheSpecies'], b['pairs']) for b in found['byPapersOfTheSpecies']],
                         [([1, 1], 1), ([2, 3], 2), ([4, 10], 7), ([11, None], 2)])


class Sorting(unittest.TestCase):
    def test_pairs_are_sorted_by_the_names_in_their_texts(self):
        with tempfile.TemporaryDirectory() as folder:
            raw = Path(folder)
            match = {'matchType': 'EXACT', 'usageKey': 7, 'species': 'Zzyzxia alba'}
            works = [{'doi': 'https://doi.org/10.1/a', 'title': 'Alkaloids of Zzyzxia alba', 'abstract_inverted_index': None},
                     {'doi': 'https://doi.org/10.1/b', 'title': 'Alkaloids of Zzyzxia nigra', 'abstract_inverted_index': None},
                     {'doi': 'https://doi.org/10.1/c', 'title': 'Alkaloids of Zzyzxia candida', 'abstract_inverted_index': None},
                     {'doi': 'https://doi.org/10.1/d', 'title': 'New alkaloids', 'abstract_inverted_index': None}]
            for name, lines in {'gbif-match.jsonl': {'Q1': match}, 'openalex.jsonl': {'openalex-00.json': {'results': works}},
                                'gbif-synonyms.jsonl': {'7': {'endOfRecords': True, 'results': [{'canonicalName': 'Zzyzxia candida', 'rank': 'SPECIES'}]}}}.items():
                (raw / name).write_text(''.join(json.dumps({'at': k, 'body': v}) + '\n' for k, v in lines.items()), encoding='utf-8')
            sheet = [{'qid': 'Q1', 'organism_name': 'Zzyzxia alba', 'ncbi_id': '', 'reference': d, 'doi': f'10.1/{d}', 'records': 1, 'papers_of_species': 1} for d in 'abcde']
            own, ls._own_names = ls._own_names, lambda: ({}, {})
            try:
                found = ls.sort_pairs(sheet, raw, {'Zzyzxia alba', 'Zzyzxia nigra'})
            finally:
                ls._own_names = own
        self.assertEqual([r['kind'] for r in found], ['own', 'other', 'own', 'none', 'noText'])
        self.assertEqual(found[0]['also_called'], ['Zzyzxia candida'])


if __name__ == '__main__':
    unittest.main()
