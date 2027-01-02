import ast
import contextlib
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import SimpleNamespace

from vietherb_benchmark import text_pairs as tp
from vietherb_benchmark.paper_species import known_epithets
from vietherb_graphrag import ask, cited, lists, notebook, rivals, run, systems
from vietherb_graphrag.evidence import Evidence

TIGLIUM, ARGYRATUS = 'wikidata:Q1', 'wikidata:Q2'
TEXTS = {
    '10.1/both': ('Crotin', 'Crotin was isolated from Croton tiglium.'),
    '10.1/synonym': ('Toxins of Tiglium officinale', 'The seeds contain crotin.'),
    '10.1/other': ('Crotin', 'Crotin was isolated from Croton argyratus.'),
    '10.1/plant': ('Seeds of Croton tiglium', ''),
    '10.1/compound': ('Crotin is toxic to cells', ''),
    '10.1/nothing': ('A study of seeds', ''),
}


def pool(cited=TEXTS, unclear=()):
    names = {TIGLIUM: {('Croton', 'tiglium'), ('Tiglium', 'officinale')}, ARGYRATUS: {('Croton', 'argyratus')}}
    plants = tp.PlantNames(names, known_epithets(['Croton tiglium', 'Croton argyratus', 'Tiglium officinale']))
    asked, name = tp.CompoundNames([('crotin', 'Crotin'), ('rutin', 'Rutin')]), {TIGLIUM: 'Croton tiglium', ARGYRATUS: 'Croton argyratus'}
    return SimpleNamespace(
        texts=TEXTS, papers={('crotin', TIGLIUM): set(cited)}, asked=asked, plants=plants, name=name,
        together=tp.named_together({d: '. '.join(t) for d, t in TEXTS.items()}, asked, plants), unclear=set(unclear),
        sort={(TIGLIUM, '10.1/other'): 'other', (TIGLIUM, '10.1/compound'): 'none', (TIGLIUM, '10.1/nothing'): 'none'},
        other_names=lambda plant, doi: 'Tiglium officinale' if (plant, doi) == (TIGLIUM, '10.1/synonym') else '')


def question(compound='crotin', name='Crotin'):
    return {'id': 'V1-001', 'question': f'Chất {name} có trong cây Croton tiglium không?',
            'parameters': {'compound': compound, 'taxon': TIGLIUM}, 'names': {'compound': name}}


class EvidenceTests(unittest.TestCase):
    def test_what_names_tell_about_a_record(self):
        e = Evidence(pool())
        self.assertEqual({d: e.level('crotin', TIGLIUM, d) for d in (*TEXTS, 'wikidata:Q9')}, {
            '10.1/both': 'toRead', '10.1/synonym': 'toRead', '10.1/other': 'otherSpecies', '10.1/plant': 'rightPlant',
            '10.1/compound': 'toRead', '10.1/nothing': 'open', 'wikidata:Q9': 'open'})
        # When it is open whether the other name is another species, somebody has to read the text.
        self.assertEqual(Evidence(pool(unclear=[TIGLIUM])).level('crotin', TIGLIUM, '10.1/other'), 'toRead')

    def test_the_search_starts_with_the_texts_that_name_both(self):
        found = Evidence(pool()).search('crotin', TIGLIUM, 'Crotin')
        self.assertEqual(set(found[:2]), {'10.1/both', '10.1/synonym'})
        self.assertEqual(set(found), set(TEXTS) - {'10.1/nothing'})
        self.assertEqual(Evidence(pool(), searched=2).search('crotin', TIGLIUM, 'Crotin'), found[:2])

    def test_a_pack(self):
        pack = Evidence(pool(cited=['10.1/other', '10.1/plant', 'wikidata:Q9']), searched=2).pack(question())
        self.assertEqual([(t['doi'], t['cited'], t['searched']) for t in pack['texts']], [
            ('10.1/other', True, False), ('10.1/plant', True, False),
            ('10.1/both', False, True), ('10.1/synonym', False, True)])
        self.assertEqual(pack['records'], [{'paper': '10.1/other', 'level': 'otherSpecies'},
                                           {'paper': '10.1/plant', 'level': 'rightPlant'},
                                           {'paper': 'wikidata:Q9', 'level': 'open'}])
        self.assertEqual((pack['plant'], pack['plantAlsoCalled']), ('Croton tiglium', ['Tiglium officinale']))
        self.assertEqual([(t['namesCompound'], t['namesPlant']) for t in pack['texts']],
                         [(True, False), (False, True), (True, True), (True, True)])
        json.dumps(pack)
        self.assertEqual(Evidence(pool()).pack(question('rutin', 'Rutin'))['records'], [])


class SystemTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = Evidence(pool(cited=['10.1/other', '10.1/plant', 'wikidata:Q9'])).pack(question())

    def ask(self, system, model, pack=None):
        """(answer, prompts of each round); model: prompt -> output"""
        outputs, rounds = {}, []
        while True:
            answer, missing = systems.drive(systems.SYSTEMS[system], pack or self.pack, outputs)
            if not missing:
                return answer, rounds
            rounds.append(missing)
            outputs |= {systems.key(p): model(p) for p in missing}

    def test_what_each_system_is_shown(self):
        no = '{"answer": "not found", "texts": []}'
        shown = {}
        for system in ('closed', 'text', 'joint', 'joint-plain', 'joint-checked'):
            answer, rounds = self.ask(system, lambda p: no)
            self.assertEqual(answer, {'answer': None}, system)
            shown[system] = rounds
        self.assertEqual({s: len(r) for s, r in shown.items()},
                         {'closed': 1, 'text': 1, 'joint': 1, 'joint-plain': 1, 'joint-checked': 2})
        joint, = shown['joint'][0]
        self.assertIn('- Crotin was found in Croton tiglium. Source: text [1]', joint)
        self.assertIn('paper wikidata:Q9, text not shown', joint)
        self.assertIn('some texts call it Tiglium officinale', joint)
        for system, has in {'closed': (0, 0, 0), 'text': (0, 1, 1), 'joint': (1, 1, 1), 'joint-plain': (1, 1, 0)}.items():
            prompt, = shown[system][0]
            self.assertEqual(tuple(int(x in prompt) for x in ('knowledge graph:', 'Crotin was isolated from Croton tiglium.',
                                                              'What counts as found')), has, system)
        self.assertEqual(shown['joint-checked'][0], [joint])
        self.assertTrue(shown['joint-checked'][1][0].startswith(joint) and no in shown['joint-checked'][1][0])

    def test_no_record_is_said(self):
        pack = {**self.pack, 'records': []}
        _, rounds = self.ask('joint', lambda p: '{"answer": "yes", "texts": [2]}', pack)
        self.assertIn('- No record of this compound in this plant.', rounds[0][0])

    def test_the_answer_cites_the_numbered_texts(self):
        reply = 'Text 1 is about another species.\n{"answer": "yes", "texts": [3, 3, 99, "x"]}'
        answer, _ = self.ask('joint', lambda p: reply)
        self.assertEqual(answer, {'answer': True, 'citations': {'yes': [self.pack['texts'][2]['doi']]}})
        for output in ('I do not know', '{"answer": maybe}', '{"answer": "perhaps"}'):
            self.assertEqual(self.ask('text', lambda p: output)[0], {'answer': None, 'unreadable': True})

    def test_the_proposed_system_reads_one_text_at_a_time(self):
        def model(prompt):
            quote = ('Crotin was isolated from Croton tiglium' if 'isolated from Croton tiglium' in prompt
                     else 'seeds contain  CROTIN' if 'Tiglium officinale\n' in prompt else '')
            return json.dumps({'quote': quote, 'label': 'yes' if quote else 'unclear'})
        answer, rounds = self.ask('proposed', model)
        self.assertEqual(len(rounds[0]), 3)         # names the compound: both, synonym, compound
        self.assertFalse(any('Croton argyratus' in p for p in rounds[0]))
        self.assertEqual((answer['answer'], set(answer['citations']['yes'])), (True, {'10.1/both', '10.1/synonym'}))
        self.assertEqual(answer['records'], {'10.1/other': 'otherSpecies', '10.1/plant': 'rightPlant', 'wikidata:Q9': 'open'})
        answer, rounds = self.ask('proposed-llm', model)
        self.assertEqual((len(rounds[0]), answer['records']['10.1/other']), (4, 'unclear'))
        self.assertTrue(self.ask('proposed', lambda p: 'I do not know')[0]['unreadable'])
        one_bad = self.ask('proposed', lambda p: model(p) if 'isolated from Croton tiglium' in p else '')[0]
        self.assertTrue(one_bad['answer'] and 'unreadable' not in one_bad)

    def test_all_texts_in_one_prompt_but_a_label_for_each(self):
        numbers = {}

        def model(prompt):
            for line in prompt.splitlines():
                if line[:1] == '[':
                    number, title = line[1:].split('] Title: ')
                    numbers[title] = int(number)
            return '\n'.join(['I think aloud {first}.'] + [json.dumps(r) for r in (
                {'text': numbers['Toxins of Tiglium officinale'], 'quote': 'The seeds contain crotin', 'label': 'yes'},
                {'text': str(numbers['Crotin is toxic to cells']), 'quote': '', 'label': 'no'},
                {'text': 99, 'quote': 'The seeds contain crotin', 'label': 'yes'})])
        answer, rounds = self.ask('proposed-listed', model)
        self.assertEqual([len(r) for r in rounds], [1])
        self.assertEqual(answer['citations'], {'yes': ['10.1/synonym']})
        self.assertEqual((answer['read']['10.1/compound'], answer['read']['10.1/both'], len(answer['read'])),
                         ('no', 'unreadable', 4))       # the reply says nothing about two of the four
        self.assertIn('If that is another\nspecies than Croton tiglium', rounds[0][0])
        # A quote of another paper does not count.
        swapped = self.ask('proposed-listed', lambda p: json.dumps(
            {'text': numbers['Crotin is toxic to cells'], 'quote': 'The seeds contain crotin', 'label': 'yes'}))[0]
        self.assertEqual((swapped['answer'], swapped['read']['10.1/compound']), (None, 'yesWithoutQuote'))
        self.assertTrue(self.ask('proposed-listed', lambda p: 'no idea')[0]['unreadable'])
        self.assertEqual(self.ask('proposed-listed', None, {**self.pack, 'texts': []})[0]['answer'], None)

    def test_a_yes_needs_words_that_are_in_the_text(self):
        text = {'title': 'β-Crotin', 'abstract': 'The oil had (−)-crotin (3%).'}
        for quote, label, expected in (('the oil had (-)-crotin', 'yes', 'yes'), ('β‐crotin', 'Yes', 'yes'),
                                       ('contains crotin', 'yes', 'yesWithoutQuote'), ('', 'yes', 'yesWithoutQuote'),
                                       ('...', 'yes', 'yesWithoutQuote'), ('', 'no', 'no'), ('', 'maybe', 'unreadable')):
            self.assertEqual(systems.reading({'quote': quote, 'label': label}, text), expected, quote)

    def test_a_quote_may_skip_words_or_correct_a_misprint_but_not_add_a_claim(self):
        text = ('Two alkaloids fromCroton tiglium', 'Seven compounds were identified as crotin, macckiain and '
                'tiglin by comparing their spectra with those of authentic samples of each compound.')
        for quote, expected in (('alkaloids from Croton tiglium', True),
                                ('Seven compounds were identified ... tiglin', True),
                                ('Seven compounds \u2026 maackiain', False),       # a short part must be exact
                                ('Seven compounds were identified as crotin, maackiain and tiglin', True),
                                ('Seven compounds were identified ... isolated from Croton lechleri', False),
                                ('Seven compounds of Croton lechleri were identified as crotin', False)):
            self.assertEqual(systems.is_quoted(quote, ' '.join(text)), expected, quote)

    def test_the_reader_is_asked_for_the_plant_of_the_paper(self):
        prompt = self.ask('proposed', lambda p: '{"quote": "", "label": "no"}')[1][0][0]
        self.assertIn('If that is another species than\nCroton tiglium', prompt)

    def test_matching_names_alone_needs_no_model(self):
        self.assertEqual(self.ask('names-only', None), (
            {'answer': True, 'citations': {'yes': ['10.1/both', '10.1/synonym']}}, []))
        no_text = {**self.pack, 'texts': []}
        self.assertEqual((self.ask('names-only', None, no_text)[0], self.ask('proposed', None, no_text)[0]['answer']),
                         ({'answer': None}, None))

    def test_the_systems_need_only_the_standard_library(self):
        """So that they run next to a model on a machine without this repository."""
        for module in (systems, lists, cited, rivals, run, ask):
            tree = ast.parse(Path(module.__file__).read_text(encoding='utf-8'))
            top = {a.name.split('.')[0] for n in tree.body if isinstance(n, ast.Import) for a in n.names} | {
                n.module.split('.')[0] for n in tree.body if isinstance(n, ast.ImportFrom) and not n.level}
            self.assertLessEqual(top, sys.stdlib_module_names, module.__name__)


