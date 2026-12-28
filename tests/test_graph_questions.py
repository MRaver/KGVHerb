import dataclasses
import re
import string
import unittest
from unittest import mock

from rdflib import RDFS, Graph, URIRef

from vietherb_benchmark import graph_questions as gq
from vietherb_enrichment.vho_taxa import VHO_NS
from vietherb_layer2.model import Builder
from vietherb_ontology.pipeline import IntegrityError

RUTIN, RUTIN_FLAT = 'IKGXIBQEEMLURG-NVPNHPEKSA-N', 'IKGXIBQEEMLURG-UHFFFAOYSA-N'
QUERCETIN, CROTIN = 'REFJWTPEDVJJIY-UHFFFAOYSA-N', 'AAAAAAAAAAAAAA-BBBBBBBBBB-N'
Q1, Q2, Q3 = 'wikidata:Q1', 'wikidata:Q2', 'wikidata:Q3'
EUPHORBIACEAE, FLAVONOIDS = VHO_NS + 'euphorbiaceae', VHO_NS + 'flavonoids'
FLAVONOLS = 'npclassifier:class:Flavonols'


def ontology():
    g = Graph()
    for child, parent in (('croton', 'euphorbiaceae'), ('euphorbiaceae', 'plantae_family'),
                          ('flavonols', 'flavonoids'), ('flavonoids', 'phytochemical_classification'),
                          ('phytochemical_classification', 'metabolite')):
        g.add((URIRef(VHO_NS + child), RDFS.subClassOf, URIRef(VHO_NS + parent)))
    return g


def small_plan(second_label=None, mapped=('Q1', 'Q2', 'Q3')):
    """Q1 and Q2 are Croton (genus class), Q3 is mapped to the family only."""
    b = Builder()
    src = b.source('lotus', '1', 'CC-BY-4.0', 'a' * 64)
    row = iter(range(1000))

    def state(type_, subject, obj, cites=None):
        b.evidence(b.assertion(type_, subject, obj), src, {'row': next(row)},
                   'database-aggregation', 'source-asserted', cites_key=cites)
    taxa = {q: b.taxon('wikidata', q, scientificName=n) for q, n in
            (('Q1', 'Croton tiglium'), ('Q2', 'Croton argyratus'), ('Q3', 'Ricinus communis'))}
    papers = {'Q7': b.entity('Reference', 'wikidata:Q7', doi=['10.1/a']),
              'Q8': b.entity('Reference', 'wikidata:Q8', doi=[])}
    compound = {k: b.entity('Compound', k) for k in (RUTIN, RUTIN_FLAT, QUERCETIN, CROTIN)}
    for key, taxon, paper in ((RUTIN, 'Q1', 'Q7'), (RUTIN, 'Q1', 'Q8'), (RUTIN, 'Q2', 'Q7'),
                              (RUTIN_FLAT, 'Q3', 'Q7'), (QUERCETIN, 'Q1', 'Q7'),
                              (QUERCETIN, 'Q2', 'Q7'), (QUERCETIN, 'Q3', 'Q8'), (CROTIN, 'Q1', 'Q8')):
        state('FOUND_IN', compound[key], taxa[taxon], papers[paper])
    for key, name in ((RUTIN, 'Rutin'), (QUERCETIN, 'Quercetin'), (CROTIN, 'x' * 31)):
        state('HAS_COMPOUND_NAME', compound[key], b.entity('CompoundName', name, text=name))
    flavonols = b.chemical_class('class', 'Flavonols')
    for key in (RUTIN, QUERCETIN):
        state('HAS_CHEMICAL_CLASS', compound[key], flavonols)
    if second_label:
        state('HAS_CHEMICAL_CLASS', compound[QUERCETIN], b.chemical_class(*second_label))
    state('CLASS_MAPPED_TO', flavonols, b.vho_class(VHO_NS + 'flavonols'))
    for q, cls in (('Q1', 'croton'), ('Q2', 'croton'), ('Q3', 'euphorbiaceae')):
        if q in mapped:
            state('MAPPED_TO', taxa[q], b.vho_class(VHO_NS + cls))
    return b.build()


class FactsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.above = small_plan(), gq.ancestors(ontology())
        cls.facts = gq.Facts(cls.plan, cls.above)

    def ask(self, type_, **p):
        return gq.answer(type_, self.facts.records(type_, p))

    def test_ancestors_include_the_class_itself(self):
        self.assertEqual(self.above[VHO_NS + 'croton'],
                         {VHO_NS + n for n in ('croton', 'euphorbiaceae', 'plantae_family')})

    def test_answers_and_the_records_behind_them(self):
        self.assertEqual(self.ask('G1a', taxon=Q1, paper='wikidata:Q7'), sorted([RUTIN, QUERCETIN]))
        self.assertEqual(self.facts.records('G1a', {'taxon': Q1, 'paper': 'wikidata:Q8'}),
                         {(RUTIN, Q1): {'wikidata:Q8'}, (CROTIN, Q1): {'wikidata:Q8'}})
        self.assertEqual(self.ask('G1b', **{'taxon': Q1, 'class': FLAVONOLS}), sorted([RUTIN, QUERCETIN]))
        self.assertEqual(self.ask('G1c', taxon=Q1, vho=FLAVONOIDS), sorted([RUTIN, QUERCETIN]))
        self.assertEqual(self.ask('G1c', taxon=Q3, vho=FLAVONOIDS), [QUERCETIN])
        self.assertEqual(self.ask('G2', compound=RUTIN), [Q1, Q2])
        self.assertEqual(self.facts.records('G2', {'compound': RUTIN})[RUTIN, Q1],
                         {'wikidata:Q7', 'wikidata:Q8'})
        self.assertEqual(self.ask('G3', first=Q1, second=Q2), sorted([RUTIN, QUERCETIN]))
        self.assertEqual(len(self.facts.records('G3', {'first': Q1, 'second': Q2})), 4)
        self.assertEqual(self.ask('G5', **{'taxon': Q1, 'class': FLAVONOLS}), 2)

    def test_a_family_holds_genus_and_family_mappings(self):
        self.assertEqual(self.ask('G4', compound=QUERCETIN, vho=EUPHORBIACEAE), [Q1, Q2, Q3])
        self.assertEqual(self.ask('G4', compound=QUERCETIN, vho=VHO_NS + 'croton'), [Q1, Q2])

    def test_candidates(self):
        self.assertEqual(self.facts.candidates()['G4'], [])      # three plants are too few
        with mock.patch.object(gq, 'MIN_FAMILY', 3):
            c = self.facts.candidates()
        self.assertEqual(c['G1a'], [{'taxon': Q1, 'paper': 'wikidata:Q7'},
                                    {'taxon': Q2, 'paper': 'wikidata:Q7'}])     # Q8 has no DOI
        self.assertEqual([p['taxon'] for p in c['G1b']], [Q1, Q2])
        self.assertEqual({p['vho'] for p in c['G1c']}, {VHO_NS + 'flavonols'})  # matched directly
        self.assertEqual([p['compound'] for p in c['G2']], sorted([RUTIN, QUERCETIN]))  # not CROTIN
        self.assertEqual({p['vho'] for p in c['G4']}, {EUPHORBIACEAE})      # a family, not a genus
        self.assertEqual(len(c['G3']), 3)

    def test_a_question_that_depends_on_stereochemistry_is_not_settled(self):
        """Merging both forms of rutin adds Q3 to its plants, and rutin to what Q3 shares."""
        merged = gq.Facts(self.plan, self.above, merge=True)
        self.assertEqual(merged.of_compound[RUTIN[:14]], {Q1, Q2, Q3})
        self.assertEqual({k: merged.classes[k[:14]] for k in (RUTIN, CROTIN)},
                         {RUTIN: {FLAVONOLS}, CROTIN: set()})
        for type_, p, expected in (
                ('G2', {'compound': RUTIN}, False), ('G2', {'compound': QUERCETIN}, True),
                ('G4', {'compound': RUTIN, 'vho': EUPHORBIACEAE}, False),
                ('G4', {'compound': RUTIN, 'vho': VHO_NS + 'croton'}, True),
                ('G3', {'first': Q1, 'second': Q3}, False), ('G3', {'first': Q1, 'second': Q2}, True),
                ('G1a', {'taxon': Q1, 'paper': 'wikidata:Q7'}, True),
                ('G5', {'taxon': Q1, 'class': FLAVONOLS}, True)):
            self.assertIs(gq.settled(type_, p, self.facts, [merged]), expected, (type_, p))

    def test_two_stereoisomers_in_one_answer_are_not_settled(self):
        """Q3 has only the flat form in the plan; here it gets both, from one paper."""
        both = gq.Facts(self.plan, self.above)
        both.papers[RUTIN, Q3] = {'wikidata:Q7'}
        both.of_taxon[Q3].add(RUTIN)
        both.classes[RUTIN_FLAT] = {FLAVONOLS}
        merged = gq.Facts(self.plan, self.above, merge=True)
        for type_, p in (('G1a', {'taxon': Q3, 'paper': 'wikidata:Q7'}),
                         ('G5', {'taxon': Q3, 'class': FLAVONOLS})):
            self.assertFalse(gq.settled(type_, p, both, [merged]), type_)

    def test_a_question_that_depends_on_the_paper_filter_is_not_settled(self):
        """Without Q8, quercetin loses Q3; what Q1 and Q2 share does not change."""
        supported = gq.Facts(self.plan, self.above, keep=lambda taxon, paper: paper != 'wikidata:Q8')
        self.assertFalse(gq.settled('G2', {'compound': QUERCETIN}, self.facts, [supported]))
        self.assertTrue(gq.settled('G3', {'first': Q1, 'second': Q2}, self.facts, [supported]))
        self.assertFalse(gq.settled('G5', {'taxon': Q3, 'class': FLAVONOLS}, self.facts, [supported]))

    def test_a_question_that_depends_on_a_second_label_is_not_settled(self):
        """A second class makes quercetin's label unsure; a second superclass does not touch
        the class level."""
        p = {'taxon': Q1, 'class': FLAVONOLS}
        for label, expected in ((('class', 'Flavones'), False), (('superclass', 'Flavonoids'), True)):
            plan = small_plan(label)
            facts, sure = gq.Facts(plan, self.above), gq.Facts(plan, self.above, one_label=True)
            self.assertEqual(gq.answer('G1b', facts.records('G1b', p)), sorted([RUTIN, QUERCETIN]))
            self.assertEqual(sure.classes[RUTIN], {FLAVONOLS})
            self.assertIs(gq.settled('G1b', p, facts, [sure]), expected)
            self.assertIs(gq.settled('G1c', {'taxon': Q1, 'vho': VHO_NS + 'flavonols'}, facts, [sure]),
                          expected)

    def test_a_plant_without_a_vho_class_leaves_the_family_question_open(self):
        """Q3 has quercetin but not this form of rutin."""
        plan = small_plan(mapped=('Q1', 'Q2'))
        facts, other = gq.Facts(plan, self.above), gq.Facts(plan, self.above, any_family=True)
        for compound, expected in ((QUERCETIN, False), (RUTIN, True)):
            p = {'compound': compound, 'vho': EUPHORBIACEAE}
            self.assertEqual(gq.answer('G4', facts.records('G4', p)), [Q1, Q2])
            self.assertIs(gq.settled('G4', p, facts, [other]), expected)
            self.assertTrue(gq.settled('G2', {'compound': compound}, facts, [other]))

    def test_a_guess_names_the_commonest_things_the_question_allows(self):
        """Q1 has three compounds, Q2 and Q3 two each; quercetin is in three plants."""
        for type_, p, expected in (
                ('G2', {'compound': RUTIN}, [Q1, Q2]),
                ('G4', {'compound': RUTIN, 'vho': VHO_NS + 'croton'}, [Q1, Q2]),
                ('G4', {'compound': RUTIN, 'vho': VHO_NS + 'rosaceae'}, []),
                ('G3', {'first': Q1, 'second': Q3}, [QUERCETIN, RUTIN]),
                ('G1c', {'taxon': Q3, 'vho': FLAVONOIDS}, [QUERCETIN, RUTIN])):
            self.assertEqual(gq.guess(type_, p, self.facts, 2), expected, (type_, p))
        # [Q1] scores 2/3 against [Q1, Q2] and [Q1, Q2] scores 1; against three plants 1/2 and 4/5
        self.assertEqual(gq.guess_score('G2', [{'compound': RUTIN}, {'compound': QUERCETIN}], self.facts), 0.9)
        count = {'class': FLAVONOLS}
        self.assertEqual(gq.guess_score('G5', [{'taxon': q, **count} for q in (Q1, Q2, Q3)], self.facts), 0.67)

    def test_a_database_code_is_not_a_name(self):
        for name, expected in (('Quercetin', True), ('CID 335652', False), ('Npc69267', False),
                               ('Sch 38511', True), ('Anabaenopeptin 820', True), ('', False),
                               ('x' * 31, False)):
            self.assertIs(gq.short_name(name), expected, name)

    def test_summary_counts_settled_questions_with_short_names(self):
        merged = gq.Facts(self.plan, self.above, merge=True)
        out = gq.summary(self.facts.candidates(), self.facts, [merged])
        self.assertEqual(out['G2'], {'candidates': 2, 'settled': 1, 'settledWithShortNames': 1,
                                     'subjects': 1, 'guessScore': 1.0,
                                     'meanAnswerSize': [2.5, 3.0]})
        self.assertEqual(out['G1b'], {'candidates': 2, 'settled': 2, 'settledWithShortNames': 2,
                                      'subjects': 2, 'guessScore': 1.0,
                                      'meanAnswerSize': [2.0, 2.0]})
        self.assertEqual((out['G5']['guessScore'], out['G5']['meanAnswerSize']), (None, [None, None]))
        everything = [{'taxon': Q1, 'paper': 'wikidata:Q7'}, {'taxon': Q1, 'paper': 'wikidata:Q8'}]
        self.assertEqual(gq.with_short_names('G1a', everything, self.facts), everything[:1])  # CROTIN

    def test_keep_filters_records_before_everything_else(self):
        only = gq.Facts(self.plan, self.above, keep=lambda taxon, paper: paper == 'wikidata:Q8')
        self.assertEqual(only.records('G2', {'compound': RUTIN}), {(RUTIN, Q1): {'wikidata:Q8'}})
        self.assertEqual(gq.answer('G5', only.records('G5', {'taxon': Q2, 'class': FLAVONOLS})), 0)

    def test_labels_and_wording(self):
        text = gq.TEMPLATES['G4'].question.format(compound=self.facts.label(RUTIN),
                                                  vho=self.facts.label(EUPHORBIACEAE))
        self.assertEqual(text, 'Theo KGVHerb, những cây nào thuộc họ euphorbiaceae (phân loại VHO) '
                               'được ghi nhận có chất Rutin?')
        self.assertEqual(self.facts.label('wikidata:Q7'), '10.1/a')
        self.assertEqual(self.facts.label(FLAVONOLS), 'Flavonols')


