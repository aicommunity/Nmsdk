"""Exercise a pinned extracted Full through the installed launcher. Loopback only."""
import argparse
from contextlib import contextmanager, ExitStack
import json
import os
from pathlib import Path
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
from accept_web import get
from layout import (digest, document, exact_tree, load, measure, object_pairs, ordinary,
                    require, sha, validate_names, write_new)
import web_parts as web
sys.path.pop(0)

SECTIONS = ('course', 'publications', 'control')
ARCHIVES = set('common console designer examples portal course publications control compute developer profiles services'.split())
PLATFORM, SUFFIX = ('Win', '.exe') if os.name == 'nt' else ('Linux', '')
WEB = f'Portal/{PLATFORM}/'
BIN = f'Bin/Platform/{PLATFORM}/'
PORTAL = WEB + 'NeuroModelerPortal' + SUFFIX
DISPATCHER = WEB + 'NeuroModelerDispatcher' + SUFFIX
CONSOLE = BIN + 'NeuroModelerConsole' + SUFFIX
FIG = 'Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5/'
IRIS = 'Bin/Configs/StructuralTraining/Catalog/Profiles/Iris2022/'
CONTENT = 'Portal/Content/'
LIMIT = 1536 * 1024**2


def medium(args):
    root = args.full
    for path in (root, root / 'payload'):
        ordinary(path, True)
    name = 'NeuroModelerSetup' + SUFFIX
    exact_tree(root, {name, 'layout.json', *(f'payload/{part}.zip' for part in ARCHIVES)})
    require(sha(args.layout_sha256) and measure(root/'layout.json')[1] == args.layout_sha256, 'Wrong layout pin')
    index = load(root/'layout.json')
    require(digest(document(index)) == args.layout_sha256 and index['schema'] == 3 and
            index['distribution'] == 'components' and index['version'] in ('0.0.0.17', '0.0.0.18') and
            index['target'] in (('win-x64-qt5',) if os.name == 'nt' else ('linux-x64-qt5', 'linux-x64-qt6')),
            'Wrong distribution, version, canonical encoding or platform')
    length, stamp = measure(root/name)
    require(sha(args.setup_sha256) and stamp == args.setup_sha256 and
            index['setup'] == dict(name=name, size=length, sha256=stamp), 'Wrong bootstrap')
    files = index['files']
    validate_names(files)
    require(set(index['parts']) == {row['part'] for row in files.values()} == ARCHIVES, 'Wrong Full inventory')
    for part, info in index['parts'].items():
        key = f'payload/{part}.zip'
        require(info['path'] == key and measure(root/key) == (info['size'], info['sha256']), key)
    model = {'Interface.xml', 'Model_00.xml', 'Parameters_00.xml', 'README.md', 'project.ini'}
    profiles = {FIG + n for n in model} | {IRIS + n for n in model | {'input_data.txt'}}
    require({n for n, f in files.items() if f['part'] == 'profiles'} == profiles, 'Wrong service inputs')
    for n, f in files.items():
        if n.startswith(CONTENT):
            owner = n[len(CONTENT):].split('/')[0]
            require(owner in ('portal', *SECTIONS) and owner == f['part'], 'Content owner: ' + n)
        if f['part'] == 'services':
            require(n.startswith(WEB) and not n.startswith(WEB+'data/') and not f['executable'], n)
    return index


def choice(index, mask):
    groups = [part for bit, part in enumerate(SECTIONS) if mask & (1 << bit)]
    parts = {'common', 'services', 'portal', *groups}
    roles = {PORTAL: 'portal'}
    if 'control' in groups:
        parts.update(('console', 'profiles'))
        roles.update({CONSOLE: 'console', DISPATCHER: 'control'})
    files = {n: v for n, v in index['files'].items() if v['part'] in parts}
    require({n: v['part'] for n, v in files.items() if v['executable']} == roles, 'Wrong executable roles')
    require({n for n in files if n.startswith('Bin/Configs/')} ==
            {n for n, v in files.items() if v['part'] == 'profiles'}, 'Unexpected example projects')
    require({n for n in files if n.startswith(WEB+'data/')} ==
            {WEB+'data/'+n for n in ('Fig5.json', 'Fig5.dat', 'Iris2022.json')}, 'Pilot data')
    wrapped = document(dict(choices=format(mask << 3, '08b'), layout=index))
    return groups, files, wrapped, digest(wrapped)+'b'


