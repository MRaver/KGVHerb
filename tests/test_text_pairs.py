import collections
import contextlib
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from vietherb_benchmark import text_pairs as tp
from vietherb_benchmark.feasibility import plain
from vietherb_benchmark.paper_species import known_epithets
from vietherb_ontology.pipeline import IntegrityError


def found(name, text):
    return bool(tp.CompoundNames([('c', name)])(text))


class CompoundNameTests(unittest.TestCase):
    def test_a_name_inside_a_longer_one_does_not_count(self):
        for name, text in (('Anthracene', '7,12-dimethylbenz[a]anthracene as tumor initiator'),
                           ('Pinocembrin', 'and pinocembrin-7-O-rutinoside from the extract'),
                           ('Phorbol', 'stimulated with phorbol 12-myristate 13-acetate (PMA)'),
                           ('Gitoxigenin', '(5 α)‐gitoxigenin 3‐(α‐ L ‐rhamnopyranoside) (4)'),
                           ('Quercetin', 'quercetin 3,7-di-O-glucoside'),
                           ('Elemene', 'the oil had β-elemene (3%)'),
                           ('Furfural', '5-(hydroxymethyl)furfural'),
                           ('Cholesterol', 'plasma HDL-cholesterol levels'),
                           ('Glutathione', 'activities of glutathione S-transferase and glutathione reductase'),
                           ('1-Deoxy-D-xylulose 5-phosphate', '1-deoxy-D-xylulose-5-phosphate synthase'),
                           ('Catechin', '(-)-epicatechin'), ('Rutin', 'were scrutinized'),
                           # found by reading a sample
                           ('Indole', 'monoterpenoid indole alkaloids of Catharanthus roseus'),
                           ('Ent-Kaurene', 'two ent-kaurene diterpenes'),
                           ('Isoprene', 'the labeling pattern of the isoprene units'),
                           ('Cyclopentanone', 'a new cyclopentanone derivative'),
                           ('Shikimic Acid', 'a key enzyme in the shikimic acid pathway'),
                           ('Octopamine', 'and N-trans-feruloyl octopamine (5)'),
                           ('Tryptamine', 'N-(p-coumaryl)-tryptamine and N-ferulyl tryptamine'),
                           ('Inosine', 'inosine monophosphate (IMP)'),
                           ('Adenine', 'nicotinamide adenine dinucleotide phosphate oxidase'),
                           ('Adenosine', "adenosine 3', 5'-cyclic monophosphate (cAMP)"),
                           ('Isolimonexic acid', 'the new isolimonexic acid methyl ether'),
                           ('Raffinose', 'raffinose family oligosaccharides'),
                           ('Ergosterol', 'clerosterol, ergosterol peroxide (6)'),
                           ('Caryophyllene', 'spathulenol and caryophyllene oxide (4%)'),
                           ('Lupeol', 'lupeol acetate, betulin'),
                           ('Quercetin', 'quercetin rhamnoside and quercetin glucuronide'),
                           ('Adenosine monophosphate', 'Cyclic adenosine monophosphate (cAMP) levels'),
                           ('Adenosine monophosphate', 'adenosine monophosphate (AMP) phosphodiesterase inhibitors'),
                           ('Farnesyl pyrophosphate', 'farnesyl pyrophosphate synthetase (geranyl transferase)')):
            self.assertFalse(found(name, text), (name, text))

    def test_a_name_on_its_own_counts(self):
        for name, text in (('Pinocembrin', 'pinocembrin (5), galangin'),
                           ('(-)-Syringaresinol', 'arctigenin (2), (−)-syringaresinol (4)'),
                           ('Catechin', 'contains (+)-catechin,(-)-epicatechin'),
                           ('Beta-Amyrin', 'germanicone and (3β)‐β‐amyrin'),
                           ('beta Elemene', 'the oil had β-elemene (3%)'),
                           ('Quercetin', 'quercetin 3-O-glucoside and quercetin'),
                           ('Glutathione', 'glutathione reductase and hepatic glutathione'),
                           ('D-Galactosamine', 'D-galactosamine-induced cytotoxicity'),
                           ('Artemisinin', 'an artemisinin-producing plant'),
                           ('Linalool', 'linalool in the release phase'),
                           ('Caffeine', 'TRANS-CAFFEINE. Caffeine'),
                           ('Galacturonic Acid', 'the galacturonic acid content'),
                           ('Rutin', 'ethanol, rutin. Rings of trees'),
                           ('Linalool', 'linalool oxidation; linalool (12%) and lipase inhibition'),
                           ('Lupeol acetate', 'lupeol acetate and lupeol'),
                           ('Vanillyl alcohol', 'capsiate; vanillyl alcohol')):
            self.assertTrue(found(name, text), (name, text))

    def test_the_position_is_judged_on_the_plain_text(self):
        text = plain('α-pinene and pinene')
        self.assertFalse(tp.stands_alone(text, 6, 12))
        self.assertTrue(tp.stands_alone(text, 17, 23))

    def test_a_name_of_two_compounds_is_left_out(self):
        names = tp.CompoundNames([('a', 'beta-Pinene'), ('b', 'β Pinene'), ('c', 'Rutin'), ('c', 'rutin'),
                                  ('d', '()-')])
        self.assertEqual((names.shared, names('β-pinene and rutin')), (1, {'c': 'Rutin'}))

    def test_solvents_and_class_names_are_generic(self):
        classes = tp.class_words(['Flavonols', 'Carbazole alkaloids', 'Phenylpropanoids (C6-C3)'])
        for name in ('Flavonol', 'Carbazole', 'Methanol', 'Ethyl Acetate', 'Lead', 'Saponin', 'Ginsenosides'):
            self.assertTrue(tp.is_generic(name, classes), name)
        for name in ('Quercetin', 'Mahanimbine', 'Aflatoxin B1'):
            self.assertFalse(tp.is_generic(name, classes), name)

    def test_the_name_of_a_genus_is_generic(self):
        self.assertTrue(tp.is_generic('Senna', set(), {'Senna', 'Cassia'}))
        self.assertFalse(tp.is_generic('Sennoside A', set(), {'Senna', 'Cassia'}))