class RunTests(unittest.TestCase):
    def test_step_by_step_until_nothing_is_pending(self):
        pack = Evidence(pool()).pack(question())
        with tempfile.TemporaryDirectory() as tmp:
            packs, outputs, pending = (Path(tmp, f'{n}.jsonl') for n in ('packs', 'outputs', 'pending'))
            run.write_lines(packs, [pack])
            command = ['step', '--packs', packs, '--outputs', outputs, '--pending', pending,
                       '--answers', Path(tmp, 'a'), '--systems', 'joint', 'joint-checked']

            def step():
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    run.main(list(map(str, command)))
                asked = run.read_lines(pending)
                run.write_lines(outputs, ({'key': r['key'], 'model': 'm', 'output': '{"answer": "yes", "texts": [1]}'}
                                          for r in asked), 'a')
                return json.loads(out.getvalue())
            first = step()
            self.assertEqual((first['pending'], first['model']), (1, None))     # both start with the same prompt
            command[-2:] = ['joint-checked']        # the answers of joint are there now
            self.assertEqual(step()['pending'], 1)
            last = step()
            self.assertEqual((last['pending'], last['systems'], last['model']), (0, {'joint-checked': 'done'}, 'm'))
            self.assertEqual(run.read_lines(Path(tmp, 'a-joint-checked.jsonl')),
                             [{'id': 'V1-001', 'answer': True, 'citations': {'yes': [pack['texts'][0]['doi']]}}])

    def test_outputs_of_two_models_or_two_outputs_for_a_prompt_are_refused(self):
        a = {'key': 'k', 'output': 'x', 'model': 'm'}
        with tempfile.TemporaryDirectory() as tmp:
            for i, (other, message) in enumerate((({**a, 'key': 'l', 'model': 'n'}, 'One file'), ({**a, 'output': 'y'}, 'Two different'))):
                path = Path(tmp, f'{i}.jsonl')
                run.write_lines(path, [a, a, other])
                with self.assertRaisesRegex(ValueError, message):
                    run.read_outputs(path)


