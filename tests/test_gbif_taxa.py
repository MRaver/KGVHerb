import io
import json
import tempfile
import unittest
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

from vietherb_enrichment import gbif_taxa as gt
from vietherb_ontology.pipeline import IntegrityError

NOW = lambda: datetime(2026, 12, 14, tzinfo=timezone.utc)
NS = 'http://www.semanticweb.org/metruoi/ontologies/2017/2/VHO#'
SHEET = [
    {'pool': 'A', 'rank': '1', 'qid': 'Q1', 'organism_name': 'Euphorbia hirta', 'gbif_id': '3068937'},
    {'pool': 'B', 'rank': '1', 'qid': 'Q2', 'organism_name': 'Eichhornia crassipes', 'gbif_id': '2765940'},
    {'pool': 'B', 'rank': '2', 'qid': 'Q3', 'organism_name': 'Pontederia crassipes', 'gbif_id': '2765942'},
    {'pool': 'B', 'rank': '3', 'qid': 'Q4', 'organism_name': 'Annona muricata', 'gbif_id': ''},
]
VHO = [{'iri': NS + 'euphorbia', 'local': 'euphorbia', 'matchName': 'euphorbia', 'rankHeuristic': 'genus'},
       {'iri': NS + 'pontederiaceae', 'local': 'pontederiaceae', 'matchName': 'pontederiaceae',
        'rankHeuristic': 'family'},
       {'iri': NS + 'euphorbia_hira', 'local': 'euphorbia_hira', 'matchName': 'euphorbia hira',
        'rankHeuristic': 'species'}]
SPECIES = {
    '3068937': {'key': 3068937, 'canonicalName': 'Euphorbia hirta', 'taxonomicStatus': 'ACCEPTED',
                'genus': 'Euphorbia', 'family': 'Euphorbiaceae'},
    '2765940': {'key': 2765940, 'taxonomicStatus': 'SYNONYM', 'acceptedKey': 2765942,
                'accepted': 'Pontederia crassipes Mart.', 'genus': 'Pontederia',
                'family': 'Pontederiaceae'},
    '2765942': {'key': 2765942, 'canonicalName': 'Pontederia crassipes',
                'taxonomicStatus': 'ACCEPTED', 'genus': 'Pontederia', 'family': 'Pontederiaceae'},
}
MATCH = {
    'Euphorbia hirta': {'usageKey': 3068937, 'matchType': 'EXACT', 'status': 'ACCEPTED',
                        'genus': 'Euphorbia', 'family': 'Euphorbiaceae'},
    'Eichhornia crassipes': {'usageKey': 2765940, 'acceptedUsageKey': 2765942,
                             'matchType': 'EXACT', 'status': 'SYNONYM'},
    'Pontederia crassipes': {'usageKey': 2765942, 'matchType': 'EXACT', 'status': 'ACCEPTED'},
    'Annona muricata': {'usageKey': 5407273, 'matchType': 'EXACT', 'status': 'ACCEPTED',
                        'genus': 'Annona', 'family': 'Annonaceae'},
    'Euphorbia hira': {'usageKey': 3068937, 'matchType': 'FUZZY', 'confidence': 90,
                       'scientificName': 'Euphorbia hirta L.', 'status': 'ACCEPTED'},
}


class Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def api(calls):
    def opener(req, timeout):
        assert req.get_header('User-agent') == gt.USER_AGENT
        path = req.full_url[len(gt.API):]
        calls.append(path)
        if path.startswith('/dataset/'):
            body = {'title': 'GBIF Backbone Taxonomy', 'doi': '10.15468/39omei',
                    'pubDate': '2023-08-28', 'license': 'http://creativecommons.org/licenses/by/4.0/legalcode'}
        elif path.startswith('/species/match'):
            body = MATCH[urllib.parse.parse_qs(path.split('?', 1)[1])['name'][0]]
        else:
            body = SPECIES[path.rsplit('/', 1)[1]]
        return Resp(json.dumps(body).encode('utf-8'))
    return opener


class GbifTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raw, self.man = Path(self.tmp.name, 'raw'), Path(self.tmp.name, 'man')

    def tearDown(self):
        self.tmp.cleanup()

    def run_fetch(self, calls):
        reqs = gt.request_plan(SHEET, [t for t in VHO if t['rankHeuristic'] == 'species'])
        return gt.fetch('gbif-test', reqs, raw_root=self.raw, manifest_dir=self.man,
                        opener=api(calls), now=NOW, sleep=lambda s: None, pause=0)

    def test_request_plan_is_deterministic_and_skips_missing_keys(self):
        reqs = gt.request_plan(SHEET, [VHO[2]])
        names = [n for n, _ in reqs]
        self.assertEqual(names[0], 'backbone-dataset.json')
        self.assertEqual(sum(n.startswith('species-') for n in names), 3)  # Q4 has no key
        self.assertEqual(sum(n.startswith('match-Q') for n in names), 4)
        self.assertIn('match-vho-euphorbia_hira.json', names)
        self.assertEqual(reqs, gt.request_plan(SHEET, [VHO[2]]))

    def test_fetch_records_backbone_and_is_immutable(self):
        calls = []
        m = self.run_fetch(calls)
        self.assertEqual(m['backbone']['doi'], '10.15468/39omei')
        self.assertEqual(len(m['responses']), len(calls))
        with self.assertRaises(IntegrityError):
            self.run_fetch([])

    def test_resume_reuses_saved_responses(self):
        calls = []
        self.run_fetch(calls)
        (self.man / 'gbif-test.json').unlink()
        again = []
        self.run_fetch(again)
        self.assertEqual(again, [])

    def test_analyze_resolves_synonyms_groups_and_maps_to_vho(self):
        m = self.run_fetch([])
        profile, rows = gt.analyze(SHEET, gt.load_responses(m, raw_root=self.raw), VHO)
        by = {r['qid']: r for r in rows}
        self.assertEqual(by['Q2']['lotus_key_status'], 'SYNONYM')
        self.assertEqual((by['Q2']['resolution'], by['Q2']['resolved_key']), ('agree', 2765942))
        self.assertEqual((by['Q4']['resolution'], by['Q4']['resolved_key']), ('matchOnly', 5407273))
        self.assertEqual(profile['acceptedKeysSharedByMultipleTaxa'], {'2765942': ['Q2', 'Q3']})
        self.assertEqual(by['Q1']['vho_match_rank'], 'genus')
        self.assertEqual(by['Q1']['vho_iri'], NS + 'euphorbia')
        self.assertEqual(by['Q3']['vho_match_rank'], 'family')  # genus not in VHO
        self.assertEqual(by['Q4']['lotus_key_status'], 'NO_LOTUS_GBIF_ID')
        self.assertEqual(by['Q4']['vho_match_rank'], '')
        self.assertEqual(profile['tally']['resolution:agree'], 3)
        self.assertEqual(profile['tally']['resolution:matchOnly'], 1)
        self.assertEqual(profile['needsReview'], [])
        hira = profile['vhoSpecies'][0]
        self.assertEqual((hira['vhoLocal'], hira['matchType'], hira['usageKey']),
                         ('euphorbia_hira', 'FUZZY', 3068937))

    def test_tampered_response_is_detected(self):
        m = self.run_fetch([])
        (self.raw / 'gbif-test' / 'match-Q1.json').write_text('{}', encoding='utf-8')
        with self.assertRaises(IntegrityError):
            gt.load_responses(m, raw_root=self.raw)


    def test_resolution_policy_sends_disagreements_to_review(self):
        acc = {'key': 1, 'taxonomicStatus': 'ACCEPTED', 'genus': 'G', 'family': 'F'}
        syn_other = {'key': 2, 'taxonomicStatus': 'HETEROTYPIC_SYNONYM', 'acceptedKey': 9}
        doubtful = {'key': 3, 'taxonomicStatus': 'DOUBTFUL'}
        exact = {'matchType': 'EXACT', 'status': 'ACCEPTED', 'usageKey': 1, 'genus': 'G',
                 'family': 'F'}
        higher = {'matchType': 'HIGHERRANK', 'status': 'ACCEPTED', 'usageKey': 77}
        fuzzy = {'matchType': 'FUZZY', 'status': 'ACCEPTED', 'usageKey': 1}
        self.assertEqual(gt.resolve(acc, exact), ('agree', 1, 'G', 'F'))
        self.assertEqual(gt.resolve(syn_other, exact)[0], 'conflict')  # homonym picked by LOTUS
        self.assertEqual(gt.resolve(syn_other, higher)[0], 'lotusOnly')  # genus key ignored
        self.assertEqual(gt.resolve(doubtful, exact), ('matchOnly', 1, 'G', 'F'))
        self.assertEqual(gt.resolve(None, exact)[0], 'matchOnly')
        self.assertEqual(gt.resolve(None, fuzzy)[0], 'unresolved')  # fuzzy never auto-accepted
        self.assertEqual(gt.resolve(acc, fuzzy)[0], 'lotusOnly')

if __name__ == '__main__':
    unittest.main()