def environment(home):
    home.mkdir(mode=0o700)
    env = dict(HOME=str(home), TMP=str(home), TEMP=str(home), TMPDIR=str(home),
               PATH='/usr/bin:/bin', XDG_RUNTIME_DIR=str(home), LC_ALL='C.UTF-8',
               PYTHON_MANAGER_AUTOMATIC_INSTALL='false', NMSDK_LLM_ENABLE='0')
    if os.name == 'nt':
        system = Path(os.environ['SystemRoot'])
        env.update({k: os.environ[k] for k in ('SystemDrive', 'SystemRoot', 'WINDIR', 'OS', 'PATHEXT',
                    'PROCESSOR_ARCHITECTURE', 'NUMBER_OF_PROCESSORS') if k in os.environ})
        env.update(USERPROFILE=str(home), APPDATA=str(home/'Roaming'), LOCALAPPDATA=str(home/'Local'),
                   PATH=os.pathsep.join(map(str, (system/'System32', system))))
    return dict(cwd=home, env=env, creationflags=getattr(sp, 'CREATE_NO_WINDOW', 0))


def verify_tree(folder, files, wrapped=None, slot=None):
    extra = set()
    if wrapped is not None:
        extra.update(('layout.json', '.nm-runtime'))
        if CONSOLE in files:
            extra.add(BIN+'NeuroModelerConsole.ini')
    expected = set(files) | extra
    if wrapped is not None and (folder/'Bin/RTlibs').exists():
        # Match TreeKind::executionCopy. The engine may create this one empty directory.
        ordinary(folder/'Bin/RTlibs', True)
        require(not any((folder/'Bin/RTlibs').iterdir()), 'Unexpected runtime library')
        expected_dirs = {p.as_posix() for name in expected for p in Path(name).parents} | {'Bin/RTlibs'}
        for path in folder.rglob('*'):
            name = path.relative_to(folder).as_posix()
            require(name in expected or name in expected_dirs, 'Unexpected runtime entry: '+name)
            ordinary(path, name in expected_dirs)
        for name in expected:
            ordinary(folder/name)
    else:
        exact_tree(folder, expected)
    if wrapped is not None:
        require((folder/'layout.json').read_bytes() == wrapped and
                (folder/'.nm-runtime').read_bytes() == f'NeuroModeler.Runtime.1\n{slot}\n'.encode(), 'Runtime ID')
    for name, info in files.items():
        path = folder/name
        require(measure(path) == (info['size'], info['sha256']), 'Changed file: '+name)
        if os.name != 'nt':
            require(bool(path.stat().st_mode & 0o111) == info['executable'], 'Executable bit: '+name)


@contextmanager
def session(command, options, log):
    """Keep the CLI lease until the child acknowledges shutdown, also on test failure."""
    with log.open('xb') as err, sp.Popen([*command, '--setup-session'], stdin=sp.PIPE,
                                         stdout=sp.PIPE, stderr=err, **options) as proc:
        try:
            first = []
            reader = threading.Thread(target=lambda: first.append(proc.stdout.readline(160)), daemon=True)
            reader.start()
            reader.join(90)
            require(first and first[0].strip() and proc.poll() is None, ('Startup', log))
            yield first[0].strip().decode('ascii')
        finally:
            if proc.poll() is None:
                try:
                    out, _ = proc.communicate(b'S', timeout=30)
                    require(proc.returncode == 0 and out.strip() == b'STOPPING', ('Shutdown', log, out[-120:]))
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait()
            else:
                raise ValueError(('Unexpected exit', log, proc.returncode))


