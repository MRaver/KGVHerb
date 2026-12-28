import io
import json
import re
import unittest
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlparse

from vietherb_benchmark import feasibility as f
from vietherb_layer2.model import Builder
from vietherb_ontology.pipeline import IntegrityError

VHO = 'http://www.semanticweb.org/metruoi/ontologies/2017/2/VHO#'
RUTIN = 'IKGXIBQEEMLURG-NVPNHPEKSA-N'
RUTIN_FLAT = 'IKGXIBQEEMLURG-UHFFFAOYSA-N'
QUERCETIN = 'REFJWTPEDVJJIY-UHFFFAOYSA-N'
OTHER = 'AAAAAAAAAAAAAA-BBBBBBBBBB-N'
CLASSES = {RUTIN: 'Flavonols', RUTIN_FLAT: 'Flavonols', QUERCETIN: 'Flavonols', OTHER: ''}
NAMES = {RUTIN: 'Rutin', RUTIN_FLAT: 'x' * 40, QUERCETIN: 'Quercetin', OTHER: ''}


def small_plan():
    """Three taxa. Rutin is in Q1 (two papers), its stereo-free variant in Q2."""
    b = Builder()
    src = b.source('lotus', '1', 'CC-BY-4.0', 'a' * 64)
    taxa = {q: b.taxon('wikidata', q, scientificName=n) for q, n in
            (('Q1', 'Croton tiglium'), ('Q2', 'Croton argyratus'), ('Q3', 'Ricinus communis'))}
    papers = {r: b.entity('Reference', f'wikidata:{r}', doi=[f'10.1/{r}']) for r in ('Q7', 'Q8')}
    compounds = {k: b.entity('Compound', k) for k in NAMES}
    for i, (key, taxon, paper) in enumerate((
            (RUTIN, 'Q1', 'Q7'), (RUTIN, 'Q1', 'Q8'), (RUTIN_FLAT, 'Q2', 'Q7'),
            (QUERCETIN, 'Q1', 'Q7'), (QUERCETIN, 'Q2', 'Q7'), (QUERCETIN, 'Q3', 'Q8'),
            (OTHER, 'Q3', 'Q8'))):
        a = b.assertion('FOUND_IN', compounds[key], taxa[taxon])
        b.evidence(a, src, {'row': i}, 'database-aggregation', 'source-asserted',
                   cites_key=papers[paper])
    for q, cls, rank in (('Q1', 'croton', 'genus'), ('Q2', 'euphorbiaceae', 'family'),
                         ('Q3', 'ricinus', 'genus')):
        a = b.assertion('MAPPED_TO', taxa[q], b.vho_class(VHO + cls), {'matchRank': rank})
        b.evidence(a, src, {'taxon': q}, 'derived-mapping', 'heuristic-candidate', method='test')
    for q in ('Q1', 'Q2'):
        a = b.assertion('HAS_VERNACULAR_NAME', taxa[q], b.vernacular_name('tên thử', 'vi'))
        b.evidence(a, src, {'name': q}, 'knowledge-base', 'heuristic-candidate', method='test')
    return b.build()


VHO_TAXA = [{'iri': VHO + n, 'family': 'euphorbiaceae'} for n in
            ('croton', 'ricinus', 'euphorbiaceae')]


