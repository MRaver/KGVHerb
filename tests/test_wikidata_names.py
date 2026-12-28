import io
import json
import tempfile
import unittest
import urllib.error
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

from vietherb_enrichment import wikidata_names as wn
from vietherb_ontology.pipeline import IntegrityError

NOW = lambda: datetime(2026, 12, 14, tzinfo=timezone.utc)
E = wn.ENTITY_PREFIX


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def sparql_json(rows):
    return json.dumps({'head': {'vars': ['item', 'kind', 'value']}, 'results': {'bindings': [
        {'item': {'type': 'uri', 'value': E + q}, 'kind': {'type': 'literal', 'value': k},
         'value': {'type': 'literal', 'value': v}} for q, k, v in rows]}}).encode('utf-8')


def frozen(org, ref, inchikey, name):
    return {'organism_wikidata': E + org, 'reference_wikidata': ref,
            'structure_inchikey': inchikey, 'organism_name': name}


def meta(org, kingdom, family, genus='', species='', gbif=''):
    return {'organism_wikidata': E + org, 'organism_taxonomy_02kingdom': kingdom,
            'organism_taxonomy_06family': family, 'organism_taxonomy_08genus': genus,
            'organism_taxonomy_09species': species, 'organism_taxonomy_gbifid': gbif}


def cand(name, family, genus=None, refs=1, structs=1):
    return {'organismName': name, 'family': family, 'genus': genus, 'species': name,
            'gbifid': None, 'references': refs, 'structures': structs}


class QueryTests(unittest.TestCase):
    def test_qid_from_uri_accepts_entity_uri_and_bare_qid(self):
        self.assertEqual(wn.qid_from_uri(E + 'Q42'), 'Q42')
        self.assertEqual(wn.qid_from_uri('Q7'), 'Q7')
        for bad in ('P31', 'Q0', 'Q1 }', E + 'L5', ''):
            with self.assertRaises(IntegrityError):
                wn.qid_from_uri(bad)

    def test_build_query_interpolates_only_validated_qids(self):
        q = wn.build_query(['Q1', 'Q23'])
        self.assertIn('VALUES ?item { wd:Q1 wd:Q23 }', q)
        self.assertNotIn('__VALUES__', q)
        with self.assertRaises(IntegrityError):
            wn.build_query(['Q1', 'Q2 } ; DROP'])
        with self.assertRaises(IntegrityError):
            wn.build_query([])


class CandidateTests(unittest.TestCase):
    def test_plants_only_counts_from_frozen_taxonomy_from_metadata(self):
        fr = [frozen('Q1', 'R1', 'AAA', 'Ricinus communis'),
              frozen('Q1', 'R2', 'AAA', 'Ricinus communis'),
              frozen('Q1', 'R2', 'BBB', 'Ricinus communis'),
              frozen('Q2', 'R1', 'CCC', 'Aspergillus niger'),
              frozen('Q3', 'R3', 'DDD', 'Unplaced thing')]
        md = [meta('Q1', 'Archaeplastida', 'Euphorbiaceae', 'Ricinus', 'Ricinus communis', '1'),
              meta('Q1', 'Archaeplastida', 'NA', 'NA'),
              meta('Q2', 'Fungi', 'Aspergillaceae'),
              meta('Q9', 'Archaeplastida', 'NotInFrozen')]  # metadata-only: ignored
        c, excluded = wn.plant_candidates(fr, md)
        self.assertEqual(list(c), ['Q1'])
        self.assertEqual((c['Q1']['references'], c['Q1']['structures']), (2, 2))
        self.assertEqual(c['Q1']['family'], 'Euphorbiaceae')
        self.assertEqual(excluded, {'Fungi': 1, 'NO_METADATA_KINGDOM': 1})


class FetchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.raw, self.man = base / 'raw', base / 'manifests'
        self.sleeps = []

    def tearDown(self):
        self.tmp.cleanup()

    def opener(self, calls, fail_first=None):
        def _open(request, timeout):
            assert request.get_header('User-agent') == wn.USER_AGENT
            sent = urllib.parse.parse_qs(request.data.decode('utf-8'))['query'][0]
            calls.append(sent)
            if fail_first and len(calls) == 1:
                raise urllib.error.HTTPError(request.full_url, fail_first, 'busy',
                                             {'Retry-After': '7'}, None)
            qids = [t[3:] for t in sent.split('VALUES ?item { ')[1].split(' }')[0].split()]
            return FakeResponse(sparql_json([(q, 'taxonName', 'X ' + q) for q in qids]))
        return _open

    def run_fetch(self, qids, calls, **kw):
        return wn.fetch('snap-1', qids, raw_root=self.raw, manifest_dir=self.man,
                        input_info={'files': {}}, opener=self.opener(calls, **kw), now=NOW,
                        sleep=self.sleeps.append, batch_size=2, pause=0)

    def test_fetch_batches_and_records_hashes(self):
        calls = []
        m = self.run_fetch(['Q1', 'Q2', 'Q3'], calls)
        self.assertEqual(len(calls), 2)
        self.assertEqual([b['qids'] for b in m['batches']], [2, 1])
        self.assertEqual(m['queryTemplateSha256'], wn.sha256_text(wn.QUERY_TEMPLATE))
        self.assertEqual(m['license'], 'CC0-1.0')
        self.assertTrue((self.man / 'snap-1.json').exists())
        self.assertNotIn('headers', m)  # response headers echo the client IP
        records = wn.load_snapshot(m, raw_root=self.raw)
        self.assertEqual(sorted(r[0] for r in records), ['Q1', 'Q2', 'Q3'])

    def test_finished_snapshot_is_immutable(self):
        self.run_fetch(['Q1'], [])
        with self.assertRaises(IntegrityError):
            self.run_fetch(['Q1'], [])

    def test_resume_reuses_verified_batches(self):
        calls = []
        self.run_fetch(['Q1', 'Q2', 'Q3'], calls)
        (self.man / 'snap-1.json').unlink()  # simulate interruption before the manifest
        self.run_fetch(['Q1', 'Q2', 'Q3'], calls)
        self.assertEqual(len(calls), 2)

    def test_resume_rejects_tampered_batch_or_other_qids(self):
        self.run_fetch(['Q1', 'Q2'], [])
        (self.man / 'snap-1.json').unlink()
        with self.assertRaises(IntegrityError):
            self.run_fetch(['Q1', 'Q5'], [])
        (self.raw / 'snap-1' / 'batch-0001.json').write_bytes(b'{}')
        with self.assertRaises(IntegrityError):
            self.run_fetch(['Q1', 'Q2'], [])

    def test_retry_honours_retry_after(self):
        calls = []
        self.run_fetch(['Q1'], calls, fail_first=429)
        self.assertEqual(len(calls), 2)
        self.assertIn(7, self.sleeps)

    def test_truncated_stream_and_lost_connection_are_retried(self):
        import http.client
        calls = []
        good = self.opener(calls)

        def flaky(request, timeout):
            if not calls:
                calls.append('truncated')
                raise http.client.IncompleteRead(b'{"head"')
            if len(calls) == 1:
                calls.append('reset while connecting')
                raise urllib.error.URLError(ConnectionResetError())
            return good(request, timeout)
        m = wn.fetch('snap-1', ['Q1'], raw_root=self.raw, manifest_dir=self.man,
                     input_info={}, opener=flaky, now=NOW, sleep=self.sleeps.append, pause=0)
        self.assertEqual(len(calls), 3)
        self.assertEqual(m['batches'][0]['qids'], 1)

    def test_malformed_response_is_not_kept(self):
        def bad(request, timeout):
            return FakeResponse(b'{"error": "nope"}')
        with self.assertRaises(IntegrityError):
            wn.fetch('snap-1', ['Q1'], raw_root=self.raw, manifest_dir=self.man,
                     input_info={}, opener=bad, now=NOW, sleep=self.sleeps.append, pause=0)
        self.assertFalse((self.raw / 'snap-1' / 'batch-0001.json').exists())

    def test_load_snapshot_detects_modified_batch(self):
        m = self.run_fetch(['Q1'], [])
        (self.raw / 'snap-1' / 'batch-0001.json').write_bytes(sparql_json([]))
        with self.assertRaises(IntegrityError):
            wn.load_snapshot(m, raw_root=self.raw)