def responses(port, index, runtime, groups, online):
    """Reconstruct HTTP bodies from verified runtime bytes, including disabled fragment references."""
    enabled = {'portal', *groups}
    inventory = {n[len(CONTENT):]: row['part'] for n, row in index['files'].items() if n.startswith(CONTENT)}
    files = {n: (runtime/CONTENT/n).read_bytes() if owner in enabled else b'' for n, owner in inventory.items()}
    routes = {}
    for key, owner in inventory.items():
        name = '/' + key.split('/', 1)[1]
        routes['/Content/'+key] = None
        # Different sections can each have an internal menu.part or page.part.
        require(name not in routes or key.endswith('.part'), 'Duplicate HTTP path '+name)
        if owner not in enabled or key.endswith('.part') or (not online and name == '/dispatch.js'):
            routes[name] = None
            continue
        body = web.expand(files, files[key], enabled)
        if online and name == '/index.html':
            require(body.count(b'data-dispatch="off"') == 1, 'Workspace marker')
            body = body.replace(b'data-dispatch="off"', b'data-dispatch="on"')
        routes[name] = body
    routes['/'] = routes['/index.html']
    data = runtime/WEB/'data'
    routes['/archive/Iris2022.json'] = (data/'Iris2022.json').read_bytes()
    for path, body in routes.items():
        status, mime, actual = get(port, path)
        if body is None:
            require(status == 404 and actual == b'404 Not Found\n', 'Unexpected route '+path)
        else:
            kind = web.TYPES['.html' if path == '/' else Path(path).suffix]
            require(status == 200 and mime.split(';')[0] == kind and actual == body, 'Wrong response '+path)
    status, _, raw = get(port, '/archive/Fig5.json')
    record = json.loads(raw, object_pairs_hook=object_pairs)
    signal = zlib.decompress((data/'Fig5.dat').read_bytes()[4:])
    rows = list(struct.iter_unpack('<9d', signal))
    require(status == 200 and len(rows) == 3200 and record.pop('samples') == list(map(list, rows))
            and record == load(data/'Fig5.json'), 'Fig5 samples')
    status, _, raw = get(port, '/api/runs')
    require((status == 200 and json.loads(raw).get('ok') is True) if online else status == 404, 'Dispatcher API')
    return dict(parts=groups, workspace=online, index=digest(routes['/']), fig5Rows=len(rows),
                responses=len(routes)+2, missing=sum(v is None for v in routes.values()) + int(not online))


def browser(args, url, groups, online, options):
    command = [args.driver/('node'+SUFFIX), web.HERE.parent/'Scripts/ResearchPortal/check_web_parts.mjs',
               '--playwright', args.driver/'package', '--url', url, '--parts', ','.join(groups),
               '--browser', args.browser]
    if online:
        command.append('--workspace')
    env = options['env'].copy()
    cache = Path(os.environ['LOCALAPPDATA']) if os.name == 'nt' else Path(os.environ.get('XDG_CACHE_HOME', Path.home()/'.cache'))
    env['PLAYWRIGHT_BROWSERS_PATH'] = os.environ.get('PLAYWRIGHT_BROWSERS_PATH', str(cache/'ms-playwright'))
    proc = sp.run(command, stdin=sp.DEVNULL, capture_output=True, timeout=160, **dict(options, env=env))
    require(proc.returncode == 0, ('Browser', proc.stderr[-2500:]))
    result = json.loads(proc.stdout, object_pairs_hook=object_pairs)
    require(result['ok'] and not result['errors'] and result['parts'] == sorted(groups)
            and result['workspace'] is online and result['browser'] == args.browser, 'Wrong browser case')
    return result


def personal(data):
    """Include the private execution copies, profile, user note and any persistent queue."""
    snapshot = {}
    for path in data.rglob('*'):
        ordinary(path, path.is_dir())
        if path.is_file():
            snapshot[path.relative_to(data).as_posix()] = measure(path)
    require({'.nm-user-root', 'Profile/notes.txt', 'Workspace/queue.json'} <= snapshot.keys(), 'Missing personal files')
    return dict(files=len(snapshot), bytes=sum(v[0] for v in snapshot.values()), sha256=digest(document(snapshot)))


