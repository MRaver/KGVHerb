import dataclasses
import unittest
from unittest import mock

from test_graph_questions import (CROTIN, EUPHORBIACEAE, FLAVONOLS, Q1, Q2, Q3, QUERCETIN, RUTIN, ontology,
                                  small_plan)
from vietherb_benchmark import evaluate as ev
from vietherb_benchmark import graph_questions as gq
from vietherb_benchmark.lookup import Linker, answer_lookup, look_up
from vietherb_enrichment.vho_taxa import VHO_NS

OTHER = {Q1: ['Tiglium officinale Klotzsch', 'Croton argyratus Auct.'], Q3: ['Ricinus × hybridus Besser']}


class LookupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.above = small_plan(), gq.ancestors(ontology())
        cls.facts = gq.Facts(cls.plan, cls.above)
        cls.link = Linker(cls.facts, OTHER)

    def test_names_in_a_text(self):
        for text, expected in (
                ('Cây croton tiglium có β-carotene không?', {'taxa': [{Q1}]}),
                ('Tiglium officinale và Ricinus hybridus', {'taxa': [{Q1}, {Q3}]}),
                ('Croton argyratus', {'taxa': [{Q2}]}),     # its own name before a synonym of Q1
                ('Croton argyrat', {'classes': [{VHO_NS + 'croton'}]}),     # the genus is a VHO class
                ('rutinoside', {}),
                ('RUTIN, quercetin', {'compounds': [{RUTIN}, {QUERCETIN}]}),
                ('nhóm flavonols', {'classes': [{FLAVONOLS, VHO_NS + 'flavonols'}]}),
                ('bài https://doi.org/10.1/A).', {}), ('', {})):
            self.assertEqual(self.link(text), expected, text)

    def test_the_longest_name_wins(self):
        facts = gq.Facts(self.plan, self.above)
        facts.name.update({RUTIN: 'Caffeic acid methyl ester', QUERCETIN: 'Caffeic acid', CROTIN: 'beta-Crotin'})
        link = Linker(facts)
        self.assertEqual(link('caffeic acid methyl ester, caffeic acid và β-crotin'),
                         {'compounds': [{RUTIN}, {QUERCETIN}, {CROTIN}]})

    def test_a_doi_is_found_with_the_punctuation_around_it(self):
        facts = gq.Facts(self.plan, self.above)
        facts.doi = {'wikidata:Q7': '10.1016/S0031-9422(94)00500-2', 'wikidata:Q8': '10.1002/(sici)1-2'}
        link = Linker(facts)
        for text, expected in (('Bài 10.1016/s0031-9422(94)00500-2?', 'wikidata:Q7'),
                               ('(https://doi.org/10.1002/(SICI)1-2).', 'wikidata:Q8')):
            self.assertEqual(link(text), {'papers': [{expected}]}, text)
        self.assertEqual(link('10.1016/unknown'), {})

    def questions(self):
        """Every candidate of the small plan; its DOI is too short to be one, so it gets another."""
        facts = gq.Facts(self.plan, self.above)
        facts.doi = {'wikidata:Q7': '10.1016/a'}
        small = dataclasses.replace(gq.TEMPLATES['G5'], sizes=(2, 50))
        with mock.patch.dict(gq.TEMPLATES, G5=small), mock.patch.object(gq, 'MIN_FAMILY', 3):
            return facts, [ev.as_question(f'{t}-{i}', t, p, p[gq.TEMPLATES[t].about], facts)
                           for t, ps in facts.candidates().items() for i, p in enumerate(ps)]

    def test_it_answers_every_type_whose_answer_touches_all_the_names(self):
        facts, questions = self.questions()
        self.assertEqual({q['type'] for q in questions}, set(gq.TEMPLATES))
        names = ev.Names({c: facts.name[c] for c in facts.of_compound if c in facts.name},
                         {t: (facts.name[t], ()) for t in facts.of_taxon}, facts.doi)
        out = ev.summarize(ev.score_all(questions, answer_lookup(questions, facts), names), questions)
        for type_ in set(gq.TEMPLATES) - {'G6'}:
            self.assertEqual(out[type_]['f1'], 1.0, type_)
            self.assertIn(out[type_]['citationPrecision'], (1.0, None), type_)
        # G6 asks what the papers of rutin in Q1 also report: quercetin and CROTIN. The lookup
        # takes every compound of Q1, rutin too.
        self.assertEqual((out['G6']['precision'], out['G6']['recall']), (0.667, 1.0))

    def test_nothing_to_start_from_is_no_answer(self):
        texts = ('Theo KGVHerb, cây Rosa canina có những chất nào?', 'Có bao nhiêu chất?',
                 'Những cây nào thuộc họ euphorbiaceae?')
        got = answer_lookup([{'id': t, 'question': t} for t in texts], self.facts)
        self.assertEqual([r['answer'] for r in got], [None] * 3)

    def test_a_record_of_the_paper_that_is_named(self):
        facts, _ = self.questions()
        text = 'Bài báo 10.1016/a ghi nhận những chất nào trong cây Croton tiglium?'
        self.assertEqual(look_up(text, facts, Linker(facts)),
                         {RUTIN: {'wikidata:Q7'}, QUERCETIN: {'wikidata:Q7'}})
        text = 'Những cây nào thuộc họ euphorbiaceae có chất Quercetin?'
        self.assertEqual(set(look_up(text, facts, Linker(facts))), {Q1, Q2, Q3})
        self.assertIn(EUPHORBIACEAE, facts.vho[Q3])


if __name__ == '__main__':
    unittest.main()
