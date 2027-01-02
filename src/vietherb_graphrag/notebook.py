"""Writes the notebook that runs the systems with open models on a machine with a GPU (Kaggle).

    make     packs and the systems to run on them -> a notebook, and <notebook>.json, which says
             from which packs, code and model files it was made
    unpack   replies.json, which the notebook writes -> <folder>/<model>-run<n>.jsonl, the
             --outputs of `run step`, which makes the answer files for the score

    python -m vietherb_graphrag.notebook make --notebook .tmp/official-1.ipynb --models 0 1
        --run .tmp/packs-yes.jsonl closed text joint proposed --run .tmp/packs-list.jsonl list-text list-graph
    python -m vietherb_graphrag.notebook unpack --replies .tmp/replies.json --folder .tmp/official

The notebook holds abstracts: keep it in .tmp, and private where it runs. All it downloads is fixed:
a release of llama.cpp and model files, checked by SHA-256. It does all systems once before it
starts the next run, writes replies.json after every system, and starts no system after --hours.
A session that was cut off goes on in a notebook made with --replies.
"""
import argparse
import base64
import hashlib
import io
import json
import lzma
import re
import subprocess
import tarfile
from pathlib import Path

from .run import SYSTEMS, read_lines, write_lines

HERE = Path(__file__).resolve().parent
CODE = ('systems', 'lists', 'cited', 'rivals', 'run', 'ask')      # these need only the standard library
HUB = 'https://huggingface.co/{}/resolve/{}/{}'
MODELS = {      # name: repository, revision, {file: SHA-256}, settings of a request
    'Qwen3.5-9B Q8_0, no thinking': (
        'unsloth/Qwen3.5-9B-GGUF', '3885219b6810b007914f3a7950a8d1b469d598a5',
        {'Qwen3.5-9B-Q8_0.gguf': '809626574d0cb43d4becfa56169980da2bb448f2299270f7be443cb89d0a6ae4'},
        {'reasoning_effort': 'none', 'max_tokens': 3000}),
    'gpt-oss-20b MXFP4, low effort': (
        'ggml-org/gpt-oss-20b-GGUF', '41e8a94d15d62070b36cf4553a0250717ecf46b8',
        {'gpt-oss-20b-MXFP4.gguf': '27cd6c432c7672cb812a92f611cf3ba7bbc35928262bb1e1253ff4ee6ae35901'},
        {'reasoning_effort': 'low', 'max_tokens': 3000}),
    'Qwen4-35B-A3B Q4_K_M, no thinking': (
        'ggml-org/Qwen4-35B-A3B-GGUF', '3491e7cd686ae33d406931faf76db98fc6cb9c06',
        {'Qwen4-35B-A3B-Q4_K_M-00001-of-00003.gguf': '3541f3a49fa532033534566924d059f408365636fb0bb7e43743e3a1868e972c',
         'Qwen4-35B-A3B-Q4_K_M-00002-of-00003.gguf': '5adee87dac6970b651dae0221d822f8ffbe99f3dbd49b9f654c750ae091a0634',
         'Qwen4-35B-A3B-Q4_K_M-00003-of-00003.gguf': '70d8ede707bb6c36bdd91c3d728b76378e61a991177cdcc7b65bee70dde5f5e7'},
        {'reasoning_effort': 'none', 'max_tokens': 3000}),
    'Qwen3.8-27B UD-Q4_K_XL, no thinking': (
        'unsloth/Qwen3.8-27B-GGUF', '4af51b3542f775b0a8e4b310bfb3f17e01c306c9',
        {'Qwen3.8-27B-UD-Q4_K_XL.gguf': '2a5f3565f39cf885103da591182c1266da64745737b42b452fd3e675369f1211'},
        {'reasoning_effort': 'none', 'max_tokens': 3000}),
}
LLAMA = ('https://github.com/ggml-org/llama.cpp/releases/download/b13747/', {
    'llama-b13747-bin-ubuntu-cuda-12.8-x64.tar.gz': 'd34fed968cd261cc224afcc4e69a77c7e4201edc6442debca5a248e3767c0050',
    'cudart-llama-b13747-bin-ubuntu-cuda-12.8-x64.tar.gz': 'c0f67d997ca7fbccdd3cfc3c632e9b80eab93e977298dbfb400b67c8403bf76d'})
PARALLEL, CONTEXT = 4, 10240        # prompts at a time, tokens for each of them with its reply