def exercise(args, index, masks, temp, number):
    root, data = temp/'app', temp/'data'
    options = environment(temp/'home')
    setup = args.full/index['setup']['name']
    common = ['--target', index['target'], '--approved', args.layout_sha256]
    launch = [setup, '--launch', '--root', root, '--data', data, *common, '--edition', 'base', '--activation']
    note = data/'Profile/notes.txt'
    sentinel = b'personal research notes\n'
    history, counts, steps = [], {}, []
    prefix = f'{number:02d}'

    def call(label, action, *options_cli):
        require(measure(setup)[1] == args.setup_sha256, 'Changed bootstrap')
        media = ['--mode', 'full', '--medium', args.full] if action in ('install', 'change') else []
        cmd = [setup, action, *common, '--root', root, *media, *options_cli, '--json']
        if action != 'check':
            cmd.append('--yes')
        proc = sp.run(cmd, stdin=sp.DEVNULL, capture_output=True, timeout=180, **options)
        write_new(args.work/f'{label}-{action}.out', proc.stdout)
        write_new(args.work/f'{label}-{action}.err', proc.stderr)
        require(proc.returncode == 0, (label, action, proc.stdout[-200:], proc.stderr[-200:]))
        result = json.loads(proc.stdout, object_pairs_hook=object_pairs)
        require(result['ok'] is True and result['status'] == 'done' and result['operation'] == action and
                result['mode'] == ('full' if media else 'installed') and result['target'] == index['target'] and
                result['downloadBytes'] == 0, (label, action))
        return result

    for i, mask in enumerate([*masks, masks[-2]]):
        action = 'install' if not i else 'rollback' if i == len(masks) else 'change'
        label = f'{prefix}-{i+1:02d}'
        groups, files, wrapped, slot = choice(index, mask)
        selected = ','.join(groups)
        active = 'control' in groups
        print(label, action, selected, file=sys.stderr, flush=True)
        result = call(label, action, *(['--components', selected] if action != 'rollback' else []))
        if action == 'rollback':
            require(slot == history[1], 'Not the previously active selection')
            history[0], history[1] = history[1], history[0]
        else:
            require(slot not in history, 'Repeated activation')
            history.insert(0, slot)
            counts[slot] = len(files)
        for reply in (result, call(label, 'check')):
            require(reply['version'] == index['version'] and reply['pin'] == args.layout_sha256 and
                    reply['activation'] == slot and reply['requested'] == selected and reply['portal'] is True and
                    reply['automatic'] == ('console' if active else '') and reply['developer'] is False and
                    reply['installed'] == ('console,' if active else '') + selected and
                    reply['files'] == len(files) and reply['fileBytes'] == sum(f['size'] for f in files.values()),
                    ('Different selection', label, reply))
        current = ('NeuroModeler current 1\n' + ''.join(key+'\n' for key in history)).encode()
        require((root/'current').read_bytes() == current + digest(current).encode() + b'\n', 'Activation history')
        version = root/'versions'/slot
        require((version/'layout.json').read_bytes() == wrapped, 'Different activated layout')
        verify_tree(version/'program', files)
        runtime = data/'Runtime'/slot
        boot = [*launch, slot]
        portal = [*boot, 'portal', '--', '--port', '0']
        workspace = ['--workspace', '@default']
        step = dict(action=action, parts=groups, slot=slot, files=len(files), bytes=result['fileBytes'], cases=[])
        for online in ([False, True] if active else [False]):
            key = label + ('-live' if online else '-reader')
            with ExitStack() as context:
                if online:
                    command = [*boot, 'dispatcher', '--', *workspace, '--console', '@default', '--fig5', '@default',
                               '--iris2022', '@default']
                    ready = context.enter_context(session(command, options, args.work/(key+'-dispatcher.err')))
                    require(ready == 'READY', 'Dispatcher startup')
                url = context.enter_context(session(portal + (workspace if online else []), options,
                                                    args.work/(key+'-portal.err')))
                address = re.fullmatch(r'http://127\.0\.0\.1:([1-9][0-9]{0,4})/', url)
                require(address and int(address[1]) <= 65535, 'Expected a loopback startup URL')
                case = responses(int(address[1]), index, runtime, groups, online)
                if args.driver and action != 'rollback':
                    case['browser'] = browser(args, url, groups, online, options)
            case['stopped'] = True
            step['cases'].append(case)
        if not active and action != 'rollback':
            refused = sp.run([*portal, *workspace, '--setup-session'], input=b'S', capture_output=True,
                             timeout=90, **options)
            write_new(args.work/(label+'-refused.err'), refused.stderr)
            require(refused.returncode == 4 and not refused.stdout and
                    b'Invalid portal components' in refused.stderr, 'Workspace accepted without control')
            step['workspaceRejected'] = True
        verify_tree(runtime, files, wrapped, slot)
        if not i:
            write_new(note, sentinel)
        require(note.read_bytes() == sentinel, 'Personal notes changed')
        steps.append(step)

    before = personal(data)
    result = call(prefix, 'remove')
    require(result['removed'] == sum(counts.values()) and result['retained'] == 0 and
            result['folderRemains'] is False and not root.exists(), 'Incomplete removal')
    require(before == personal(data) and note.read_bytes() == sentinel, 'Personal data lost')
    return dict(steps=steps, removed=result['removed'], preserved=before)


