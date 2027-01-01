"""Local Full .17 -> .18 trial. Pin both build reports independently. No GUI or external services."""
import argparse
from collections import Counter
from contextlib import ExitStack
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from types import SimpleNamespace

# Two installed versions and two runtime copies with the bundled Linux libraries.
LIMIT = 1024**3
CHOICE = 'course,control'


def build(s, catalog, report, pin, version):
    s.ordinary(report)
    s.require(s.sha(pin) and s.measure(report)[1] == pin, 'Wrong build report')
    record = s.load(report)
    source = SimpleNamespace(full=catalog, layout_sha256=record['layoutSha256'],
                             setup_sha256=record['setup']['sha256'])
    index = s.medium(source)
    rows = index['files']
    s.require(record['localTest'] is True and record['releaseAuthorized'] is False
              and index['version'] == version and all(record[k] == index[k] for k in
                  ('target', 'qt', 'version', 'setup', 'parts'))
              and record['counts'] == Counter(row['part'] for row in rows.values())
              and record['executables'] == {n: row['sha256'] for n, row in rows.items() if row['executable']},
              'Report does not describe this component medium')
    groups, files, wrapped, slot = s.choice(index, 5)
    s.require(','.join(groups) == CHOICE and s.load(catalog/'layout.json') == index, 'Unexpected selection')
    return SimpleNamespace(index=index, source=source, version=version, pin=source.layout_sha256,
                           setup=catalog/index['setup']['name'], slot=slot, files=files, wrapped=wrapped,
                           groups=groups, size=sum(f['size'] for f in files.values()),
                           evidence=dict(version=version, report=pin, layout=source.layout_sha256,
                                         setup=source.setup_sha256, activation=slot))