class CountTests(unittest.TestCase):
    def setUp(self):
        self.counts = f.question_counts(small_plan(), NAMES, CLASSES, VHO_TAXA)

    def test_bins(self):
        self.assertEqual(f.binned([0, 1, 10, 11, 60], (10, 50)),
                         {'0': 1, '1-10': 2, '11-50': 1, '>50': 1})
        self.assertEqual(f.binned([1, 2, 6], (1, 5)), {'1': 1, '2-5': 1, '>5': 1})

    def test_answer_sizes(self):
        c = self.counts
        self.assertEqual({k: c['compoundsOfATaxon'][k] for k in (
            'taxa', 'taxaWithUpTo20', 'ofThoseWithTwoVariantsOfOneSkeleton')},
            {'taxa': 3, 'taxaWithUpTo20': 3, 'ofThoseWithTwoVariantsOfOneSkeleton': 0})
        self.assertEqual(c['taxaOfACompound'], {'compounds': 4, 'withAShortName': 2,
            'answerSizeForShortNames': {'1': 1, '2-5': 1, '6-20': 0, '>20': 0}})
        self.assertEqual(c['papersOfACompoundInATaxon'],
                         {'pairs': 6, 'answerSize': {'1': 5, '2': 1, '3-5': 0, '>5': 0}})
        self.assertEqual(c['compoundsSharedByTwoTaxa']['answerSize'],
                         {'1-5': 3, '6-20': 0, '>20': 0})

    def test_narrower_questions_about_one_taxon(self):
        c = self.counts
        # Q1: Q7 reports rutin and quercetin, Q8 rutin. Q2: Q7 reports two. Q3: Q8 reports two.
        self.assertEqual(c['compoundsOfATaxonInOnePaper'], {
            'taxonPaperPairs': 4, 'answerSize': {'1': 1, '2-10': 3, '11-20': 0, '>20': 0}})
        self.assertEqual(c['compoundsOfOneClassInATaxon'], {
            'compoundsWithAnNpclassifierClass': 3, 'taxonClassPairs': 3, 'taxa': 3,
            'answerSize': {'1': 1, '2-10': 2, '11-20': 0, '>20': 0}})

    def test_family_question_uses_the_vho_hierarchy(self):
        # genus and family mappings all count for euphorbiaceae: quercetin 3 taxa, rutin 1
        self.assertEqual(self.counts['taxaOfAVhoFamilyWithACompound'],
                         {'familiesWithTwoOrMoreTaxa': 1, 'familyCompoundPairs': 2,
                          'answerSize': {'1': 1, '2-5': 1, '6-20': 0, '>20': 0}})

    def test_names_variants_and_missing_records(self):
        c = self.counts
        self.assertEqual((c['taxonOfAVietnameseName']['taxaWithAName'],
                          c['taxonOfAVietnameseName']['namesSharedByTwoPilotTaxa']), (2, 1))
        self.assertNotIn('tên thử', json.dumps(c, ensure_ascii=False))
        self.assertEqual(c['stereoVariants'], {
            'skeletons': 3, 'skeletonsWithSeveralInchikeys': 1, 'compoundsInThem': 2,
            'shortNamedCompoundsThatGainTaxaIfVariantsAreMerged': 1})
        self.assertEqual(c['noRecord'],
                         {'pairsOfAShortNamedCompoundInTwoOrMoreTaxaWithATaxonThatLacksIt': 0})
        self.assertEqual(c['compoundNames']['withAName'], 3)

    def test_taxa_with_the_same_records_are_grouped(self):
        b = Builder()
        src = b.source('lotus', '1', 'CC-BY-4.0', 'a' * 64)
        papers = [b.entity('Reference', f'wikidata:Q{i}') for i in range(10, 14)]
        rutin = b.entity('Compound', RUTIN)
        # Q1 and Q2: same three papers. Q3: same compound, one shared paper. Q4: two papers only.
        cited = {('Q1', 'Citrus maxima'): (0, 1, 2), ('Q2', 'Citrus grandis'): (0, 1, 2),
                 ('Q3', 'Croton tiglium'): (2, 3), ('Q4', 'Ricinus communis'): (0, 1)}
        for (qid, name), which in cited.items():
            a = b.assertion('FOUND_IN', rutin, b.taxon('wikidata', qid, scientificName=name))
            for i in which:
                b.evidence(a, src, {'taxon': qid, 'paper': i}, 'database-aggregation',
                           'source-asserted', cites_key=papers[i])
        twins = f.record_twins(b.build())
        self.assertEqual((twins['groups'], twins['taxaInThem']), (1, 2))
        self.assertEqual(twins['pairs'], [{'taxa': ['Citrus grandis', 'Citrus maxima'],
                                           'records': [3, 3], 'shared': 3, 'papers': 3,
                                           'overlap': 1.0}])

    def test_first_ranks_of_each_pool(self):
        rows = [{'pool': p, 'rank': str(r), 'qid': q} for p, r, q in (
            ('A', 1, 'Q30'), ('A', 2, 'Q4'), ('A', 3, 'Q5'), ('B', 1, 'Q6'), ('B', 2, 'Q7'))]
        self.assertEqual(f.first_ranks(rows, {'A': 2, 'B': 1}), ['Q4', 'Q6', 'Q30'])

    def test_shared_names_are_counted_not_returned(self):
        def row(qid, value, category='vietnameseCandidate'):
            return {'qid': qid, 'value': value, 'category': category}
        rows = [row('Q1', 'Tên  một'), row('Q9', 'tên một'), row('Q1', 'tên một'),
                row('Q8', 'tên hai'), row('Q9', 'tên hai'), row('Q2', 'tên ba'),
                row('Q9', 'tên ba', 'asciiReview')]
        self.assertEqual(f.shared_names(rows, {'Q1', 'Q2'}), {
            'names': 3, 'sharedByTwoOrMoreOrganisms': 2, 'ofThoseTouchingAPilotTaxon': 1,
            'organismsToAddForThose': 1})

    def test_compound_names_come_from_the_export(self):
        rows = [{'structure_inchikey': key, 'structure_nameTraditional': name,
                 'structure_taxonomy_npclassifier_03class': cls} for key, name, cls in (
            (RUTIN, 'Rutin', 'Flavonols'), (OTHER, 'NA', ''), ('elsewhere', 'x', 'y'))]
        self.assertEqual(f.compound_fields(rows, [RUTIN, OTHER]),
                         ({RUTIN: 'Rutin', OTHER: ''}, {RUTIN: 'Flavonols', OTHER: ''}))