def run(args):
    ordinary(args.work.parent, True)
    ordinary(args.scratch, True)
    require(not any(p.resolve().is_relative_to(args.full.resolve()) for p in (args.scratch, args.work)),
            'Keep trial directories outside the medium')
    index = medium(args)
    # Each retained version has an installed tree and a user execution copy.
    # Split the series if needed, retaining both sides of each tested rollback.
    costs = {}
    for mask in range(1, 8):
        _, files, wrapped, _ = choice(index, mask)
        costs[mask] = 2 * (len(wrapped) + sum(f['size'] + 4096 for f in files.values()))
    batches = [(1, 6, 3, 4), (5, 2, 7)]
    budget = min(shutil.disk_usage(args.scratch).free, LIMIT) - 128 * 1024**2
    if sum(costs.values()) <= budget:
        batches = [batches[0] + batches[1]]
    peak = max(sum(costs[i] for i in batch) for batch in batches)
    require(peak <= budget, 'Insufficient space for installed trees and private copies')
    args.work.mkdir(mode=0o700)
    report = dict(target=index['target'], version=index['version'], qt=index['qt'], layout=args.layout_sha256,
                  setup=args.setup_sha256, estimatedTreeBytes=peak, browser=args.browser if args.driver else None,
                  releaseAuthorized=False, cleanSystem=False, series=[])
    for i, masks in enumerate(batches, 1):
        with tempfile.TemporaryDirectory(dir=args.scratch, prefix='nm-') as name:
            report['series'].append(exercise(args, index, masks, Path(name).resolve(), i))
    require(medium(args) == index, 'Changed Full medium')
    steps = [step for series in report['series'] for step in series['steps'] if step['action'] != 'rollback']
    cases = [case for step in steps for case in step['cases']]
    report.update(selections=len(steps), responses=sum(case['responses'] for case in cases),
                  cases=len(cases), connected=sum(case['workspace'] for case in cases),
                  refused=sum(step.get('workspaceRejected', False) for step in steps),
                  browserCases=sum('browser' in case for case in cases))
    require(len({step['slot'] for step in steps}) == 7 and len(cases) == 11 and report['connected'] == 4 and
            report['refused'] == 3 and report['browserCases'] == (11 if args.driver else 0), 'Incomplete trial')
    raw = document(report)
    write_new(args.work/'verified.json', raw)
    print(digest(raw))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for key in ('full', 'scratch', 'work', 'driver'):
        cli.add_argument('--'+key, type=lambda s: Path(s).resolve(), required=key != 'driver')
    cli.add_argument('--layout-sha256', required=True)
    cli.add_argument('--setup-sha256', required=True)
    cli.add_argument('--browser', choices=('chromium', 'firefox'), default='chromium')
    run(cli.parse_args())
