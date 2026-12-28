"""Writes a notebook that runs the systems with open models on a machine with a GPU (Colab, Kaggle).

    PYTHONPATH=src python tools/graphrag_checks_20261228/make_notebook.py --packs .tmp/dev-packs.jsonl
        --questions .tmp/dev-questions.jsonl --notebook .tmp/open-models.ipynb

The notebook holds the packs, so it holds abstracts: keep it in .tmp, and private where it runs.
Everything it downloads is fixed: a release of llama.cpp and model files, checked by SHA-256.
Every model cell ends with a line of text that holds all replies so far; unpack() turns the last
of these lines into files.
"""
import argparse
import base64
import io
import json
import lzma
import re
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HUB = 'https://huggingface.co/{}/resolve/{}/{}'
MODELS = {      # name: repository, revision, {file: SHA-256}, prompts at a time, settings of a request
    'Qwen3.5-9B Q8_0, no thinking': (
        'unsloth/Qwen3.5-9B-GGUF', '3885219b6810b007914f3a7950a8d1b469d598a5',
        {'Qwen3.5-9B-Q8_0.gguf': '809626574d0cb43d4becfa56169980da2bb448f2299270f7be443cb89d0a6ae4'},
        4, {'reasoning_effort': 'none'}),
    'gpt-oss-20b MXFP4, low effort': (
        'ggml-org/gpt-oss-20b-GGUF', '41e8a94d15d62070b36cf4553a0250717ecf46b8',
        {'gpt-oss-20b-MXFP4.gguf': '27cd6c432c7672cb812a92f611cf3ba7bbc35928262bb1e1253ff4ee6ae35901'},
        4, {'reasoning_effort': 'low', 'max_tokens': 3000}),
    'Qwen3.8-27B UD-Q4_K_XL, no thinking': (
        'unsloth/Qwen3.8-27B-GGUF', '4af51b3542f775b0a8e4b310bfb3f17e01c306c9',
        {'Qwen3.8-27B-UD-Q4_K_XL.gguf': '2a5f3565f39cf885103da591182c1266da64745737b42b452fd3e675369f1211'},
        4, {'reasoning_effort': 'none'}),
    'Qwen4-35B-A3B Q4_K_M, no thinking': (
        'ggml-org/Qwen4-35B-A3B-GGUF', '3491e7cd686ae33d406931faf76db98fc6cb9c06',
        {'Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf': '3541f3a49fa532033534566924d059f408365636fb0bb7e43743e3a1868e972c',
         'Qwen4-35B-A3B-Q4_K_M-00002-of-00003.gguf': '5adee87dac6970b651dae0221d822f8ffbe99f3dbd49b9f654c750ae091a0634',
         'Qwen4-35B-A3B-Q4_K_M-00003-of-00003.gguf': '70d8ede707bb6c36bdd91c3d728b76378e61a991177cdcc7b65bee70dde5f5e7'},
        4, {'reasoning_effort': 'none'}),
}
SYSTEMS = ['joint', 'joint-plain', 'proposed-llm', 'proposed', 'text', 'closed', 'joint-checked', 'names-only']

SETUP = '''import base64, hashlib, io, json, lzma, os, subprocess, sys, tarfile, time, traceback, urllib.request
from pathlib import Path
HOME = Path.cwd(); W = Path('/tmp/work'); W.mkdir(exist_ok=True); os.chdir(W); sys.path.insert(0, str(W))
tarfile.open(fileobj=io.BytesIO(lzma.decompress(base64.b64decode(PAYLOAD)))).extractall('.', filter='data')
print(sys.version.split()[0], os.cpu_count(), 'CPUs')
print(subprocess.run('nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader; free -g | sed -n 2p; df -h . | tail -1',
                     shell=True, capture_output=True, text=True).stdout)'''
