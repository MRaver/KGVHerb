"""The page that fills a label sheet: what it writes, and who may write."""
import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

from vietherb_benchmark import label_page

SHEET = ('\ufeffitem,compound,plant,abstract,answer,note\r\n'
         '1,A,P q,"x, ""y""\nz",,\r\n'
         '2,B,P r,,,cũ\r\n')


class LabelPage(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.sheet = Path(folder.name, 's.csv')
        self.sheet.write_bytes(SHEET.encode())

    def test_only_the_label_and_the_note_change(self):
        self.assertEqual(label_page.save(self.sheet, '1', 'không rõ', ' hai cây \r\nmột chất\n'), 1)
        self.assertEqual(self.sheet.read_bytes().decode(), SHEET.replace('z",,', 'z",không rõ,"hai cây\nmột chất"'))
        copy = self.sheet.parent / 'chi-nhan' / 's.csv'
        self.assertEqual(copy.read_bytes().decode(), '\ufeffitem,compound,plant,answer,note\r\n1,A,P q,không rõ,"hai cây\nmột chất"\r\n2,B,P r,,cũ\r\n')
        self.assertEqual(label_page.save(self.sheet, '1', '', ''), 0)
        self.assertEqual(self.sheet.read_bytes().decode(), SHEET)

    def test_an_unknown_label_or_item_changes_nothing(self):
        for item, answer in (('1', 'co'), ('3', 'có')):
            with self.assertRaises(ValueError):
                label_page.save(self.sheet, item, answer, '')
        self.assertEqual(self.sheet.read_bytes().decode(), SHEET)

    def test_the_server_saves_and_refuses_other_sites(self):
        server = HTTPServer(('127.0.0.1', 0), None)
        port = server.server_port
        server.RequestHandlerClass = label_page.labels(self.sheet, {'1': [['T', 'D']]}, port)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

        def ask(path='/', data=None, **headers):
            body = data and json.dumps(data).encode()
            with urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{port}{path}', body, headers)) as r:
                return r.read().decode()
        given = {'item': '2', 'answer': 'có', 'note': ''}
        self.assertIn('<title>', ask())
        for headers in ({'Origin': 'https://example.com'}, {'Host': 'example.com'}):
            with self.assertRaises(urllib.error.HTTPError) as caught:
                ask(data=given, **headers)
            caught.exception.close()
            self.assertEqual(caught.exception.code, 403)
        self.assertEqual(self.sheet.read_bytes().decode(), SHEET)
        self.assertEqual(ask(data=given), '1')
        rows = json.loads(ask('/rows'))
        self.assertEqual([r['answer'] for r in rows], ['', 'có'])
        self.assertEqual([r['pairs'] for r in rows], [[['T', 'D']], None])

    def test_a_translation_must_be_of_the_text_in_the_sheet(self):
        rows = [{'item': '1', 'title': 'A b.', 'abstract': 'C  d. E.'}, {'item': '2', 'title': 'F', 'abstract': ''}]
        file = self.sheet.with_name('vi.json')
        good = {'1': [['A b.', 'x'], ['C d.', 'y'], ['E.', 'z']]}
        file.write_text(json.dumps(good), encoding='utf-8')
        self.assertEqual(label_page.translated(rows, file), good)
        self.assertEqual(label_page.translated(rows, None), {})
        file.write_text(json.dumps({'1': good['1'][:2]}), encoding='utf-8')
        with self.assertRaises(ValueError):
            label_page.translated(rows, file)


if __name__ == '__main__':
    unittest.main()