class Chat(BaseHTTPRequestHandler):
    """A chat server that always says yes, and notes what it was asked."""
    asked = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.asked.append((self.path, body))
        reply = json.dumps({'choices': [{'message': {'content': '{"answer": "yes", "texts": [1]}'}, 'finish_reason': 'stop'}],
                            'usage': {'prompt_tokens': 7, 'completion_tokens': 9}}).encode()
        self.send_response(200)
        self.send_header('Content-Length', str(len(reply)))
        self.end_headers()
        self.wfile.write(reply)

    def log_message(self, *args):
        pass


class AskTests(unittest.TestCase):
    def test_a_server_answers_everything_and_nothing_is_asked_twice(self):
        Chat.asked.clear()
        pack = Evidence(pool()).pack(question())
        with tempfile.TemporaryDirectory() as tmp, HTTPServer(('127.0.0.1', 0), Chat) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            packs, outputs = Path(tmp, 'packs.jsonl'), Path(tmp, 'outputs.jsonl')
            run.write_lines(packs, [pack])
            command = ['--packs', packs, '--outputs', outputs, '--answers', Path(tmp, 'a'), '--model', 'm',
                       '--url', f'http://127.0.0.1:{server.server_port}', '--settings', '{"max_tokens": 5}',
                       '--systems', 'joint', 'joint-checked', 'names-only']
            for _ in range(2):          # the second run finds every output in the file
                with contextlib.redirect_stdout(io.StringIO()):
                    ask.main(list(map(str, command)))
            rows = run.read_lines(outputs)
            answers = {s: run.read_lines(Path(tmp, f'a-{s}.jsonl')) for s in ('joint', 'joint-checked', 'names-only')}
            with self.assertRaisesRegex(ValueError, 'not of other'):
                ask.run(['joint'], [pack], outputs, 'other', None)
            server.shutdown()
        self.assertEqual([path for path, _ in Chat.asked], ['/v1/chat/completions'] * 2)
        self.assertEqual({k: v for k, v in Chat.asked[0][1].items() if k != 'messages'},
                         {'temperature': 0, 'seed': 0, 'max_tokens': 5})
        self.assertEqual([(r['key'], r['model'], r['stopped'], r['tokensIn'], r['tokensOut']) for r in rows],
                         [(systems.key(body['messages'][0]['content']), 'm', 'stop', 7, 9) for _, body in Chat.asked])
        self.assertTrue(all(a[0]['answer'] for a in answers.values()))

    def test_replies_are_kept_when_the_model_fails_later(self):
        def model(prompt):
            if 'Tiglium officinale\n' in prompt:
                raise OSError('out of memory')
            return {'output': '{"quote": "", "label": "no"}'}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, 'outputs.jsonl')
            with self.assertRaises(OSError):
                ask.run(['proposed'], [Evidence(pool()).pack(question())], path, 'm', model, say=lambda *_: None)
            kept = run.read_lines(path)
        self.assertTrue(1 <= len(kept) < 4 and all(r['model'] == 'm' for r in kept))