RUNTIME = '''def fetch(url, path, sha256):
    path = Path(path)
    if not path.exists():
        subprocess.run(['curl', '-sSfL', '--retry', '5', '-o', f'{path}.part', url], check=True)
        with open(f'{path}.part', 'rb') as fh:
            assert hashlib.file_digest(fh, 'sha256').hexdigest() == sha256, path
        os.rename(f'{path}.part', path)
    return path

R = 'https://github.com/ggml-org/llama.cpp/releases/download/b13747/'
for name, sha256 in (('llama-b13747-bin-ubuntu-cuda-12.8-x64.tar.gz', 'd34fed968cd261cc224afcc4e69a77c7e4201edc6442debca5a248e3767c0050'),
                     ('cudart-llama-b13747-bin-ubuntu-cuda-12.8-x64.tar.gz', 'c0f67d997ca7fbccdd3cfc3c632e9b80eab93e977298dbfb400b67c8403bf76d')):
    tarfile.open(fetch(R + name, name, sha256)).extractall('llama', filter='data')
SERVER = next(Path('llama').rglob('llama-server')).resolve()
ENV = {**os.environ, 'LD_LIBRARY_PATH': ':'.join({str(p.parent.resolve()) for p in Path('llama').rglob('*.so*')} | {os.environ.get('LD_LIBRARY_PATH', '')})}
print(subprocess.run([SERVER, '--version'], capture_output=True, text=True, env=ENV))
print(subprocess.run([SERVER, '--list-devices'], capture_output=True, text=True, env=ENV).stdout)'''
RUN = '''from graphrag import ask, run
PACKS, GOLD = run.read_lines('packs.jsonl'), json.load(open('gold.json'))

def table(answers):
    """right answers per system: questions whose answer is yes, traps (V1), wrong species (V2)"""
    if not GOLD: return print('no labels: scored elsewhere')
    print(f"{'':14}{'yes':>8}{'V1 no':>8}{'V2 no':>8}{'unread.':>9}")
    for s, rows in answers.items():
        n = {k: [0, 0] for k in ('yes', 'V1 no', 'V2 no')}
        for r in rows:
            type_, gold = GOLD[r['id']]
            k = 'yes' if gold else f'{type_} no'
            n[k][0] += bool(r['answer']) == bool(gold) and not r.get('unreadable'); n[k][1] += 1
        print(f'{s:14}' + ''.join(f"{a:>5}/{b:<2}" for a, b in n.values()), sum(bool(r.get('unreadable')) for r in rows))

def test(name, systems, files, parallel, settings, context=10240):
    path, *more = [fetch(url, url.rsplit('/', 1)[1], sha256) for url, sha256 in files.items()]
    log = open('server.log', 'w')
    server = subprocess.Popen([SERVER, '-m', path, '--port', '8080', '-c', str(context * parallel), '-np', str(parallel)],
                              stdout=log, stderr=subprocess.STDOUT, env=ENV)
    try:
        for _ in range(300):
            if server.poll() is not None: return print(name, 'did not start', Path('server.log').read_text()[-3000:])
            try:
                urllib.request.urlopen('http://127.0.0.1:8080/health'); break
            except OSError: time.sleep(2)
        print(name, '\\n' + '\\n'.join(l for l in Path('server.log').read_text().splitlines() if 'offloaded' in l or 'n_ctx_seq' in l or 'build' in l)[:600])
        print(subprocess.run('nvidia-smi --query-gpu=memory.used --format=csv,noheader', shell=True, capture_output=True, text=True).stdout)
        out, start = Path(''.join(c if c.isalnum() else '-' for c in name) + '.jsonl'), time.time()
        answers = {}
        for system in systems:
            answers |= ask.run([system], PACKS, out, name, lambda p: ask.reply('http://127.0.0.1:8080', p, ask.SETTINGS | settings), parallel)
            print(system, round(time.time() - start), 's')
        table(answers)
    except Exception:
        traceback.print_exc(file=sys.stdout); print(Path('server.log').read_text()[-1500:])
    finally:
        server.terminate(); server.wait()
        for p in (path, *more): p.unlink()        # the next model needs the room
    export()

def export():
    """all replies so far as one line of text, after every model: a session may end early"""
    found = {p.name: [{k: v for k, v in r.items() if k != 'thoughts'} for r in run.read_lines(p)] for p in Path('.').glob('*.jsonl') if p.name != 'packs.jsonl'}
    (HOME / 'replies.json').write_text(json.dumps(found))
    print('REPLIES ' + base64.b64encode(lzma.compress(json.dumps(found).encode())).decode() + ' END')'''


def payload(packs, questions):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode='w') as tar:
        rows = [json.loads(line) for line in questions.read_text(encoding='utf-8').splitlines()]
        gold = {q['id']: [q['type'], q['gold']] for q in rows} if any(q['gold'] for q in rows) else {}      # not labelled yet
        files = {f'graphrag/{n}.py': (ROOT / 'src/vietherb_graphrag' / f'{n}.py').read_bytes() for n in ('systems', 'run', 'ask')}
        for name, data in {'graphrag/__init__.py': b'', **files, 'packs.jsonl': packs.read_bytes(),
                           'gold.json': json.dumps(gold).encode()}.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return base64.b64encode(lzma.compress(out.getvalue())).decode()


def notebook(cells):
    code = [{'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': c} for c in cells]
    return {'nbformat': 4, 'nbformat_minor': 0, 'cells': code,
            'metadata': {'accelerator': 'GPU', 'colab': {'provenance': [], 'gpuType': 'T4'},
                         'kaggle': {'accelerator': 'nvidiaTeslaT4', 'isGpuEnabled': True, 'isInternetEnabled': True,
                                    'language': 'python', 'sourceType': 'notebook', 'dataSources': []},
                         'kernelspec': {'name': 'python3', 'display_name': 'Python 3'}}}


def unpack(text, folder):
    """The last line that the notebook printed -> one file of outputs for each model."""
    line = re.findall(r'REPLIES ([A-Za-z0-9+/=\s]+?) END', text)[-1]
    for name, rows in json.loads(lzma.decompress(base64.b64decode(line))).items():
        if not re.fullmatch(r'[\w-]+\.jsonl', name):
            raise ValueError(name)
        (folder / name).write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
        print(name, len(rows), 'replies')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--packs', type=Path)
    parser.add_argument('--questions', type=Path)
    parser.add_argument('--notebook', type=Path)
    parser.add_argument('--models', nargs='+', type=int, default=range(len(MODELS)), help='only these, counted from 0')
    parser.add_argument('--unpack', nargs=2, type=Path, metavar=('TEXT', 'FOLDER'))
    args = parser.parse_args()
    if args.unpack:
        return unpack(args.unpack[0].read_text(encoding='utf-8'), args.unpack[1])
    tests = []
    for name, (repository, revision, files, *rest) in (list(MODELS.items())[i] for i in args.models):
        files = {HUB.format(repository, revision, f): sha256 for f, sha256 in files.items()}
        tests.append(f'test({name!r}, {SYSTEMS!r},\n     {files!r}, *{rest!r})')
    cells = [f"PAYLOAD = '{payload(args.packs, args.questions)}'\n{SETUP}", RUNTIME, RUN, *tests]
    args.notebook.write_text(json.dumps(notebook(cells)), encoding='utf-8')
    print(args.notebook, args.notebook.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