class TemplateTests(unittest.TestCase):
    def test_wording_query_and_candidates_use_the_same_parameters(self):
        small = dataclasses.replace(gq.TEMPLATES['G5'], sizes=(2, 50))      # the plan has no more
        with mock.patch.dict(gq.TEMPLATES, G5=small), mock.patch.object(gq, 'MIN_FAMILY', 3):
            candidates = gq.Facts(small_plan(), gq.ancestors(ontology())).candidates()
        for type_, t in gq.TEMPLATES.items():
            slots = {f for _, f, _, _ in string.Formatter().parse(t.question) if f}
            self.assertEqual(set(re.findall(r'\$(\w+)', t.cypher)), slots | {'snapshot'}, type_)
            self.assertEqual({k for p in candidates[type_] for k in p}, slots, type_)
            self.assertIn(t.about, slots)
            self.assertTrue(t.question.startswith('Theo KGVHerb, '), type_)

    def test_queries_only_read_and_only_validated_snapshots(self):
        for t in gq.TEMPLATES.values():
            self.assertNotRegex(t.cypher, r'\b(CREATE|MERGE|SET|DELETE|REMOVE|DROP|CALL|LOAD)\b')
            self.assertEqual(t.cypher.count('L2Snapshot {'), t.cypher.count("state:'VALIDATED'})")
                             - t.cypher.count('ImportSnapshot {'))

    def test_a_record_returned_twice_and_a_missing_snapshot_are_errors(self):
        class Session:
            def __init__(self, rows):
                self.rows = rows

            def execute_read(self, work):
                return work(self)

            def run(self, query, **params):
                return self.rows
        row = {'compound': RUTIN, 'taxon': Q1, 'papers': ['wikidata:Q7']}
        self.assertEqual(gq.ask_database(Session([row]), 'G2', {'compound': RUTIN}, 'k'),
                         {(RUTIN, Q1): {'wikidata:Q7'}})
        with self.assertRaises(IntegrityError):
            gq.ask_database(Session([row, row]), 'G2', {'compound': RUTIN}, 'k')
        gq.require_snapshot(Session([{'state': 'VALIDATED'}]), 'k')
        for rows in ([], [{'state': 'LOADING'}]):
            with self.assertRaises(IntegrityError):
                gq.require_snapshot(Session(rows), 'k')


if __name__ == '__main__':
    unittest.main()