class TextTests(unittest.TestCase):
    def test_compound_must_be_a_whole_name(self):
        self.assertTrue(f.names_compound('contents of rutin, quercetin', 'Rutin'))
        self.assertFalse(f.names_compound('were scrutinized', 'Rutin'))
        self.assertFalse(f.names_compound('(-)-epicatechin was found', 'Catechin'))
        self.assertTrue(f.names_compound('(+)-catechin was found', 'Catechin'))
        self.assertTrue(f.names_compound('β-sitosterol (1)', '(-)-beta-Sitosterol'))
        self.assertTrue(f.names_compound('Glabrocoumarone A', 'glabrocoumarone a'))
        self.assertFalse(f.names_compound('glabrocoumarone B', 'glabrocoumarone a'))
        self.assertFalse(f.names_compound('anything', '()-'))

    def test_a_name_is_found_as_the_text_writes_it(self):
        def found(name, text):
            return (re.search(f.written(name), text, re.IGNORECASE) or [None])[0]
        self.assertEqual(found('(+)-beta-Amyrin', 'some β-amyrin'), 'β-amyrin')
        self.assertEqual(found('Nymphaeol A', 'nymphaeol-A (1)'), 'nymphaeol-A')
        self.assertEqual(found('(6)-Gingerol', 'the [6]-gingerol'), '[6]-gingerol')
        self.assertEqual(found('3-beta-Hydroxy', '3ß-hydroxy'), '3ß-hydroxy')
        self.assertIsNone(found('()-', 'anything'))

    def test_taxon_full_abbreviated_or_genus_only(self):
        name = 'Croton tiglium'
        for text in ('from Croton tiglium seeds', 'of C. tiglium', 'of C.tiglium', 'CROTON TIGLIUM'):
            self.assertEqual(f.names_taxon(text, name), 'species', text)
        self.assertEqual(f.names_taxon('three Croton species', name), 'genus')
        self.assertEqual(f.names_taxon('Crotonaldehyde and tiglium', name), '')
        self.assertEqual(f.names_taxon('Citrus aurantium peel', 'Citrus × aurantium'), 'species')

    def test_markup_and_inverted_index(self):
        self.assertEqual(f.strip_markup('<h4>Aim</h4>NF-&#954;B in <i>C</i>. <i>tiglium</i>'),
                         'Aim NF-κB in C. tiglium')
        self.assertEqual(f.from_inverted_index({'a': [0, 2], 'b': [1]}), 'a b a')
        self.assertEqual(f.from_inverted_index(None), '')

    def test_wilson(self):
        self.assertEqual(f.wilson(97, 100), [91.5, 99.0])   # LOTUS validation, by hand
        self.assertEqual(f.wilson(0, 10)[0], 0.0)