class PlantNameTests(unittest.TestCase):
    KNOWN = known_epithets(['Euphorbia peplus', 'Euphorbia peplis', 'Euphorbia jolkinii', 'Croton tiglium'])

    def names(self, text, own):
        return tp.written_names(text, own, self.KNOWN)

    def test_another_known_species_is_not_a_misspelling(self):
        self.assertTrue(self.names('Euphorbia peplus L.', {('Euphorbia', 'peplus')}))
        self.assertFalse(self.names('Euphorbia peplis L.', {('Euphorbia', 'peplus')}))
        self.assertEqual(self.names('Euphorbia jolkini Boiss.', {('Euphorbia', 'jolkinii')}),
                         {('Euphorbia', 'jolkini')})
        self.assertFalse(self.names('Croton tiglium', {('Euphorbia', 'jolkinii')}))

    def test_every_plant_of_a_text(self):
        plants = tp.PlantNames({'p': {('Euphorbia', 'peplus')}, 'j': {('Euphorbia', 'jolkinii')},
                                't': {('Croton', 'tiglium'), ('Tiglium', 'officinale')}}, self.KNOWN)
        self.assertEqual(plants('Euphorbia peplus and E. jolkinii'), {'p', 'j'})
        self.assertEqual(plants('Tiglium officinale'), {'t'})
        self.assertEqual(plants('leaves of a plant'), set())