# The cells. Cell 1 is PAYLOAD and UNPACK, then SERVER, RUN and one line for each model.
UNPACK = '''import base64, hashlib, io, json, lzma, os, subprocess, sys, tarfile, time, traceback, urllib.request
from pathlib import Path
BEGIN = time.time()
HOME = Path.cwd(); W = Path('/tmp/work'); W.mkdir(exist_ok=True); os.chdir(W); sys.path.insert(0, str(W))
tarfile.open(fileobj=io.BytesIO(lzma.decompress(base64.b64decode(PAYLOAD)))).extractall('.', filter='data')
MADE = json.loads(Path('made.json').read_text())
print(json.dumps(MADE, indent=1)); print(sys.version.split()[0], os.cpu_count(), 'CPUs')
print(subprocess.run('nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader; free -g | sed -n 2p; df -h . | tail -1',
                     shell=True, capture_output=True, text=True).stdout)'''
SERVER = '''def fetch(url, sha256):
    path = Path(url.rsplit('/', 1)[1])
    if not path.exists():
        subprocess.run(['curl', '-sSfL', '--retry', '5', '-o', f'{path}.part', url], check=True)
        with open(f'{path}.part', 'rb') as fh:
            assert hashlib.file_digest(fh, 'sha256').hexdigest() == sha256, path
        os.rename(f'{path}.part', path)
    return path

for name, sha256 in MADE['llama.cpp'][1].items():
    tarfile.open(fetch(MADE['llama.cpp'][0] + name, sha256)).extractall('llama', filter='data')
SERVER = next(Path('llama').rglob('llama-server')).resolve()
ENV = {**os.environ, 'LD_LIBRARY_PATH': ':'.join({str(p.parent.resolve()) for p in Path('llama').rglob('*.so*')} | {os.environ.get('LD_LIBRARY_PATH', '')})}
print(subprocess.run([SERVER, '--list-devices'], capture_output=True, text=True, env=ENV).stdout)'''
RUN = '''from graphrag import ask, run
URL = 'http://127.0.0.1:8080'
PACKS = {name: run.read_lines(name) for name in MADE['packs']}

def everything(model, settings, reply=ask.reply):
    """All systems on their packs, MADE['runs'] times. A run asks every prompt anew."""
    slug = '-'.join(''.join(c if c.isalnum() else ' ' for c in model).split())
    for n in range(1, MADE['runs'] + 1):
        out = Path(f'{slug}-run{n}.jsonl')
        for name, systems in MADE['systems'].items():
            for system in systems:
                if time.time() - BEGIN > MADE['hours'] * 3600: return print('STOPPED before run', n, system)
                start, said = time.time(), []
                answers = ask.run([system], PACKS[name], out, model, lambda p: reply(URL, p, ask.SETTINGS | settings), MADE['parallel'], said.append)
                print('run', n, system, len(PACKS[name]), 'questions,', *said, round(time.time() - start), 's,',
                      sum(bool(a.get('unreadable')) for a in answers[system]), 'unreadable')
                export()
        rows = run.read_lines(out) if out.exists() else []
        print('DONE run', n, model, len(rows), 'replies,', sum(r.get('stopped') == 'length' for r in rows), 'cut off')

def export():
    """replies.json: {file: replies}, without the thoughts. Replaced in one step, so it is always whole"""
    found = {p.name: [{k: v for k, v in r.items() if k != 'thoughts'} for r in run.read_lines(p)] for p in sorted(Path('.').glob('*-run*.jsonl'))}
    part = HOME / 'replies.part'; part.write_text(json.dumps(found)); part.replace(HOME / 'replies.json')

def test(model):
    repository, files, settings = MADE['models'][model]
    paths = [fetch(repository + f, sha256) for f, sha256 in files.items()]
    server = subprocess.Popen([SERVER, '-m', paths[0], '--port', '8080', '-c', str(MADE['context'] * MADE['parallel']), '-np', str(MADE['parallel'])],
                              stdout=open('server.log', 'w'), stderr=subprocess.STDOUT, env=ENV)
    try:
        for _ in range(300):
            if server.poll() is not None: raise RuntimeError(f'{model} did not start')
            try:
                urllib.request.urlopen(URL + '/health'); break
            except OSError: time.sleep(2)
        print(model, subprocess.run('nvidia-smi --query-gpu=memory.used --format=csv,noheader', shell=True, capture_output=True, text=True).stdout.split('\\n'))
        everything(model, settings)
    except Exception:
        traceback.print_exc(file=sys.stdout); print(Path('server.log').read_text()[-1500:])
    finally:
        server.terminate(); server.wait()
        for p in paths: p.unlink()        # the next model needs the room
    export()'''