class ProbeTests(unittest.TestCase):
    def test_sample_is_seeded_and_only_about_occurrences(self):
        plan = small_plan()
        a, pool = f.sample_records(plan, NAMES, size=5, seed=1)
        self.assertEqual(pool, 7)
        self.assertEqual(a, f.sample_records(plan, NAMES, size=5, seed=1)[0])
        self.assertEqual({r['doi'] for r in a} - {'10.1/q7', '10.1/q8'}, set())

    def test_requests_send_only_dois(self):
        dois = [f'10.1/{i:03}' for i in range(60)] + ['10.1/a,b', '10.1/000', '']
        plan = f.probe_requests(dois)
        names = [n for n, _ in plan]
        self.assertEqual([n for n in names if n.startswith('openalex')],
                         ['openalex-00.json', 'openalex-01.json', 'openalex-odd-00.json'])
        self.assertEqual(sum(n.startswith('europepmc') for n in names), 3)
        first = parse_qs(urlparse(plan[0][1]).query)
        self.assertEqual(len(first['filter'][0].split('|')), 50)
        self.assertEqual(set(first), {'filter', 'per-page', 'select'})
        self.assertIn('10.1/a%2Cb', plan[2][1])

    def test_records_are_matched_against_both_sources(self):
        long = 'Rutin and other flavonoids were isolated from the seeds of Croton tiglium. ' * 2
        texts = f.abstracts({
            'openalex-00.json': {'results': [
                {'doi': 'https://doi.org/10.1/Q7', 'title': 'Seeds', 'abstract_inverted_index':
                 {w: [i] for i, w in enumerate(['short', 'text'])}}]},
            'openalex-odd-00.json': {},
            'europepmc-00.json': {'hitCount': 1, 'resultList': {'result': [
                {'doi': '10.1/q7', 'title': 'Seeds', 'abstractText': long}]}}})
        base = {'compound_name': 'Rutin', 'scientific_name': 'Croton tiglium', 'doi': '10.1/q7',
                'inchikey': RUTIN, 'reference': 'wikidata:Q7', 'taxon': 'wikidata:Q1'}
        records = [base, {**base, 'doi': '10.1/missing'}, {**base, 'doi': ''},
                   {**base, 'compound_name': 'x' * 40}]
        rows = f.match_records(records, texts, f.listed_species([], records))
        self.assertEqual([(r['abstract_openalex'], r['abstract_europepmc'], r['names_taxon'],
                           r['names_compound'], r['short_name']) for r in rows],
                         [(0, 1, 'species', 1, 1), (0, 0, '', 0, 1), (0, 0, '', 0, 1),
                          (0, 1, 'species', 0, 0)])
        s = f.summarize(rows)
        self.assertEqual((s['papers'], s['abstractInEither']['hits']), (2, 2))
        self.assertEqual(s['textNamesSpeciesAndCompound']['percent'], 25.0)
        self.assertEqual(s['sameAmongShortNamedCompoundsWithAnAbstract']['of'], 1)

    def test_text_that_names_only_a_listed_congener_is_flagged(self):
        # Shape of a real case: LOTUS lists three Citrus species for one compound and paper.
        def row(qid, name, paper='Q9'):
            return {'structure_inchikey': RUTIN, 'organism_name': name, 'organism_wikidata':
                    f'http://www.wikidata.org/entity/{qid}', 'reference_wikidata':
                    f'http://www.wikidata.org/entity/{paper}'}
        records = [{'compound_name': 'Rutin', 'doi': '10.1/c', 'inchikey': RUTIN,
                    'reference': 'wikidata:Q9', 'taxon': f'wikidata:{q}', 'scientific_name': n}
                   for q, n in (('Q1', 'Citrus deliciosa'), ('Q2', 'Citrus depressa'))]
        listed = f.listed_species(
            [row('Q1', 'Citrus deliciosa'), row('Q2', 'Citrus depressa'), row('Q4', 'Citrus'),
             row('Q3', 'Ricinus communis'), row('Q5', 'Citrus maxima', paper='Q8')], records)
        texts = {'10.1/c': {'openalex': ('Root barks of Citrus depressa', '')}}
        rows = f.match_records(records, texts, listed)
        self.assertEqual([(r['congeners_listed'], r['only_congener_in_text']) for r in rows],
                         [('Citrus depressa', 'Citrus depressa'), ('Citrus deliciosa', '')])
        self.assertEqual(f.summarize(rows)['textNamesOnlySuchACongener']['hits'], 1)

    def test_download_tries_again_after_a_lost_connection(self):
        waits, reset = [], ConnectionResetError()
        replies = [URLError(reset), reset, HTTPError('', 503, '', {}, None), b'{}']

        def opener(request, timeout):
            reply = replies.pop(0)
            if isinstance(reply, Exception):
                raise reply
            return io.BytesIO(reply)
        self.assertEqual(f.download('https://example.org', opener, waits.append), b'{}')
        self.assertEqual(waits, [5, 10, 20])
        replies = [URLError(reset)] * 9
        with self.assertRaises(URLError):
            f.download('https://example.org', opener, waits.append)
        self.assertEqual(len(replies), 9 - f.MAX_ATTEMPTS)
        replies = [HTTPError('', 403, '', {}, None)]
        with self.assertRaises(HTTPError):
            f.download('https://example.org', opener, waits.append)

    def test_incomplete_page_is_refused(self):
        with self.assertRaises(IntegrityError):
            f.abstracts({'europepmc-00.json': {'hitCount': 2, 'resultList': {'result': [{}]}}})


if __name__ == '__main__':
    unittest.main()
