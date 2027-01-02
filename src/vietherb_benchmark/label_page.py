"""Fill a label sheet in the browser, one text at a time.

python -m vietherb_benchmark.label_page --sheet .tmp/doc-thu-sheet.csv [--translation .tmp/doc-thu-vi.json]

In a sheet without a compound the question is only whether the paper studied the plant
(vietherb_graphrag.citations). A translation helps with reading; the label is about the English text, which stays beside it. Its file is
{item: [[sentence, its translation], ...]}, the title first. Serves one page on this computer only (127.0.0.1). Every click is written to the sheet at once: only the
columns `answer` and `note` change. A copy without the abstracts goes to the folder chi-nhan beside the
sheet. No key and no guess of a model is shown.
"""
import argparse
import csv
import json
import os
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from vietherb_benchmark.feasibility import written
from vietherb_benchmark.text_pairs import LABELS

PAGE = Path(__file__).with_name('label_page.html')


def read(path):
    with open(path, encoding='utf-8-sig', newline='') as fh:
        return list(csv.DictReader(fh))


def translated(rows, path):
    """{item: pairs}; stops when the English side is not exactly the title and abstract of the sheet."""
    pairs = json.loads(path.read_text(encoding='utf-8')) if path else {}
    for r in rows:
        if r['item'] in pairs and ' '.join(en for en, _ in pairs[r['item']]) != ' '.join(f"{r['title']} {r['abstract']}".split()):
            raise ValueError(f"Bản dịch của mục {r['item']} không khớp với bảng")
    return pairs


def save(path, item, answer, note):
    """Write one label. The other rows and columns stay as they are; a file that is open in Excel is left alone."""
    if answer not in ('', *LABELS):
        raise ValueError(f'Nhãn lạ: {answer!r}')
    rows = read(path)
    [row] = [r for r in rows if r['item'] == item]
    row['answer'], row['note'] = answer, '\n'.join(line.rstrip() for line in note.strip().splitlines())
    write(path, rows, list(rows[0]))
    labels_only(path, rows)
    return sum(bool(r['answer']) for r in rows)


def labels_only(path, rows):
    """A second copy, small and free of abstracts, so it can be kept outside this computer."""
    folder = Path(path).parent / 'chi-nhan'
    folder.mkdir(exist_ok=True)
    write(folder / Path(path).name, [{k: v for k, v in r.items() if k not in ('title', 'abstract')} for r in rows],
          [k for k in rows[0] if k not in ('title', 'abstract')])


def write(path, rows, columns):
    """The whole file or nothing: a power cut in the middle must not cost any answers."""
    new = Path(f'{path}.new')
    with new.open('w', encoding='utf-8-sig', newline='') as fh:
        w = csv.DictWriter(fh, columns)
        w.writeheader()
        w.writerows(rows)
    os.replace(new, path)


def handler(port, page, rows, store):
    """page: HTML file; rows(): what the page shows; store(what the page sent): result for the page."""
    class Handler(BaseHTTPRequestHandler):
        def send(self, status, kind, body):
            self.send_response(status)
            self.send_header('Content-Type', f'{kind}; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body.encode())

        def ours(self):
            """Another web site open in the same browser must not read or fill the sheet."""
            here = f'127.0.0.1:{port}'
            ok = self.headers['Host'] == here and self.headers.get('Origin', f'http://{here}') == f'http://{here}'
            if not ok:
                self.send(403, 'text/plain', 'no')
            return ok

        def do_GET(self):
            if self.ours():
                if self.path == '/rows':
                    self.send(200, 'application/json', json.dumps(rows()))
                elif self.path == '/':
                    self.send(200, 'text/html', page.read_text(encoding='utf-8'))
                else:
                    self.send(404, 'text/plain', 'no')

        def do_POST(self):
            # read before any refusal: Windows cuts a connection that is closed with unread data
            body = self.rfile.read(min(int(self.headers['Content-Length'] or 0), 1_000_000))
            if self.ours():
                try:
                    self.send(200, 'application/json', json.dumps(store(json.loads(body))))
                except PermissionError:
                    self.send(423, 'text/plain', 'File đang mở trong Excel. Đóng Excel rồi bấm lại.')
                except (KeyError, TypeError, ValueError) as err:
                    self.send(400, 'text/plain', str(err))

        def log_message(self, *args):
            pass

    return Handler


def labels(path, pairs, port):
    return handler(port, PAGE, lambda: [{**r, 'pairs': pairs.get(r['item']), 'pattern': r['compound'] and written(r['compound'])} for r in read(path)],
                   lambda given: save(path, given['item'], given['answer'], given['note']))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--sheet', type=Path, required=True)
    ap.add_argument('--translation', type=Path)
    ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--no-browser', action='store_true')
    args = ap.parse_args(argv)
    rows = read(args.sheet)
    pairs = translated(rows, args.translation)
    with HTTPServer(('127.0.0.1', args.port), labels(args.sheet, pairs, args.port)) as server:
        print(f"{len(rows)} mục, đã có nhãn {sum(bool(r['answer']) for r in rows)}. Mở http://127.0.0.1:{args.port}", flush=True)
        if not args.no_browser:
            webbrowser.open(f'http://127.0.0.1:{args.port}')
        server.serve_forever()


if __name__ == '__main__':
    main()