def describe(runs, models, times, hours):
    """What the notebook is made from: enough to make the same one again."""
    def git(*command):
        return subprocess.run(['git', '-C', HERE, *command], capture_output=True, text=True, check=True).stdout.rstrip()
    names = [Path(path).name for path, *_ in runs]
    if len(set(names)) != len(names):
        raise ValueError('Two files of packs with the same name')
    if unknown := {s for _, *systems in runs for s in systems} - SYSTEMS.keys():
        raise ValueError(f'No such systems: {sorted(unknown)}')
    if not all(systems for _, *systems in runs):
        raise ValueError('--run needs a file of packs and at least one system')
    return {'commit': git('rev-parse', 'HEAD'), 'changedSince': git('status', '--porcelain', '--', '.').splitlines(),
            'code': {f'{n}.py': digest(HERE / f'{n}.py') for n in CODE},
            'packs': {name: digest(path) for name, (path, *_) in zip(names, runs)},
            'systems': {name: systems for name, (_, *systems) in zip(names, runs)},
            'runs': times, 'hours': hours, 'parallel': PARALLEL, 'context': CONTEXT, 'llama.cpp': LLAMA,
            'models': {name: (HUB.format(repository, revision, ''), files, settings)
                       for name, (repository, revision, files, settings) in ((m, MODELS[m]) for m in models)}}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def notebook(made, runs, replies=None):
    """replies: {file: rows} of an earlier session, to go on with."""
    files = {'graphrag/__init__.py': b'', **{f'graphrag/{n}.py': (HERE / f'{n}.py').read_bytes() for n in CODE},
             **{Path(path).name: Path(path).read_bytes() for path, *_ in runs}, 'made.json': json.dumps(made).encode(),
             **{name: ''.join(json.dumps(r) + '\n' for r in rows).encode() for name, rows in (replies or {}).items()}}
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode='w') as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    payload = base64.b64encode(lzma.compress(out.getvalue())).decode()
    cells = [f"PAYLOAD = '{payload}'\n{UNPACK}", SERVER, RUN, *(f'test({name!r})' for name in made['models'])]
    return {'nbformat': 4, 'nbformat_minor': 0,
            'cells': [{'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': c} for c in cells],
            'metadata': {'kaggle': {'accelerator': 'nvidiaTeslaT4', 'isGpuEnabled': True, 'isInternetEnabled': True,
                                    'language': 'python', 'sourceType': 'notebook', 'dataSources': []},
                         'kernelspec': {'name': 'python3', 'display_name': 'Python 3'}}}


def read_replies(path):
    """{file: rows} of replies.json. It comes from another machine, so its names are checked."""
    found = json.loads(path.read_text(encoding='utf-8'))
    if wrong := [name for name in found if not re.fullmatch(r'[\w-]+-run\d+\.jsonl', name)]:
        raise ValueError(f'Not the name of a run: {wrong}')
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('command', choices=('make', 'unpack'))
    parser.add_argument('--run', nargs='+', action='append', metavar=('PACKS', 'SYSTEM'), help='make: may be repeated')
    parser.add_argument('--notebook', type=Path, help='make: new file')
    parser.add_argument('--models', nargs='+', type=int, choices=range(len(MODELS)), default=range(len(MODELS)),
                        help=f'make: {", ".join(f"{i} {m}" for i, m in enumerate(MODELS))}')
    parser.add_argument('--times', type=int, default=3, help='make: runs of every system')
    parser.add_argument('--hours', type=float, default=11, help='make: start nothing new after this; Kaggle ends a session at 12')
    parser.add_argument('--replies', type=Path, help='replies.json. make: go on with these; unpack: the file to unpack')
    parser.add_argument('--folder', type=Path, help='unpack: where the files go')
    args = parser.parse_args(argv)
    if args.command == 'unpack':
        if not (args.replies and args.folder):
            parser.error('unpack needs --replies and --folder')
        for name, rows in read_replies(args.replies).items():
            write_lines(args.folder / name, rows)
            print(name, len(rows), 'replies')
        return
    if not (args.run and args.notebook):
        parser.error('make needs --run and --notebook')
    made = describe(args.run, [list(MODELS)[i] for i in args.models], args.times, args.hours)
    text = json.dumps(notebook(made, args.run, args.replies and read_replies(args.replies)))
    for path, content in ((args.notebook, text), (args.notebook.with_suffix('.json'), json.dumps(made, indent=2))):
        with path.open('x', encoding='utf-8', newline='\n') as fh:
            fh.write(content)
    print(json.dumps({'notebook': str(args.notebook), 'bytes': len(text), 'models': list(made['models']),
                      'questions': {Path(path).name: len(read_lines(path)) for path, *_ in args.run}}, indent=2))


if __name__ == '__main__':
    main()
