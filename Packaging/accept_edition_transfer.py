"""Exercise verified local media: separate desktop transfer or schema-1 Full to schema-3 Full."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
from types import SimpleNamespace
import zlib

import accept_sections as sections
from layout import digest, document, exact_tree, load, measure, object_pairs, ordinary, require, write_new

NAMES = 'designer console examples course publications control compute developer'.split()
BASE = ','.join(NAMES[:-1])
DESKTOP = 'designer,examples'
REFERENCE = 'a88cabeda92d1306e223a7fec1ae7b6cae523ff6ffc1f084483c9f0803e2495e'
PLATFORM = 'windows' if os.name == 'nt' else 'linux'
TARGET = 'win-x64-qt5' if os.name == 'nt' else 'linux-x64-qt6'
BOOT = 'NeuroModelerSetup' + sections.SUFFIX
GENERATOR = 'StatisticLog/PGenerator.Output.txt'


def media(folder, schema, pin):
    ordinary(folder, True)
    ordinary(folder/'layout.json')
    require(measure(folder/'layout.json')[1] == pin, 'Wrong medium')
    item = load(folder/'layout.json')
    require(item['target'] == TARGET and item['schema'] == schema and item['setup']['name'] == BOOT
            and item['version'].startswith('0.0.0.') and digest(document(item)) == pin, 'Unexpected layout')
    names = {1: {'base', 'developer'}, 2: {'console', 'designer', 'examples'}, 3: sections.ARCHIVES}[schema]
    require(set(item['parts']) == names, 'Unexpected archives')
    exact_tree(folder, {BOOT, 'layout.json', *(f'payload/{n}.zip' for n in names)})
    for k, row in item['parts'].items():
        name = f'payload/{k}.zip'
        require(row['path'] == name and measure(folder/name) == (row['size'], row['sha256']), name)
    require(measure(folder/BOOT) == (item['setup']['size'], item['setup']['sha256']), 'Unexpected bootstrap')
    return SimpleNamespace(index=item, folder=folder, pin=pin, mode='standalone' if schema == 2 else 'full',
                           tool=folder/BOOT, stamp=item['setup']['sha256'])


def selection(source, requested='', developer=False):
    """Derive expected contents independently of the setup response."""
    index = source.index
    if index['schema'] == 3:
        masks = {BASE: 127, BASE+',developer': 255, DESKTOP: 5, DESKTOP+',course': 13}
        mask = masks[requested]
        parts = set(sections.ARCHIVES)
        if mask == 127:
            parts.remove('developer')
        elif mask in (5, 13):
            parts = {'common', 'designer', 'console', 'examples', 'profiles'}
            if mask == 13:
                parts.update(('portal', 'services', 'course'))
        developer = mask == 255
        wrapped = document(dict(choices=format(mask, '08b'), layout=index))
    else:
        require(not requested and (not developer or index['schema'] == 1), 'Wrong historical choice')
        parts = set(index['parts'])
        if not developer:
            parts.discard('developer')
        wrapped = document(index)
    files = {n: v for n, v in index['files'].items() if v['part'] in parts}
    return SimpleNamespace(source=source, version=index['version'], files=files, requested=requested,
                           developer=developer, wrapped=wrapped, slot=digest(wrapped)+('d' if developer else 'b'))


def match(reply, state):
    require(reply['version'] == state.version and reply['pin'] == state.source.pin
            and reply['developer'] is state.developer and reply['files'] == len(state.files)
            and reply['fileBytes'] == sum(row['size'] for row in state.files.values()), 'Wrong active release')
    if state.requested:
        requested = set(state.requested.split(','))
        installed = requested.copy()
        if 'developer' in installed:
            installed.add('designer')
        if installed & {'designer', 'control', 'compute'}:
            installed.add('console')
        automatic = ','.join(k for k in NAMES if k in installed-requested)
        installed = [k for k in NAMES if k in installed]
        require(reply['activation'] == state.slot and reply['requested'] == state.requested
                and reply['automatic'] == automatic and reply['installed'] == ','.join(installed)
                and reply['portal'] == (sections.PORTAL in state.files), 'Wrong component set')


def history(root, slots):
    header = ('NeuroModeler current 1\n'+''.join(s.slot+'\n' for s in slots)).encode()
    current = (root/'current').read_bytes()
    require(current == header+digest(header).encode()+b'\n'
            and {p.name for p in (root/'versions').iterdir()} == {s.slot for s in slots}
            and not (root/'.next').exists(), 'Unexpected history')
    for s in slots:
        version = root/'versions'/s.slot
        require((version/'layout.json').read_bytes() == s.wrapped, 'Layout was replaced')
        sections.verify_tree(version/'program', s.files)
    return digest(current)


def documents(path):
    files = {}
    for p in path.rglob('*'):
        key = p.relative_to(path).as_posix()
        if p.is_symlink():
            # glog keeps a relative pointer to its latest Linux log. Compare both
            # the pointer and the ordinary sibling file, never traverse a link.
            tag = re.fullmatch(r'Profile/Platform/(?:Developer-)?Linux/EventsLog/NeuroModeler\.(INFO|WARNING)', key)
            require(os.name != 'nt' and tag, 'Unexpected link: ' + key)
            target = os.readlink(p)
            require(re.fullmatch(r'NeuroModeler\.[A-Za-z0-9._-]+\.log\.'+tag[1]+r'\.[0-9]{8}-[0-9]{6}\.[0-9]+',
                                 target), 'Wrong log target')
            ordinary(p.parent/target)
            files[key] = ('link', digest(os.fsencode(target)))
            continue
        ordinary(p, p.is_dir())
        if p.is_file():
            files[key] = measure(p)
    return files


def stimulus(project, reference):
    """Validate the edited input separately from the paired output comparisons."""
    raw = zlib.decompress(reference.read_bytes()[4:])
    require(digest(raw) == REFERENCE and len(raw) == 3200*72, 'Wrong reference')
    expected = [r[8]/2 for r in struct.iter_unpack('<9d', raw)]
    traces = {}
    for name in ('PGenerator', 'CSNM', 'IaF'):
        lines = (project/'StatisticLog'/(name+'.Output.txt')).read_text(encoding='utf-8-sig').splitlines()
        require(len(lines) == 3200, 'Incomplete trace')
        values = bytearray()
        for i, line in enumerate(lines):
            row = tuple(map(float, line.replace(',', '.').split()))
            require(len(row) == (3 if name == 'PGenerator' else 5) and all(map(math.isfinite, row))
                    and row[0] == i and abs(row[1]-i/8000) <= 1e-12, 'Invalid recorded sample')
            if name == 'PGenerator':
                require(row[2] == expected[i], ('Lost custom amplitude', i, row[2], expected[i]))
            values.extend(struct.pack('<'+'d'*len(row), *row))
        traces[name] = digest(bytes(values))
    return traces


def run(args):
    separate = args.case == 'standalone'
    developer = args.case == 'developer'
    old_proof = load(args.proof/'StandaloneEvidence.json')['packages'][PLATFORM]
    full_proof = load(args.proof/'ModularEvidence.json')['media'][PLATFORM]['0.0.0.18']
    old = media(args.previous, 2 if separate else 1,
                old_proof['layoutSha256'] if separate else old_proof['sourceLayoutSha256'])
    new = media(args.full, 3, full_proof['layout'])
    require(new.index['version'] == '0.0.0.18' and new.stamp == full_proof['setup']['sha256']
            and old.index['version'] == old_proof['version'], 'Wrong trial editions')
    work = args.work
    require(work.is_absolute() and work.resolve() == work and not work.exists(), 'New absolute path required')
    ordinary(work.parent, True)
    work.mkdir(mode=0o700)
    options = sections.environment(work/'home')
    options['env'].update(NMSDK_LAB_HOME=str(work/'lab'), NMSDK_TRAINING_USER_DIR=str(work/'training'))
    data = work/'data'
    original = work/'a'
    destination = work/'b' if separate else original
    logs = work/'logs'
    logs.mkdir()
    trust = ['--target', TARGET, '--approved', old.pin, '--approved', new.pin]
    calls, stages = [], []
    protected = {}
    report = dict(case=args.case, target=TARGET, previous=old.pin, latest=new.pin,
                  previousTool=old.stamp, latestTool=new.stamp, calls=calls, stages=stages,
                  cleanSystem=False, releaseAuthorized=False, actualInstaller=False)
    initial = selection(old)
    first = selection(old, developer=developer)
    upgraded = selection(new, DESKTOP if separate else BASE+(',developer' if developer else ''))
    extra = selection(new, DESKTOP+',course') if separate else None

    def checked(source):
        require(measure(source.tool)[1] == source.stamp, 'Bootstrap changed')
        return source.tool

    def invoke(label, cmd, code=0):
        proc = subprocess.run(cmd, capture_output=True, timeout=360, stdin=subprocess.DEVNULL, **options)
        print(label, proc.returncode, flush=True)
        for suffix, raw in (('.out', proc.stdout), ('.err', proc.stderr)):
            write_new(logs/(label+suffix), raw)
        calls.append(dict(name=label, exit=proc.returncode, stdout=digest(proc.stdout), stderr=digest(proc.stderr)))
        require(proc.returncode == code, (label, proc.returncode, proc.stdout[-200:], proc.stderr[-200:]))
        return proc.stdout

    def cli(label, operation, root, source, requested='', plan=False, reject=False):
        cmd = [checked(source), operation, '--root', root, *trust, '--json']
        if operation in ('install', 'update', 'developer', 'change'):
            cmd.extend(['--medium', source.folder, '--mode', source.mode])
        if requested:
            cmd.extend(['--components', requested])
        if operation != 'check':
            cmd.append('--plan' if plan else '--yes')
        result = json.loads(invoke(label, cmd, 65 if reject else 0), object_pairs_hook=object_pairs)
        if reject:
            require(result['ok'] is False and result['error'] == 'changed', 'Wrong rejection')
        else:
            require(result['ok'] is True and result['operation'] == operation
                    and result['status'] == ('plan' if plan else 'done')
                    and result['target'] == TARGET and result['downloadBytes'] == 0, 'Unexpected setup status')
        return result

    def unchanged():
        require(all(measure(data/name) == pair for name, pair in protected.items()), 'Personal data changed')

    def switch(label, operation, root, source, slots, choices=''):
        before = (root/'current').read_bytes() if root.exists() else None
        plan = cli(label+'-plan', operation, root, source, choices, plan=True)
        match(plan, slots[0])
        require((root/'current').read_bytes() == before if before else not root.exists(), 'Preview activated files')
        unchanged()
        result = cli(label+'-apply', operation, root, source, choices)
        match(result, slots[0])
        match(cli(label+'-check', 'check', root, source), slots[0])
        unchanged()
        current = history(root, slots)
        stages.append(dict(name=label, action=operation, version=slots[0].version, current=current,
                           slots=[s.slot for s in slots], components=slots[0].requested,
                           developer=slots[0].developer, files=len(slots[0].files)))
        return result

    def launch(root, state, role):
        cmd = [checked(state.source), '--launch', '--root', root, '--data', data, *trust,
               '--edition', 'developer' if state.developer else 'base']
        if state.requested:
            cmd.extend(['--activation', state.slot])
        return cmd + [role, '--']

    def calculate(label, root, state):
        unchanged()
        cmd = launch(root, state, 'console')
        result = invoke(label+'-read', [*cmd, '--check-config', project/'project.ini'])
        require(b'Configuration is VALID' in result and b'Channels loaded: 1/1' in result and
                b'Errors: 0' in result and b'Model empty: No' in result, 'Cannot reopen private project')
        unchanged()
        trial = data/'Results'/label
        shutil.copytree(project, trial)
        require(not (trial/'StatisticLog').exists(), 'Old samples in fresh trial')
        invoke(label+'-calc', [*cmd, '--config', trial/'project.ini', '--start-calc', '--calc-time', '0.4',
                               '--exit-after-calc'])
        program = root/'versions'/state.slot/'program'
        traces = stimulus(trial, program/'Bin/Configs/NeuronLab/References/Fig5.dat')
        if report.get('traces'):
            require(report['traces'] == traces, 'Different outputs after switch')
        report['traces'] = traces
        stages[-1]['signals'] = traces
        for path in (trial/'StatisticLog').glob('*.Output.txt'):
            protected[path.relative_to(data).as_posix()] = measure(path)
        unchanged()
        runtime = data/'Runtime'/state.slot
        executable = state.files[sections.CONSOLE]['sha256']
        require(measure(runtime/sections.CONSOLE)[1] == executable and
                (runtime/'layout.json').read_bytes() == state.wrapped, 'Wrong runtime')
        if state.developer:
            example = data/'Results'/(label+'-Pulse')
            shutil.copytree(program/'Developer/PulseExample/Example01', example)
            invoke(label+'-pulse', [*launch(root, state, 'developer-console'), '--config', example/'project.ini',
                                    '--start-calc', '--calc-time', '0.024', '--exit-after-calc'])
            signal = example/'StatisticLog/Stimulus.Output.txt'
            rows = signal.read_text(encoding='utf-8-sig').splitlines()
            require(len(rows) == 24, 'Missing Pulse samples')
            for n, line in enumerate(rows):
                tick, t, y = map(float, line.replace(',', '.').split())
                require(tick == n and abs(t-n/1000) <= 1e-12 and
                        y == (0.75 if 2 <= n % 8 <= 4 else 0), 'Unexpected Pulse output')
            protected[signal.relative_to(data).as_posix()] = measure(signal)
            stages[-1]['pulse'] = measure(signal)[1]
        if sections.PORTAL in state.files:
            command = [*launch(root, state, 'portal'), '--port', '0']
            with sections.session(command, options, logs/(label+'-portal.err')) as url:
                address = re.fullmatch(r'http://127\.0\.0\.1:([1-9][0-9]{0,4})/', url)
                require(address and int(address[1]) <= 65535, 'Unexpected portal address')
                port = int(address[1])
                status, _, page = sections.get(port, '/')
                require(status == 200 and page, 'Portal not serving the start page')
                if state.requested:
                    parts = [n for n in sections.SECTIONS if n in state.requested.split(',')]
                    proof = sections.responses(port, state.source.index, runtime, parts, False)
                    require(proof['index'] == digest(page), 'Changed start page')
                    stages[-1]['responses'] = proof['responses']
            binary = measure(runtime/sections.PORTAL)[1]
            require(binary == state.files[sections.PORTAL]['sha256'], 'Wrong portal')
            stages[-1].update(portal=binary, page=digest(page))
        sections.verify_tree(program, state.files)
        unchanged()

    def remove(label, root, source, slots):
        history(root, slots)
        before = documents(data)
        count = sum(len(s.files) for s in slots)
        preview = cli(label+'-plan', 'remove', root, source, plan=True)
        require(preview['files'] == count and root.is_dir(), 'Wrong removal preview')
        result = cli(label+'-apply', 'remove', root, source)
        require(result['removed'] == count and result['retained'] == 0 and not result['folderRemains']
                and not root.exists() and before == documents(data), 'Removal changed private files')
        unchanged()
        report[label] = dict(removed=count, preserved=len(before), snapshot=digest(document(before)))

    switch('01', 'install', original, old, [initial])
    earlier = [initial] if not developer else [first, initial]
    if developer:
        switch('02', 'developer', original, old, earlier)
    invoke('03-version', [*launch(original, first, 'console'), '--version'])
    project = data/'Projects'/'My Fig5'
    shutil.copytree(original/'versions'/first.slot/'program'/sections.FIG, project)
    parameters = project/'Parameters_00.xml'
    base = parameters.read_bytes()
    require(base.count(b'>1</Amplitude>') == 1, 'Unexpected source parameters')
    parameters.write_bytes(base.replace(b'>1</Amplitude>', b'>0.5</Amplitude>'))
    write_new(data/'Profile'/'notes.txt', 'Fig5. Амплитуда генератора 0,5.\n'.encode())
    write_new(data/'Workspace'/'notes.txt', b'Private project. Keep the original and the results.\n')
    for name in ['.nm-user-root', 'Profile/notes.txt', 'Workspace/notes.txt',
                 *('Projects/'+n for n in documents(data/'Projects'))]:
        protected[name] = measure(data/name)
    report['personal'] = dict(protected)
    report['originalParameters'] = digest(base)
    calculate('03', original, first)
    changed = sorted(name for name in first.files.keys() & upgraded.files.keys()
                     if first.files[name]['sha256'] != upgraded.files[name]['sha256'])
    added = sorted(upgraded.files.keys()-first.files.keys())
    missing = sorted(first.files.keys()-upgraded.files.keys())
    report['difference'] = dict(changed=changed, added=len(added), addedDigest=digest(document(added)), missing=missing)
    if separate:
        require(not changed and not added and not missing, 'Different desktop files')
        before, private = history(original, earlier), documents(data)
        rejected = cli('04-blocked', 'update', original, new, reject=True)
        require(history(original, earlier) == before and private == documents(data), 'Rejected update made changes')
        report['refused'] = dict(error=rejected['error'], current=before, snapshot=digest(document(private)))
        switch('05', 'install', destination, new, [upgraded], DESKTOP)
        calculate('05', destination, upgraded)
        switch('06', 'change', destination, new, [extra, upgraded], extra.requested)
        calculate('06', destination, extra)
        switch('07', 'rollback', destination, new, [upgraded, extra])
        calculate('07', destination, upgraded)
        require(stages[1]['slots'][0] == stages[-1]['slots'][0], 'Desktop not restored')
        remove('08-remove-full', destination, new, [upgraded, extra])
        require(history(original, earlier) == before, 'Original edition changed')
        match(cli('09-check', 'check', original, old), first)
        stages.append(dict(name='09', action='return', version=first.version, current=before,
                           slots=[first.slot], components='', developer=False, files=len(first.files)))
        calculate('09', original, first)
        remove('10-remove-original', original, old, earlier)
    else:
        require(not missing and len(added) == 108 and set(changed) ==
                {sections.PORTAL, sections.DISPATCHER, sections.WEB+'NeuroModelerCompute'+sections.SUFFIX},
                'Expected a real payload change')
        updated = [upgraded, *earlier]
        switch('04', 'update', original, new, updated)
        calculate('04', original, upgraded)
        # The new bootstrap understands both schemas. The old one handles its original active version.
        switch('05', 'rollback', original, new, [first, upgraded, *earlier[1:]])
        calculate('05', original, first)
        reused = switch('06', 'update', original, new, updated)
        require(reused['candidateBytes'] == 0, 'Did not reuse validated release')
        calculate('06', original, upgraded)
        before, after, restored, again = stages[-4:]
        require(before['portal'] != after['portal'] and before['page'] != after['page']
                and after['current'] == again['current'], 'No observed portal switch')
        for a, b in ((before, restored), (after, again)):
            require(all(a[k] == b[k] for k in ('portal', 'page', 'signals', 'files', 'version'))
                    and a.get('pulse') == b.get('pulse'), 'Program or signal changed after return')
        remove('07-remove-full', original, new, updated)
    unchanged()
    report.update(protected=len(protected), protectedDigest=digest(document(protected)),
                  control=REFERENCE, samples=3200, amplitude=0.5)
    write_new(logs/'report.json', document(report))
    print(digest(document(report)), flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('previous', 'full', 'proof', 'work'):
        cli.add_argument('--'+name, type=Path, required=True)
    cli.add_argument('--case', choices=('standalone', 'base', 'developer'), required=True)
    run(cli.parse_args())