class PairTests(unittest.TestCase):
    TEXTS = {'1': 'Rutin and quercetin from Euphorbia peplus.',
             '2': 'Croton tiglium was compared with rutin.',
             '3': 'Rutin in Euphorbia peplus, reviewed.', '4': 'Rutin and quercetin.'}
    # (compound, plant): papers of its records. 'x' has no name in any text.
    PAPERS = {('r', 'p'): {'1'}, ('q', 'p'): {'1', '4'}, ('r', 'j'): {'4'}, ('x', 'p'): {'3'}, ('r2', 'p'): {'3'}}
    CLOSE = {'p': {'j', 't'}, 'j': {'p', 't'}, 't': {'p', 'j'}}

    def setUp(self):
        self.together = tp.named_together(
            self.TEXTS, tp.CompoundNames([('r', 'Rutin'), ('q', 'Quercetin'), ('x', 'Xanthohumol')]),
            tp.PlantNames({'p': {('Euphorbia', 'peplus')}, 'j': {('Euphorbia', 'jolkinii')},
                           't': {('Croton', 'tiglium')}}, PlantNameTests.KNOWN))

    def test_kinds(self):
        self.assertEqual(self.together, {('r', 'p'): {'1': 'Rutin', '3': 'Rutin'},
                                         ('q', 'p'): {'1': 'Quercetin'}, ('r', 't'): {'2': 'Rutin'}})
        self.assertEqual(tp.sort_pairs(self.together, self.PAPERS),
                         {('r', 'p'): 'recorded', ('q', 'p'): 'recorded', ('r', 't'): 'unrecorded'})
        self.assertEqual(tp.sort_pairs(self.together, {('r', 'p'): {'4'}})['r', 'p'], 'elsewhere')

    def test_papers_that_name_every_recorded_compound(self):
        # paper 3 is recorded for x and r2, which its text does not name; paper 4 names no plant
        self.assertEqual(tp.complete_lists(self.together, self.PAPERS), {('p', '1'): {'r', 'q'}})

    def test_silent_partners_lack_a_record(self):
        self.assertEqual(tp.silent_partners([('r', 'p'), ('q', 'p')], self.PAPERS, self.CLOSE),
                         {('r', 'p'): ['t'], ('q', 'p'): ['j', 't']})

    def test_records_whose_paper_is_about_another_species(self):
        names = {'1': {'r': 'Rutin'}, '2': {'r': 'Rutin'}, '3': {'r': 'Rutin'}}
        sort = {('p', '1'): 'other', ('p', '2'): 'none', ('p', '3'): 'own', ('p', '4'): 'noText'}
        # paper 2 names no species, but perhaps the plant's common name: the reader has to see it
        for papers, expected in (({'1'}, {'1': 'Rutin'}), ({'1', '2'}, {'1': 'Rutin', '2': 'Rutin'}), ({'2'}, None),
                                 ({'1', '3'}, None), ({'1', '4'}, None), ({'1', 'no DOI'}, None)):
            self.assertEqual(tp.about_another_species({('r', 'p'): papers}, sort, lambda doi: names.get(doi, {})),
                             {('r', 'p'): expected} if expected else {}, papers)
        # paper 1 does not name quercetin
        self.assertEqual(tp.about_another_species({('q', 'p'): {'1'}}, sort, lambda doi: names[doi]), {})
        self.assertEqual(tp.about_another_species({('q', 'p'): {'1', '2'}}, sort,
                                                  lambda doi: {'q': 'Quercetin'} if doi == '2' else {}), {})

    def test_only_pairs_with_one_text_can_be_asked_about(self):
        # rutin and E. peplus stand together in two texts
        self.assertEqual(tp.with_one_text(self.together), {('q', 'p'): ('1', 'Quercetin'), ('r', 't'): ('2', 'Rutin')})
        self.assertEqual(tp.with_one_text(self.together, ['1']), {('r', 't'): ('2', 'Rutin')})

    def test_a_text_of_the_benchmark_is_not_shown_in_the_trial(self):
        texts = {('r', 'pilot'): ('1', 'Rutin'), ('r', 'other'): ('1', 'Rutin'), ('q', 'other'): ('2', 'Quercetin')}
        self.assertEqual(tp.in_parts(texts, {'other'}), {'trial': {('q', 'other'): ('2', 'Quercetin')},
                                                         'benchmark': {('r', 'pilot'): ('1', 'Rutin')}})

    def test_questions_on_a_plant_come_from_the_pilot_and_traps_from_every_plant_of_the_test(self):
        kind = {('q', 'pilot'): 'recorded', ('r', 'pilot'): 'unrecorded', ('q', 'far'): 'recorded',
                ('r', 'far'): 'otherSpecies', ('s', 'pilot'): 'otherSpecies'}
        self.assertEqual(set(tp.for_the_benchmark(dict.fromkeys(kind, ('1', 'x')), kind, {'pilot'})),
                         {('q', 'pilot'), ('r', 'pilot'), ('r', 'far'), ('s', 'pilot')})

    def test_counts(self):
        got = tp.counts(self.together, self.PAPERS, self.CLOSE)
        self.assertEqual(got['recorded'], {'pairs': 2, 'compounds': 2, 'plants': 1})
        self.assertEqual(got['unrecorded'], {'pairs': 1, 'compounds': 1, 'plants': 1})
        self.assertEqual(got['papersNamingEveryRecordedCompound'],
                         {'plantPaperPairs': 1, 'plants': 1, 'bySize': {2: 1}})
        self.assertEqual(got['silentPartnersOfTheRecorded'],
                         {'recordedPairsWithOne': 2, 'pairs': 3, 'ofThemNamedTogether': 1})

    def test_draw_is_seeded_and_mixed(self):
        pairs = {(str(i), f't{i % 9}'): ('recorded' if i % 2 else 'unrecorded', f'd{i}') for i in range(40)}
        drawn = tp.draw(pairs, {'recorded': 6, 'unrecorded': 4}, seed=1)
        self.assertEqual(drawn, tp.draw(dict(reversed(pairs.items())), {'recorded': 6, 'unrecorded': 4}, seed=1))
        self.assertEqual(collections.Counter(k for _, k in drawn), {'recorded': 6, 'unrecorded': 4})
        self.assertNotEqual([k for _, k in drawn], sorted(k for _, k in drawn))
        self.assertEqual(len(set(drawn)), 10)

    def test_no_plant_compound_or_text_fills_the_list(self):
        pairs = {(f'c{i}', 'crowded'): ('unrecorded', f'd{i}') for i in range(30)}
        pairs |= {('reagent', f't{i}'): ('unrecorded', f'e{i}') for i in range(30)}
        pairs |= {(f'x{i}', f'y{i}'): ('unrecorded', 'survey') for i in range(30)}
        pairs |= {('reagent', 'crowded'): ('recorded', 'survey')}       # another kind has its own limits
        for seed in range(20):
            drawn = tp.draw(pairs, {'unrecorded': 8, 'recorded': 1}, seed)
            unrecorded = [p for p, k in drawn if k == 'unrecorded']
            self.assertEqual(sum(t == 'crowded' for _, t in unrecorded), 4)
            self.assertEqual(sum(c == 'reagent' for c, _ in unrecorded), 2)
            self.assertEqual(sum(pairs[p][1] == 'survey' for p in unrecorded), 2)
        with self.assertRaisesRegex(IntegrityError, 'Only 8 of 9 unrecorded'):
            tp.draw(pairs, {'unrecorded': 9})


