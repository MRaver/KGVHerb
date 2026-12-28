import io
import json
import tempfile
import unittest
import urllib.error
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
VHO = [{'iri': NS + 'euphorbia', 'local': 'euphorbia', 'matchName': 'euphorbia', 'rankHeuristic': 'genus',
        'family': 'euphorbiaceae', 'labels': []},
       {'iri': NS + 'pontederiaceae', 'local': 'pontederiaceae', 'matchName': 'pontederiaceae',
        'rankHeuristic': 'family', 'family': 'pontederiaceae', 'labels': []},
       # misspelt local name; VHO's own label carries the accepted spelling
       {'iri': NS + 'euphorbia_hira', 'local': 'euphorbia_hira', 'matchName': 'euphorbia hira',
        'rankHeuristic': 'species', 'family': 'euphorbiaceae',
        'labels': [('cỏ sữa lá lớn', 'vn'), ('euphorbia hirta', 'en')]}]
SPECIES = {
    '3068937': {'key': 3068937, 'canonicalName': 'Euphorbia hirta', 'taxonomicStatus': 'ACCEPTED',
                'species': 'Euphorbia hirta', 'genus': 'Euphorbia', 'family': 'Euphorbiaceae'},
    '2765940': {'key': 2765940, 'taxonomicStatus': 'SYNONYM', 'acceptedKey': 2765942,
                'accepted': 'Pontederia crassipes Mart.', 'species': 'Pontederia crassipes',
                'genus': 'Pontederia', 'family': 'Pontederiaceae'},
    '2765942': {'key': 2765942, 'canonicalName': 'Pontederia crassipes',
                'taxonomicStatus': 'ACCEPTED', 'species': 'Pontederia crassipes',
                'genus': 'Pontederia', 'family': 'Pontederiaceae'},
}
MATCH = {
    'Euphorbia hirta': {'usageKey': 3068937, 'matchType': 'EXACT', 'status': 'ACCEPTED',
                        'species': 'Euphorbia hirta', 'genus': 'Euphorbia', 'family': 'Euphorbiaceae'},
    'Eichhornia crassipes': {'usageKey': 2765940, 'acceptedUsageKey': 2765942,
                             'matchType': 'EXACT', 'status': 'SYNONYM'},
    'Pontederia crassipes': {'usageKey': 2765942, 'matchType': 'EXACT', 'status': 'ACCEPTED'},
    'Annona muricata': {'usageKey': 5407273, 'matchType': 'EXACT', 'status': 'ACCEPTED',
                        'species': 'Annona muricata', 'genus': 'Annona', 'family': 'Annonaceae'},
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

    def test_lost_connection_is_retried(self):
        calls, good = [], api([])

        def flaky(req, timeout):
            calls.append(req)
            if len(calls) == 1:
                raise urllib.error.URLError(ConnectionResetError())
            return good(req, timeout)
        self.assertIn(b'GBIF Backbone', gt._get('/dataset/x', flaky, lambda s: None))
        self.assertEqual(len(calls), 2)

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
        # species level through the VHO label; the IRI is VHO's own, unchanged
        self.assertEqual((by['Q1']['vho_match_rank'], by['Q1']['vho_iri']),
                         ('species', NS + 'euphorbia_hira'))
        self.assertIn('VHO rdfs:label "euphorbia hirta"@en', by['Q1']['vho_method'])
        self.assertIn('VHO family euphorbiaceae == backbone family', by['Q1']['vho_method'])
        self.assertEqual(by['Q1']['gbif_species'], 'Euphorbia hirta')
        self.assertEqual(by['Q3']['vho_match_rank'], 'family')  # genus not in VHO
        self.assertEqual(by['Q2']['gbif_species'], 'Pontederia crassipes')  # accepted, via synonym
        self.assertEqual(by['Q4']['lotus_key_status'], 'NO_LOTUS_GBIF_ID')
        self.assertEqual(by['Q4']['vho_match_rank'], '')
        self.assertEqual(profile['tally']['vhoMapping:species'], 1)
        self.assertEqual(profile['vhoMappingRefusals'], [])
        self.assertEqual({r['vho_refused'] for r in rows}, {''})
        self.assertEqual(profile['tally']['resolution:agree'], 3)
        self.assertEqual(profile['tally']['resolution:matchOnly'], 1)
        self.assertEqual(profile['needsReview'], [])
        hira = profile['vhoSpecies'][0]
        self.assertEqual((hira['vhoLocal'], hira['matchType'], hira['usageKey']),
                         ('euphorbia_hira', 'FUZZY', 3068937))

    def test_fetch_reuses_identical_requests_of_a_finished_snapshot(self):
        first = self.run_fetch([])
        sheet2 = SHEET + [{'pool': 'B', 'rank': '4', 'qid': 'Q5',
                           'organism_name': 'Annona muricata', 'gbif_id': ''}]
        calls = []
        m = gt.fetch('gbif-test2', gt.request_plan(sheet2, [VHO[2]]), raw_root=self.raw,
                     manifest_dir=self.man, opener=api(calls), now=NOW, sleep=lambda s: None,
                     pause=0, reuse_from='gbif-test')
        # only the backbone record (always fresh) and the new taxon reach the API
        self.assertEqual(len(calls), 2)
        self.assertTrue(calls[0].startswith('/dataset/'))
        self.assertIn('Annona+muricata', calls[1])
        old = {e['file']: e for e in first['responses']}
        reused = [e for e in m['responses'] if 'reusedFrom' in e]
        self.assertEqual(len(reused), len(m['responses']) - 2)
        self.assertTrue(all(e['reusedFrom'] == 'gbif-test' and e['sha256'] == old[e['file']]['sha256']
                            and e['retrievedUtc'] == old[e['file']]['retrievedUtc'] for e in reused))
        self.assertEqual(m['reusedFrom'], 'gbif-test')
        self.assertEqual(len(gt.load_responses(m, raw_root=self.raw)), len(m['responses']))

    def test_reuse_is_refused_when_the_backbone_changed(self):
        self.run_fetch([])

        def newer_backbone(req, timeout):
            if '/dataset/' in req.full_url:
                return Resp(json.dumps({'title': 'GBIF Backbone Taxonomy', 'doi': '10.15468/39omei',
                                        'pubDate': '2026-12-01'}).encode('utf-8'))
            return api([])(req, timeout)
        with self.assertRaises(IntegrityError):
            gt.fetch('gbif-test3', gt.request_plan(SHEET, [VHO[2]]), raw_root=self.raw,
                     manifest_dir=self.man, opener=newer_backbone, now=NOW,
                     sleep=lambda s: None, pause=0, reuse_from='gbif-test')

    def test_tampered_response_is_detected(self):
        m = self.run_fetch([])
        (self.raw / 'gbif-test' / 'match-Q1.json').write_text('{}', encoding='utf-8')
        with self.assertRaises(IntegrityError):
            gt.load_responses(m, raw_root=self.raw)


    def test_vho_mapping_refuses_a_homonym_from_another_family(self):
        # VHO anabaena: plant genus under euphorbiaceae (Anabaena A.Juss.; GBIF:
        # synonym of Romanoa Trevis.). A backbone record of the cyanobacterium
        # Anabaena (Nostocaceae) has the same spelling and must not map to it.
        vho = [{'iri': NS + 'anabaena', 'local': 'anabaena', 'matchName': 'anabaena',
                'rankHeuristic': 'genus', 'family': 'euphorbiaceae', 'labels': []}]
        mapping, refused = gt.map_to_vho(gt.vho_index(vho), 'agree',
                                         {'species': 'Anabaena flos-aquae', 'genus': 'Anabaena',
                                          'family': 'Nostocaceae'})
        self.assertEqual(mapping['vhoIri'], '')
        self.assertEqual(refused, ['genus anabaena: VHO family euphorbiaceae '
                                   '!= backbone family Nostocaceae'])
        # no family above the VHO class: cannot be checked, so refused too
        vho[0]['family'] = ''
        mapping, refused = gt.map_to_vho(gt.vho_index(vho), 'agree',
                                         {'genus': 'Anabaena', 'family': 'Euphorbiaceae'})
        self.assertEqual((mapping['vhoIri'], len(refused)), ('', 1))
        self.assertIn('VHO family unknown', refused[0])

    def test_vho_mapping_falls_back_and_refuses_ambiguous_names(self):
        vho = [dict(VHO[0]),
               {'iri': NS + 'a', 'local': 'a', 'matchName': 'euphorbia x', 'rankHeuristic': 'species',
                'family': 'euphorbiaceae', 'labels': []},
               {'iri': NS + 'b', 'local': 'b', 'matchName': 'euphorbia y', 'rankHeuristic': 'species',
                'family': 'euphorbiaceae', 'labels': [('Euphorbia x', 'en')]}]
        mapping, refused = gt.map_to_vho(gt.vho_index(vho), 'agree',
                                         {'species': 'Euphorbia x', 'genus': 'Euphorbia',
                                          'family': 'Euphorbiaceae'})
        self.assertEqual((mapping['matchRank'], mapping['vhoIri']), ('genus', NS + 'euphorbia'))
        self.assertEqual(refused, ['species Euphorbia x: matches 2 VHO classes'])

    def test_vho_family_mapping_uses_conserved_alternative_names(self):
        vho = [{'iri': NS + 'compositae', 'local': 'compositae', 'matchName': 'compositae',
                'rankHeuristic': 'family', 'family': 'compositae', 'labels': []}]
        mapping, refused = gt.map_to_vho(gt.vho_index(vho), 'agree',
                                         {'species': 'Ageratum conyzoides', 'genus': 'Ageratum',
                                          'family': 'Asteraceae'})
        self.assertEqual((mapping['matchRank'], mapping['vhoIri'], refused),
                         ('family', NS + 'compositae', []))
        self.assertIn('VHO local name compositae (ICN Art. 18.5 family name; nom. alt. asteraceae)',
                      mapping['method'])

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
