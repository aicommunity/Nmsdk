"""Run a real portal against seven exact Content subsets and altered temporary copies."""
import argparse
from contextlib import contextmanager, ExitStack
from hashlib import sha256
from http.client import HTTPConnection
import json
from pathlib import Path
import queue
import re
import shutil
import struct
import subprocess as sp
import sys
import tempfile
import threading
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import web_parts as web
sys.path.pop(0)
need = web.need


def digest(body):
    return sha256(body).hexdigest()


@contextmanager
def process(command, cwd):
    with sp.Popen([*command, '--setup-session'], cwd=cwd, stdin=sp.PIPE, stdout=sp.PIPE) as proc:
        try:
            line = queue.Queue()
            threading.Thread(target=lambda: line.put(proc.stdout.readline(128)), daemon=True).start()
            value = line.get(timeout=20).strip()
            need(value and proc.poll() is None, 'No startup record from ' + str(command[0]))
            yield value
            stdout, _ = proc.communicate(b'S', timeout=10)
            need(stdout.strip() == b'STOPPING' and proc.returncode == 0, 'Unclean shutdown')
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


def get(port, path):
    conn = HTTPConnection('127.0.0.1', port, timeout=8)
    try:
        conn.request('GET', path, headers={'X-NeuroModeler': 'portal'})
        reply = conn.getresponse()
        return reply.status, reply.getheader('Content-Type'), reply.read()
    finally:
        conn.close()


def verify(port, files, enabled, assets, workspace):
    routes = {}
    for key, raw in files.items():
        group, name = key.split('/', 1)
        if name.endswith('.part'):
            routes['/' + name] = None
        elif group not in enabled or (not workspace and name == 'dispatch.js'):
            routes['/' + name] = None
        else:
            body = web.expand(files, raw, enabled)
            if workspace and name == 'index.html':
                body = body.replace(b'data-dispatch="off"', b'data-dispatch="on"')
            routes['/' + name] = body
        routes['/Content/' + key] = None
    routes['/'] = routes['/index.html']
    for name in json.loads(routes['/guide.json'])['figures']:
        routes['/guide/' + name + '.png'] = (assets / 'Bin/Help/ru/training' / (name + '.png')).read_bytes()
    data = assets / 'App/ResearchPortal/data'
    routes['/archive/Iris2022.json'] = (data / 'Iris2022.json').read_bytes()
    for path, target in routes.items():
        status, mime, body = get(port, path)
        if target is None:
            need(status == 404 and body == b'404 Not Found\n', 'Unexpected route: ' + path)
        else:
            ext = '.html' if path == '/' else Path(path).suffix
            kind = 'image/png' if ext == '.png' else web.TYPES[ext]
            need(status == 200 and mime.split(';')[0] == kind and body == target,
                 'Unexpected response: ' + path)
    status, _, body = get(port, '/archive/Fig5.json')
    record = json.loads(body)
    raw = (assets / 'Bin/Configs/NeuronLab/References/Fig5.dat').read_bytes()
    rows = list(struct.iter_unpack('<9d', zlib.decompress(raw[4:])))
    need(status == 200 and len(rows) == 3200 and record.pop('samples') == list(map(list, rows))
         and record == json.loads((data / 'Fig5.json').read_bytes()), 'Fig5 records')
    status, _, body = get(port, '/api/runs')
    if workspace:
        need(status == 200 and json.loads(body).get('ok') is True, 'Missing dispatcher connection')
    else:
        need(status == 404, 'Unexpected API')
    return {'responses': len(routes) + 2, 'missing': sum(v is None for v in routes.values()) + int(not workspace),
            'index': digest(routes['/']), 'fig5Rows': len(rows)}


def browser(args, url, groups, workspace):
    command = [args.driver / ('node.exe' if sys.platform == 'win32' else 'node'),
               HERE.parent / 'Scripts/ResearchPortal/check_web_parts.mjs',
               '--playwright', args.driver / 'package', '--url', url, '--parts', ','.join(groups),
               '--browser', args.browser]
    if workspace:
        command.append('--workspace')
    result = sp.run(command, stdout=sp.PIPE, timeout=150, check=True)
    record = json.loads(result.stdout)
    need(record['ok'] and not record['errors'], 'Browser check failed')
    return record