class ReaderTests(unittest.TestCase):
    KINDS = {'1': 'recorded', '2': 'unrecorded', '3': 'unrecorded', '4': 'recorded', '5': 'unrecorded'}

    def sheet(self, answers):
        return [dict(zip(tp.SHEET, (str(i), 'Rutin', 'Croton tiglium', '', f'10.1/{i}', 'T', 'A', x, '')))
                for i, x in enumerate(answers, start=1)]

    def test_agreement(self):
        got = tp.agreement(self.sheet(['có', 'không', 'có', '', 'có']),
                           self.sheet(['Có', 'không', 'không', 'có', 'có'])[::-1], self.KINDS)
        # 4 pairs: có/có, không/không, có/không, có/có; chance: 3/4 * 2/4 + 1/4 * 2/4 = 1/2
        self.assertEqual((got['items'], got['agreement'], got['kappa']), (4, 0.75, 0.5))
        self.assertEqual((got['blank'], got['differ']), (['4'], {'3': ['có', 'không']}))
        self.assertEqual(got['kept'], {'có': {'recorded': 1, 'unrecorded': 1}, 'không': {'unrecorded': 1}})

    def test_an_answer_that_is_no_label_is_refused(self):
        with self.assertRaisesRegex(IntegrityError, "'2': \\('ko', 'không'\\)"):
            tp.agreement(self.sheet(['có', 'ko'] + ['có'] * 3), self.sheet(['có', 'không'] + ['không rõ'] * 3),
                         self.KINDS)

    def test_different_lists_are_refused(self):
        first, other = self.sheet(['có'] * 5), self.sheet(['có'] * 5)
        other[2]['plant'] = 'Croton lechleri'
        for a, b in ((first, other), (first[:4], first), (first, first[:4] + first[:1])):
            with self.assertRaises(IntegrityError):
                tp.agreement(a, b, self.KINDS)
        with self.assertRaises(IntegrityError):
            tp.agreement(first, first, {'1': 'recorded'})

    def test_questions_are_the_pairs_that_both_readers_answered_alike(self):
        first = self.sheet(['có', 'không', 'không', 'không rõ', 'có'])
        second = self.sheet(['Có', 'không', 'có', 'không rõ', ''])
        key = [{'item': i, 'kind': 'otherSpecies' if i == '2' else k, 'compound_key': f'C{i}', 'plant_id': f'p{i}'}
               for i, k in self.KINDS.items()]
        pairs = tp.read_alike(first, second, key)
        self.assertEqual([(c, t, kind, stated) for c, t, _, _, kind, stated in pairs],
                         [('C1', 'p1', self.KINDS['1'], True), ('C2', 'p2', 'otherSpecies', False)])
        yes, no = tp.as_questions(pairs, {'p1': 'Croton tiglium', 'p2': 'Ricinus communis'}, {'p2': 'p0'})
        self.assertEqual((yes['id'], yes['gold'], yes['papers'], yes['subject']),
                         ('V1-001', True, {'yes': [first[0]['doi']]}, 'p1'))
        self.assertEqual((no['id'], no['gold'], no['papers'], no['subject']), ('V2-001', None, {}, 'p0'))
        self.assertIn(f"chất {first[1]['compound']} có được tìm thấy trong cây Ricinus communis không", no['question'])

    def test_two_readers_must_have_read_the_whole_list(self):
        first = self.sheet(['có'] * 5)
        with self.assertRaises(IntegrityError):
            tp.read_alike(first, first[:4], [])

    def test_a_second_reading_is_a_blank_fifth_in_another_order(self):
        first = [{**r, 'item': str(i), 'note': 'x'} for i, r in enumerate(self.sheet(['có'] * 5) * 10, start=1)]
        again = tp.reread(first, seed=7)
        self.assertEqual((len(again), {(r['answer'], r['note']) for r in again}), (10, {('', '')}))
        self.assertEqual(again, tp.reread(first[::-1], seed=7))
        self.assertNotEqual(again, tp.reread(first, seed=8))
        items = [int(r['item']) for r in again]
        self.assertEqual(len(set(items)), 10)
        self.assertNotEqual(items, sorted(items))
        got = tp.agreement(first, [{**r, 'answer': 'có'} for r in again], dict.fromkeys(map(str, range(1, 51)), 'recorded'))
        self.assertEqual((got['items'], got['notInSecond'], got['blank'], got['agreement']), (10, 40, [], 1))

    def test_a_second_person_gets_blank_items_in_another_order(self):
        first = [{**r, 'item': str(i), 'note': 'x'} for i, r in enumerate(self.sheet(['có', '', 'không', '', '']) * 10, start=1)]
        second = tp.second_reader(first)
        self.assertEqual({(r['answer'], r['note']) for r in second}, {('', '')})
        self.assertEqual(sorted(second, key=lambda r: int(r['item'])), [{**r, 'answer': '', 'note': ''} for r in first])
        self.assertNotEqual([r['item'] for r in second], [r['item'] for r in first])
        self.assertEqual(second, tp.second_reader(first[::-1]))
        self.assertEqual(len(tp.second_reader(first, 7)), 7)
        # it may stop anywhere, and only items that both have read count
        done = [{**r, 'answer': 'có'} if i < 20 else r for i, r in enumerate(second)]
        got = tp.agreement(first, done, {r['item']: 'recorded' for r in first})
        self.assertEqual(got['items'], sum(int(r['item']) % 5 in (1, 3) for r in second[:20]))
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp, 'a.csv'), Path(tmp, 'b.csv')
            with a.open('w', encoding='utf-8-sig', newline='') as fh:
                w = csv.DictWriter(fh, tp.SHEET)
                w.writeheader()
                w.writerows(first)
            with contextlib.redirect_stdout(io.StringIO()):
                tp.main(['second', '--sheets', str(a), '--out', str(b)])
                self.assertEqual(tp.read_table(b, tp.SHEET), second)
                with self.assertRaises(FileExistsError):        # never over somebody's labels
                    tp.main(['second', '--sheets', str(a), '--out', str(b)])

    def test_an_unfinished_sheet_is_refused(self):
        for answers in (['có', ''], ['có', 'ko']):
            with self.assertRaisesRegex(IntegrityError, "'2'"):
                tp.reread(self.sheet(answers))

    def test_commands_for_one_reader(self):
        class Pool:
            name, twins = {'p': 'Croton tiglium'}, {}

        def table(path, columns, rows):
            with open(path, 'w', encoding='utf-8-sig', newline='') as fh:
                w = csv.DictWriter(fh, columns)
                w.writeheader()
                w.writerows(rows)
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(tp, 'ROOT', Path(tmp)), \
                mock.patch.object(tp, '_pool', lambda limits: Pool), contextlib.redirect_stdout(io.StringIO()):
            Path(tmp, '.tmp').mkdir()
            sheet, key, questions = (Path(tmp, n) for n in ('a.csv', 'key.csv', 'q.jsonl'))
            table(sheet, tp.SHEET, self.sheet(['có', 'không', 'không rõ', 'có', 'không']))
            table(key, tp.KEY, [dict(zip(tp.KEY, (i, k, 'c', 'p'))) for i, k in self.KINDS.items()])
            tp.main(['questions', '--sheets', str(sheet), '--key', str(key), '--questions', str(questions)])
            gold = [json.loads(x)['gold'] for x in questions.read_text(encoding='utf-8').splitlines()]
            self.assertEqual(gold, [True, None, True, None])
            again = ['reread', '--sheets', str(sheet), '--id', 'again']
            tp.main(again)
            self.assertEqual([r['answer'] for r in tp.read_table(Path(tmp, '.tmp/again-sheet.csv'), tp.SHEET)], [''])
            with self.assertRaises(FileExistsError):
                tp.main(again)
            table(sheet, tp.SHEET, self.sheet(['có', '', 'có', 'có', 'có']))
            with self.assertRaises(IntegrityError):
                tp.main(['questions', '--sheets', str(sheet), '--key', str(key), '--questions', str(questions)])

    def test_command_reads_sheets_saved_by_excel(self):
        def table(columns, rows, delimiter):
            return '\ufeff' + ''.join(delimiter.join(r[c] for c in columns) + '\r\n'
                                      for r in [dict(zip(columns, columns)), *rows])
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp, n) for n in ('a.csv', 'b.csv', 'key.csv')]
            keys = [{'item': i, 'kind': k, 'compound_key': 'c', 'plant_id': 'p'} for i, k in self.KINDS.items()]
            for path, text in zip(paths, (table(tp.SHEET, self.sheet(['có'] * 5), ','),
                                          table(tp.SHEET, self.sheet(['có'] * 5), ';'), table(tp.KEY, keys, ','))):
                path.write_bytes(text.encode('utf-8'))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                tp.main(['agree', '--sheets', str(paths[0]), str(paths[1]), '--key', str(paths[2])])
        self.assertEqual(json.loads(out.getvalue())['kept'], {'có': {'recorded': 2, 'unrecorded': 3}})


if __name__ == '__main__':
    unittest.main()