class NotebookTests(unittest.TestCase):
    """The cells are run as they are, with a fake model in the place of the server."""
    LIST = {'id': 'G-001', 'question': 'Croton tiglium có những chất nào?', 'asksFor': 'compounds',
            'texts': [{'doi': '10.1/both', 'title': 'Crotin', 'abstract': ''}]}

    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True)))
        run.write_lines(self.tmp / 'yes.jsonl', [Evidence(pool()).pack(question())])
        run.write_lines(self.tmp / 'list.jsonl', [self.LIST])

    def main(self, *command):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            notebook.main(list(map(str, command)))
        return out.getvalue()

    def make(self, name, *more):
        self.main('make', '--notebook', self.tmp / f'{name}.ipynb', '--models', 1, '--times', 2,
                  '--run', self.tmp / 'yes.jsonl', 'joint', 'names-only', '--run', self.tmp / 'list.jsonl', 'list-text', *more)
        cells = [c['source'] for c in json.loads((self.tmp / f'{name}.ipynb').read_text(encoding='utf-8'))['cells']]
        self.assertEqual(cells[3:], ["test('gpt-oss-20b MXFP4, low effort')"])
        return cells

    def play(self, name, cells, model):
        """What the notebook prints when it runs with this model, and its replies.json"""
        home = self.tmp / name
        (home / 'work').mkdir(parents=True)
        script = '\n'.join([cells[0].replace("Path('/tmp/work')", f'Path({str(home / "work")!r})'), cells[2], model,
                            "everything('gpt-oss-20b MXFP4, low effort', {}, reply); export()"])
        (home / 'cells.py').write_text(script, encoding='utf-8')
        done = subprocess.run([sys.executable, '-I', '-B', 'cells.py'], cwd=home, capture_output=True, encoding='utf-8')
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout, home / 'replies.json'

    def test_every_run_asks_anew_and_the_replies_come_back_as_outputs(self):
        cells = self.make('first')
        for cell in cells:
            ast.parse(cell)
        said, replies = self.play('first', cells, """def reply(url, prompt, settings):
    return {'output': '{"answer": ["Crotin"], "texts": [1]}' if 'có những' in prompt else '{"answer": "yes", "texts": [1]}',
            'stopped': 'stop', 'thoughts': 'secret'}""")
        self.assertIn('DONE run 2 gpt-oss-20b MXFP4, low effort 2 replies, 0 cut off', said)
        self.assertNotIn('secret', replies.read_text(encoding='utf-8'))
        folder = self.tmp / 'out'
        folder.mkdir()
        self.main('unpack', '--replies', replies, '--folder', folder)
        self.assertEqual(sorted(p.name for p in folder.iterdir()), [f'gpt-oss-20b-MXFP4-low-effort-run{n}.jsonl' for n in (1, 2)])
        for path in folder.iterdir():
            outputs, model = run.read_outputs(path)
            self.assertEqual((len(outputs), model), (2, 'gpt-oss-20b MXFP4, low effort'))
            (yes,), none = run.step('joint', run.read_lines(self.tmp / 'yes.jsonl'), outputs)
            (found,), nothing = run.step('list-text', [self.LIST], outputs)
            self.assertEqual((yes['answer'], found['answer'], none, nothing), (True, ['Crotin'], {}, {}))

        # A session that goes on with these replies has nothing left to ask.
        cells = self.make('second', '--replies', replies)
        self.play('second', cells, "def reply(*_): raise AssertionError('asked again')")

    def test_nothing_starts_when_the_time_is_over(self):
        said, replies = self.play('late', self.make('late', '--hours', 0), 'reply = None')
        self.assertIn('STOPPED before run 1 joint', said)
        self.assertEqual(json.loads(replies.read_text()), {})

    def test_the_notebook_says_what_it_is_made_from(self):
        self.make('made')
        made = json.loads((self.tmp / 'made.json').read_text(encoding='utf-8'))
        self.assertEqual(made['packs']['list.jsonl'], hashlib.sha256((self.tmp / 'list.jsonl').read_bytes()).hexdigest())
        self.assertEqual((made['systems'], made['runs']), ({'yes.jsonl': ['joint', 'names-only'], 'list.jsonl': ['list-text']}, 2))
        self.assertRegex(made['commit'], r'^[0-9a-f]{40}$')
        self.assertEqual(sorted(made['code']), ['ask.py', 'cited.py', 'lists.py', 'rivals.py', 'run.py', 'systems.py'])

    def test_wrong_input_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'No such systems'):
            self.main('make', '--notebook', self.tmp / 'x.ipynb', '--run', self.tmp / 'yes.jsonl', 'jiont')
        bad = self.tmp / 'bad.json'
        bad.write_text('{"../run1.jsonl": []}')
        with self.assertRaisesRegex(ValueError, 'Not the name'):
            self.main('unpack', '--replies', bad, '--folder', self.tmp)


if __name__ == '__main__':
    unittest.main()