def exercise(s, releases, temp, logs):
    old, new = releases
    root, data = temp/'app', temp/'data'
    options = s.environment(temp/'home')
    target = old.index['target']
    trust = ['--target', target, '--approved', old.pin, '--approved', new.pin]
    steps = []
    calls = []

    def checked_tool(release):
        s.require(s.measure(release.setup)[1] == release.source.setup_sha256, 'Changed bootstrap')
        return release.setup

    def cli(label, operation, tool, busy=False):
        command = [checked_tool(tool), operation, '--root', root, *trust, '--json']
        media = operation in ('install', 'update')
        if media:
            command += ['--medium', tool.source.full, '--mode', 'full']
        if operation == 'install':
            command += ['--components', CHOICE]
        if operation != 'check':
            command.append('--yes')
        p = subprocess.run(command, cwd=options['cwd'], env=options['env'], creationflags=options['creationflags'],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
        name = f'{label}-{operation}'
        s.write_new(logs/(name+'.out'), p.stdout)
        s.write_new(logs/(name+'.err'), p.stderr)
        reply = json.loads(p.stdout, object_pairs_hook=s.object_pairs)
        if busy:
            s.require(p.returncode == 75 and reply['ok'] is False and reply['error'] == 'busy',
                      (name, p.returncode, reply))
        else:
            s.require(p.returncode == 0 and reply['ok'] is True and reply['status'] == 'done' and
                      reply['operation'] == operation and reply['target'] == target and
                      reply['mode'] == ('full' if media else 'installed') and reply['downloadBytes'] == 0,
                      (name, p.returncode, reply))
        calls.append(dict(label=name, bootstrap=tool.version, exit=p.returncode,
                          stdout=s.digest(p.stdout), stderr=s.digest(p.stderr)))
        return reply

    def inspect(release, slots, *replies):
        for reply in replies:
            expected = dict(activation=release.slot, pin=release.pin, version=release.version, portal=True,
                            requested=CHOICE, automatic='console', installed='console,'+CHOICE,
                            developer=False, files=len(release.files), fileBytes=release.size)
            s.require(all(reply[k] == v for k, v in expected.items()), ('Selection changed', reply))
        header = ('NeuroModeler current 1\n'+''.join(v.slot+'\n' for v in slots)).encode()
        current = (root/'current').read_bytes()
        s.require(current == header+s.digest(header).encode()+b'\n' and
                  {p.name for p in (root/'versions').iterdir()} == {v.slot for v in slots}, 'History mismatch')
        for v in slots:
            version = root/'versions'/v.slot
            s.require((version/'layout.json').read_bytes() == v.wrapped, 'Activated layout changed')
            s.verify_tree(version/'program', v.files)
        return s.digest(current)

    def boot(release, role):
        return [checked_tool(release), '--launch', '--root', root, '--data', data, *trust,
                '--edition', 'base', '--activation', release.slot, role, '--']

    workspace = ['--workspace', '@default']

    def dispatcher(release, name):
        cmd = [*boot(release, 'dispatcher'), *workspace, '--console', '@default', '--fig5', '@default',
               '--iris2022', '@default']
        return s.session(cmd, options, logs/(name+'-dispatcher.err'))

    def user_files():
        # Compare user documents and the actual queue separately from the per-activation Runtime.
        return {n: s.measure(data/n)[1] for n in ('.nm-user-root', 'Profile/notes.txt', 'Workspace/queue.json',
                'Projects/Fig5/Interface.xml', 'Projects/Fig5/Model_00.xml', 'Projects/Fig5/Parameters_00.xml',
                'Projects/Fig5/project.ini', 'Projects/Fig5/README.md')}

    sequence = [('01', 'install', old, [old]), ('03', 'update', new, [new, old]),
                ('04', 'rollback', old, [old, new]), ('05', 'rollback', new, [new, old])]
    baseline = None
    for label, action, release, slots in sequence:
        print(label, action, release.version, flush=True)
        reply = cli(label, action, old if action == 'install' else new)
        current = inspect(release, slots, reply, cli(label, 'check', release))
        runtime = data/'Runtime'/release.slot
        if baseline is None:
            # Seed a genuine, empty queue. Only the portal holds the session during the rejected update.
            with dispatcher(old, '01-seed') as ready:
                s.require(ready == 'READY', 'Cannot create private workspace')
            s.write_new(data/'Profile/notes.txt', b'Private project notes\n')
            shutil.copytree(runtime/s.FIG, data/'Projects/Fig5')
            baseline = user_files()
        s.require(user_files() == baseline, 'Lost personal data on '+action)
        live = action != 'install'
        with ExitStack() as context:
            if live:
                s.require(context.enter_context(dispatcher(release, label)) == 'READY', 'Dispatcher startup')
            command = [*boot(release, 'portal'), '--port', '0', *(workspace if live else [])]
            url = context.enter_context(s.session(command, options, logs/(label+'-portal.err')))
            address = re.fullmatch(r'http://127\.0\.0\.1:([1-9][0-9]{0,4})/', url)
            s.require(address and int(address[1]) <= 65535, 'Unexpected portal URL')
            port = int(address[1])
            case = s.responses(port, release.index, runtime, release.groups, live)
            if action == 'install':
                before = s.personal(data)
                failure = cli('02-busy', 'update', new, busy=True)
                s.require(inspect(old, slots) == current and s.personal(data) == before, 'Busy update changed files')
                status, _, page = s.get(port, '/')
                s.require(status == 200 and s.digest(page) == case['index'], 'Portal interrupted')
                refused = dict(exit=75, error=failure['error'], portalStillServing=True,
                               unchangedCurrent=current, unchangedPersonal=before)
        s.require(user_files() == baseline, 'Changed user files after shutdown')
        for v in slots:
            s.verify_tree(data/'Runtime'/v.slot, v.files, v.wrapped, v.slot)
        steps.append(dict(action=action, version=release.version, current=current, slot=release.slot,
                          requested=reply['requested'], installed=reply['installed'], automatic=reply['automatic'],
                          files=reply['files'], size=reply['fileBytes'], portal=case, stopped=True,
                          userFiles=s.digest(s.document(baseline))))
    s.require(steps[1]['current'] == steps[3]['current'] and steps[1]['portal'] == steps[3]['portal'],
              'Second rollback did not restore the updated release')
    before = s.personal(data)
    used = sum(p.stat().st_size for p in temp.rglob('*') if p.is_file())
    s.require(used < LIMIT, 'Trial data exceeded the disk budget')
    removed = cli('06', 'remove', new)
    s.require(removed['removed'] == sum(len(v.files) for v in releases) and not removed['folderRemains']
              and removed['retained'] == 0 and not root.exists(), 'Incomplete removal')
    s.require(s.personal(data) == before and user_files() == baseline, 'Removal modified private data')
    return dict(calls=calls, steps=steps, busy=refused, removed=removed['removed'], preserved=before,
                userFiles=baseline, beforeRemoveBytes=used)


def run(args):
    path = args.sections.resolve(strict=True)
    stamp = hashlib.sha256(path.read_bytes()).hexdigest()
    spec = importlib.util.spec_from_file_location('accept_sections', path)
    s = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(s)
    old = build(s, args.old, args.old_build, args.old_sha256, '0.0.0.17')
    new = build(s, args.new, args.new_build, args.new_sha256, '0.0.0.18')
    releases = (old, new)
    s.require(old.source.setup_sha256 != new.source.setup_sha256 and old.slot != new.slot and
              all(old.index[k] == new.index[k] for k in ('target', 'qt', 'files', 'parts')), 'Wrong update pair')
    work = args.work
    s.require(not any(work.is_relative_to(v.source.full) for v in releases), 'Keep trial outside Full')
    work.mkdir(mode=0o700, exist_ok=True)
    s.ordinary(work, True)
    s.require(not (work/'verified.json').exists(), 'Use a fresh report directory')
    logs = work/'logs'
    logs.mkdir(mode=0o700)
    budget = 2 * sum(v.size + len(v.wrapped) + len(v.files)*4096 for v in releases) + 32*1024**2
    s.require(budget <= min(LIMIT, shutil.disk_usage(work).free), 'Insufficient space for this pair of media')
    with tempfile.TemporaryDirectory(prefix='nm-', dir=work) as temp:
        report = exercise(s, releases, Path(temp), logs)
    for release in releases:
        s.require(s.medium(release.source) == release.index, 'Changed original medium')
    s.require(s.measure(path)[1] == stamp, 'Changed acceptance helper')
    report.update(target=old.index['target'], qt=old.index['qt'], media=[v.evidence for v in releases],
                  sections=stamp, script=s.measure(Path(__file__))[1], payload=s.digest(s.document(old.index['parts'])),
                  localTest=True, cleanSystem=False, releaseAuthorized=False)
    raw = s.document(report)
    s.write_new(work/'verified.json', raw)
    print(s.digest(raw))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('old', 'new', 'old-build', 'new-build', 'work'):
        parser.add_argument('--'+name, type=lambda s: Path(s).resolve(), required=True)
    for name in ('old', 'new'):
        parser.add_argument('--'+name+'-sha256', required=True, help='SHA-256 of '+name+' build report')
    parser.add_argument('--sections', type=Path, default=Path(__file__).with_name('accept_sections.py'))
    run(parser.parse_args())