def mirror(temp, mask, args):
    # Simulate the Launcher's already verified selection. Installer checks are separate.
    wrapper = {'choices': format(mask << 3, '08b'), 'layout': {'distribution': 'components', 'schema': 3}}
    raw = (json.dumps(wrapper, separators=(',', ':')) + '\n').encode()
    tag = digest(raw) + 'b'
    root = temp / tag
    root.mkdir()
    (root / 'layout.json').write_bytes(raw)
    (root / '.nm-runtime').write_bytes(('NeuroModeler.Runtime.1\n' + tag + '\n').encode('ascii'))
    platform = root / 'Portal' / ('Win' if sys.platform == 'win32' else 'Linux')
    platform.mkdir(parents=True)
    exe = platform / args.exe.name
    shutil.copy2(args.exe, exe)
    for dll in args.exe.parent.glob('*.dll'):
        shutil.copy2(dll, platform / dll.name)
    shutil.copytree(args.exe.parent / 'data', platform / 'data')
    sections = [key for bit, key in enumerate(web.GROUPS[1:]) if mask & (1 << bit)]
    content = platform.parent / 'Content'
    for key in ['portal', *sections]:
        shutil.copytree(args.content / key, content / key)
    return exe, sections, content


def refused(exe, cwd, *extra):
    result = sp.run([exe, '--port', '0', *extra], cwd=cwd, capture_output=True, timeout=15)
    need(result.returncode == 4 and not result.stdout and b'Invalid portal components' in result.stderr,
         'Incorrect startup refusal')


def run(args):
    files = web.generate(args.assets)
    args.content = args.exe.parents[1] / 'Content'
    web.stage(args.content, files, verify=True)
    report = dict(portal=digest(args.exe.read_bytes()), index=digest(web.header(files)),
                  groups={g: sum(k.startswith(g + '/') for k in files) for g in web.GROUPS},
                  cases=[], refused=[])
    for mask in range(1, 8):
        with tempfile.TemporaryDirectory(prefix='nm-web-') as name:
            temp = Path(name).resolve()
            exe, sections, content = mirror(temp, mask, args)
            workspace = temp / 'workspace'
            workspace.mkdir()
            live = 'control' in sections
            enabled = {'portal', *sections}
            actual = {f.relative_to(content).as_posix(): f.read_bytes() for f in content.rglob('*') if f.is_file()}
            need(actual == {k: v for k, v in files.items() if k.split('/')[0] in enabled}, 'Wrong subset')
            for active in ([False, True] if args.dispatcher and live else [False]):
                with ExitStack() as context:
                    command = [exe, '--port', '0']
                    if active:
                        ready = context.enter_context(process([args.dispatcher, '--console', args.console,
                                                               '--fig5', args.fig5, '--workspace', workspace], temp))
                        need(ready == b'READY', 'Dispatcher startup')
                        command.extend(['--workspace', workspace])
                    url = context.enter_context(process(command, temp)).decode('ascii')
                    address = re.fullmatch(r'http://127\.0\.0\.1:(\d{1,5})/', url)
                    need(address, 'Portal startup')
                    entry = dict(parts=sections, workspace=active, files=len(actual))
                    entry.update(verify(int(address[1]), files, enabled, args.assets, active))
                    if args.driver:
                        entry['browser'] = browser(args, url, sections, active)
                    report['cases'].append(entry)
                    print('Verified', sections, 'workspace', active, file=sys.stderr)
            if not live:
                refused(exe, temp, '--workspace', workspace)
                report['refused'].append([mask, 'workspace'])
            if mask == 1:
                shutil.copytree(args.content / 'control', content / 'control')
                refused(exe, temp)
                report['refused'].append([mask, 'extra-section'])
            if mask == 7:
                victim = content / 'course/course.js'
                raw = victim.read_bytes()
                victim.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
                refused(exe, temp)
                report['refused'].append([mask, 'changed'])
                victim.rename(temp / 'saved.js')
                refused(exe, temp)
                report['refused'].append([mask, 'missing'])
                victim.write_bytes(raw)
                (content / 'publications').rename(temp / 'removed-section')
                refused(exe, temp)
                report['refused'].append([mask, 'missing-section'])
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'exe', 'dispatcher', 'console', 'fig5', 'driver'):
        parser.add_argument('--' + name, type=lambda s: Path(s).resolve(strict=True), required=name in ('assets', 'exe'))
    parser.add_argument('--browser', choices=['chromium', 'firefox'], default='chromium')
    options = parser.parse_args()
    need(sum(bool(x) for x in (options.dispatcher, options.console, options.fig5)) in (0, 3),
         'For live control supply --dispatcher, --console and --fig5 together')
    print(json.dumps(run(options), ensure_ascii=True, sort_keys=True))
