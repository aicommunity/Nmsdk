"""Verify selective Lite downloads with the test-only loopback transport and real payloads."""
import argparse
from collections import Counter
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
from threading import Thread
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from accept_sections import environment, medium, verify_tree
from layout import digest, document, measure, object_pairs, ordinary, require, sha, write_new
sys.path.pop(0)


# The expected downloads are independent of the C++ selection resolver.
# Include a return to a previous composition without network activity.
READ = 'common services portal course publications'
WORK = READ + ' control profiles console designer examples'
CASES = (
    (('reading', READ), ('course,control', 'common services portal course control console profiles'),
     ('reading', READ)),
    (('server', 'common compute services profiles console'),
     ('control,compute', 'common compute services profiles console control portal')),
    (('desktop', 'common console designer examples profiles'), ('researcher', WORK),
     ('complete', WORK + ' compute developer')),
)
PRESETS = {'desktop', 'researcher', 'reading', 'server', 'complete'}


def lite_source(index, archive, pin, directory):
    ordinary(archive)
    require(sha(pin) and measure(archive)[1] == pin, 'Wrong Lite medium')
    name = index['setup']['name']
    required = {name: index['setup']['sha256'], 'layout.json': digest(document(index))}
    directory.mkdir()
    with zipfile.ZipFile(archive) as source:
        require(source.namelist() == sorted(required), 'Unexpected Lite contents')
        for member in source.infolist():
            require(member.file_size < 16 * 1024**2 and member.compress_type == zipfile.ZIP_STORED,
                    'Unexpected Lite member')
            data = source.read(member)
            require(digest(data) == required[member.filename], member.filename)
            write_new(directory / member.filename, data)


def exercise(args, index, temp):
    lite = temp / 'Lite'
    lite_source(index, args.lite, args.lite_sha256, lite)
    scratch = temp / 'downloads'
    scratch.mkdir(mode=0o700)
    options = environment(temp / 'home')
    requests = []
    steps = []
    packets = {'/release/' + item['path']: args.full / item['path'] for item in index['parts'].values()}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def parse_request(self):
            ok = super().parse_request()
            requests.append((self.command, getattr(self, 'path', ''), self.headers.get('Range') if ok else None))
            return ok

        def do_GET(self):
            path = packets.get(self.path)
            if path is None:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Length', str(path.stat().st_size))
            self.send_header('Connection', 'close')
            self.end_headers()
            with path.open('rb') as file:
                shutil.copyfileobj(file, self.wfile, 128 * 1024)

    def invoke(action, choice, installed, fetch, preview=False):
        argv = [args.loopback, action, '--root', root, '--approved', args.layout_sha256,
                '--target', index['target'], '--json', '--plan' if preview else '--yes']
        if action in ('install', 'change'):
            argv += ['--mode', 'lite', '--medium', lite, '--scratch', scratch,
                     '--origin', f'{args.layout_sha256}=http://127.0.0.1:{port}/release/',
                     '--preset' if choice in PRESETS else '--components', choice]
        start = len(requests)
        result = sp.run(argv, capture_output=True, stdin=sp.DEVNULL, timeout=360, **options)
        require(result.returncode == 0, (action, choice, result.stdout[-300:], result.stderr[-300:]))
        reply = json.loads(result.stdout, object_pairs_hook=object_pairs)
        require(reply['ok'] and not list(scratch.iterdir()), 'Failed operation or residual downloads')
        urls = ['/release/' + index['parts'][name]['path'] for name in fetch]
        expected = [] if preview else [('GET', path, None) for path in urls]
        received = requests[start:]
        require(Counter(expected) == Counter(received), ('Unexpected requests', received, expected))
        files = {path: f for path, f in index['files'].items() if f['part'] in installed}
        total = sum(index['parts'][key]['size'] for key in fetch)
        if action == 'remove':
            require(not root.exists(), 'Incomplete removal')
        else:
            require(reply['files'] == len(files) and reply['downloadBytes'] == total and
                    reply['developer'] == ('developer' in installed), 'Wrong preview or installed composition')
            if not preview:
                activation = reply['activation']
                require(len(activation) == 65 and sha(activation[:64]) and
                        activation[-1] in 'bd' and (root / 'current').read_text('ascii').splitlines()[1] == activation,
                        'Unexpected selected version')
                verify_tree(root / 'versions' / activation / 'program', files)
        steps.append(dict(action=action, choice=choice, preview=preview, parts=sorted(installed),
                          files=len(files), plannedBytes=total, networkBytes=0 if preview else total,
                          received=sorted(path for _, path, _ in received)))
        print(action, choice, 'preview' if preview else 'done', len(received), file=sys.stderr, flush=True)

    with HTTPServer(('127.0.0.1', 0), Handler) as server:
        port = server.server_port
        worker = Thread(target=server.serve_forever, args=(.05,), daemon=True)
        worker.start()
        try:
            for number, chain in enumerate(CASES):
                root = temp / ('trial%02d' % (number + 1))
                history, previous = set(), set()
                for choice, parts in chain:
                    installed = frozenset(parts.split())
                    action = 'change' if previous else 'install'
                    fetch = set() if installed in history else installed - previous
                    invoke(action, choice, installed, fetch, True)
                    if not previous:
                        require(not root.exists(), 'Unexpected installation during preview')
                    invoke(action, choice, installed, fetch)
                    history.add(installed)
                    previous = installed
                invoke('remove', '', set(), set())
        finally:
            server.shutdown()
            worker.join()
    require(len(requests) == sum(len(s['received']) for s in steps), 'Unattributed transfer')
    return dict(steps=steps, requests=len(requests), networkBytes=sum(s['networkBytes'] for s in steps))


def run(args):
    index = medium(args)
    ordinary(args.scratch, True)
    ordinary(args.loopback)
    require(not args.loopback.samefile(args.full / index['setup']['name']) and
            sha(args.client_sha256) and measure(args.loopback)[1] == args.client_sha256, 'Test client required')
    require(not args.scratch.is_relative_to(args.full) and not args.work.is_relative_to(args.full),
            'Keep trial output separate')
    require(shutil.disk_usage(args.scratch).free >= 2 * 1024**3, 'Insufficient space for Lite trials')
    args.work.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=args.scratch, prefix='nm-l-') as name:
        report = exercise(args, index, Path(name).resolve())
    require(medium(args) == index and measure(args.lite)[1] == args.lite_sha256, 'Changed medium')
    report.update(target=index['target'], layout=args.layout_sha256, setup=args.setup_sha256, lite=args.lite_sha256,
                  loopbackClient=args.client_sha256, productionHttps=False, releaseAuthorized=False)
    raw = document(report)
    write_new(args.work / 'verified.json', raw)
    print(digest(raw))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for key in ('full', 'lite', 'scratch', 'loopback', 'work'):
        cli.add_argument('--' + key, type=lambda s: Path(s).resolve(), required=True)
    for key in ('layout', 'setup', 'client', 'lite'):
        cli.add_argument('--' + key + '-sha256', required=True)
    run(cli.parse_args())