class AnalyzeTests(unittest.TestCase):
    def setUp(self):
        self.candidates = {
            'Q1': cand('Annona muricata', 'Annonaceae', 'Annona', refs=5),
            'Q2': cand('Asimina triloba', 'Annonaceae', 'Asimina', refs=9),
            'Q3': cand('Ricinus communis', 'Euphorbiaceae', 'Ricinus', refs=7),
            'Q4': cand('Euphorbia hirta', 'Euphorbiaceae', 'Euphorbia', refs=8),
            'Q5': cand('Euphorbia thymifolia', 'Euphorbiaceae', 'Euphorbia', refs=2),
            'Q6': cand('Gone missing', 'Euphorbiaceae', 'Euphorbia'),
        }
        self.records = [
            ('Q1', 'taxonName', 'Annona muricata'), ('Q1', 'label@vi', 'Mãng cầu Xiêm'),
            ('Q1', 'viwiki', 'Mãng cầu xiêm'), ('Q1', 'label@mul', 'Annona muricata'),
            ('Q2', 'taxonName', 'Asimina triloba'), ('Q2', 'label@vi', 'Asimina triloba'),
            ('Q2', 'viwiki', 'Asimina triloba (thực vật)'),
            ('Q3', 'taxonName', 'Ricinus communis'), ('Q3', 'label@vi', 'Thầu dầu'),
            ('Q3', 'P1843@vi', 'Đu đủ tía'),
            ('Q4', 'taxonName', 'Euphorbia hirta'), ('Q4', 'label@vi', 'Cỏ sữa lá lớn'),
            ('Q4', 'altLabel@vi', 'cỏ sữa'),
            ('Q5', 'taxonName', 'Euphorbia thymifolia'), ('Q5', 'altLabel@vi', 'Cỏ  sữa'),
            ('Q5', 'redirect', E + 'Q99'),
        ]
        self.vho = [{'matchName': 'euphorbiaceae', 'rankHeuristic': 'family'},
                    {'matchName': 'euphorbia', 'rankHeuristic': 'genus'}]

    def test_categories_and_coverage(self):
        p, rows = wn.analyze(self.candidates, self.records, self.vho)
        c = p['candidates']
        self.assertEqual(c['items'], 6)
        self.assertEqual(c['anyVietnameseTagged'], 5)
        self.assertEqual(c['has:vietnameseCandidate'], 4)  # Q2 only has Latin copies
        self.assertEqual(c['onlyLatinCopies'], 1)
        self.assertEqual(c['noRecords'], 1)
        self.assertEqual(c['redirected'], 1)
        self.assertEqual(c['vietnameseCandidate:P1843@vi'], 1)
        cats = {(r['qid'], r['value']): r['category'] for r in rows}
        self.assertEqual(cats[('Q2', 'Asimina triloba (thực vật)')], 'latinCopy')
        self.assertEqual(cats[('Q3', 'Thầu dầu')], 'vietnameseCandidate')
        self.assertEqual(p['nameValues']['total'], 9)
        self.assertEqual(p['nameValues']['byCategory']['latinCopy'], 2)

    def test_categorize_rank_words_and_ascii(self):
        latin = {'panax ginseng'}
        self.assertEqual(wn.categorize('panax ginseng', latin), 'latinCopy')
        self.assertEqual(wn.categorize('chi sâm', latin), 'rankPrefixed')
        self.assertEqual(wn.categorize('họ thầu dầu', latin), 'rankPrefixed')
        self.assertEqual(wn.categorize('phân họ đậu', latin), 'rankPrefixed')
        self.assertEqual(wn.categorize('panax schinseng', latin), 'asciiReview')
        self.assertEqual(wn.categorize('nhân sâm', latin), 'vietnameseCandidate')
        self.assertEqual(wn.categorize('chè', latin), 'vietnameseCandidate')  # not a rank word

    def test_ambiguity_uses_normalized_names(self):
        p, _ = wn.analyze(self.candidates, self.records, self.vho)
        amb = p['ambiguity']
        self.assertEqual(amb['namesOnMultipleItems'], 1)
        self.assertEqual(amb['top'][0]['name'], 'cỏ sữa')
        self.assertEqual(amb['top'][0]['items'], ['Q4', 'Q5'])
        self.assertEqual(amb['itemsSharingAName'], 2)

    def test_focus_split_vho_subsets_and_ranking(self):
        p, _ = wn.analyze(self.candidates, self.records, self.vho)
        self.assertEqual(p['focusFamily']['items'], 4)
        self.assertEqual(p['otherFamilies']['items'], 2)
        self.assertEqual(p['vhoMatchedGenera']['items'], 3)
        top = p['focusTopWithVietnameseCandidate']
        self.assertEqual([t['qid'] for t in top], ['Q4', 'Q3', 'Q5'])  # by references
        self.assertEqual(top[0]['ambiguousNames'], ['cỏ sữa'])
        self.assertEqual([t['qid'] for t in p['focusTopWithoutVietnameseCandidate']], ['Q6'])
        self.assertEqual(p['otherTopWithVietnameseCandidate'][0]['vietnameseCandidate'],
                         ['mãng cầu xiêm'])

    def test_ambiguity_type_separates_rank_collisions(self):
        genus = cand('Tagetes', 'Asteraceae', 'Tagetes')
        species = cand('Tagetes erecta', 'Asteraceae', 'Tagetes')
        family = cand('Rubiaceae', 'Rubiaceae')
        coffea = cand('Coffea', 'Rubiaceae', 'Coffea')
        self.assertEqual(wn.ambiguity_type([genus, species]), 'rankCollision')
        self.assertEqual(wn.ambiguity_type([coffea, family]), 'rankCollision')
        self.assertEqual(wn.ambiguity_type([cand('Fragaria', 'Rosaceae', 'Fragaria'),
                                            cand('Morus', 'Moraceae', 'Morus')]), 'distinctTaxa')
        p, _ = wn.analyze(self.candidates, self.records, self.vho)
        self.assertEqual(p['ambiguity']['byType'], {'distinctTaxa': 1})
        self.assertEqual(p['ambiguity']['top'][0]['type'], 'distinctTaxa')

    def test_norm_is_nfc_whitespace_and_case_insensitive(self):
        decomposed = 'Cà phê'  # 'Cà phê' in NFD
        self.assertEqual(wn.norm(decomposed), wn.norm('cà  PHÊ'))
        self.assertEqual(wn.norm_title('Sen (thực vật)'), 'sen')


if __name__ == '__main__':
    unittest.main()
