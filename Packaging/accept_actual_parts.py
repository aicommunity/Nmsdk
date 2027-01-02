"""Windows .18 migration trial. Prepare pinned public data separately from the isolated installation."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import accept_actual as legacy
    from accept_sections import environment, medium, verify_tree
    from layout import digest, document, exact_tree, measure, object_pairs, ordinary, require, write_new
finally:
    sys.path.pop(0)


# SHA-256 of canonical {relative POSIX path: raw SHA-256} from the pinned Actual Installer.
# Neither the installer nor any of its programs is needed on the trial machine.
SAMPLES = 'cd42942a3fa6d271fae32a8e60ac66babe2a16e104951a2c88f486cd710d04c3'
REFERENCE = 'a88cabeda92d1306e223a7fec1ae7b6cae523ff6ffc1f084483c9f0803e2495e'
VERSION = '0.0.0.18'


def samples(folder):
    expected = {(prefix/name).as_posix() for prefix in (legacy.FIG, legacy.IRIS) for name in legacy.MODEL}
    expected.add((legacy.IRIS/'input_data.txt').as_posix())
    exact_tree(folder, expected)
    files = legacy.inventory(folder)
    require(digest(document(files)) == SAMPLES, 'Wrong legacy sample bytes')
    return files


def prepare(exe, folder):
    require(folder.is_absolute() and folder == folder.resolve() and folder.parent.is_dir()
            and not folder.is_relative_to(legacy.SOURCE) and not os.path.lexists(folder), 'New sample folder required')
    legacy.unpack_old(exe, folder)
    files = samples(folder)
    require(measure(exe) == (55342718, legacy.OLD), 'Old medium changed')
    print(document(dict(legacy=legacy.OLD, files=files, samples=SAMPLES)).decode(), end='')


def composition(index, developer):
    # Desktop explicitly selects Designer and examples. Console is automatic.
    parts = {'common', 'designer', 'console', 'examples', 'profiles'}
    if developer:
        parts.add('developer')
    files = {path: row for path, row in index['files'].items() if row['part'] in parts}
    require({row['part'] for row in files.values()} == parts, 'Incomplete desktop')
    wrapped = document(dict(choices='10000101' if developer else '00000101', layout=index))
    slot = digest(wrapped) + ('d' if developer else 'b')
    suffix = ',developer' if developer else ''
    wanted = dict(version=VERSION, developer=developer, activation=slot, requested='designer,examples'+suffix,
                  installed='designer,console,examples'+suffix, automatic='console', portal=False,
                  files=len(files), fileBytes=sum(row['size'] for row in files.values()))
    return files, wrapped, wanted


def inspect(root, index, active, replies):
    expected = [composition(index, dev) for dev in active]
    wanted = expected[0][2]
    for reply in replies:
        require(all(reply[k] == v for k, v in wanted.items()) and reply['testPackage'] is True
                and reply['pin'] == digest(document(index)), ('Wrong active desktop', reply))
    slots = [item['activation'] for _, _, item in expected]
    header = ('NeuroModeler current 1\n' + ''.join(slot+'\n' for slot in slots)).encode()
    require((root/'current').read_bytes() == header + digest(header).encode() + b'\n'
            and {p.name for p in (root/'versions').iterdir()} == set(slots), 'Unexpected activation history')
    for records, metadata, item in expected:
        version = root/'versions'/item['activation']
        require((version/'layout.json').read_bytes() == metadata, 'Changed activated index')
        verify_tree(version/'program', records)
    return wanted


def desktop_runtime(folder, files, wrapped, slot):
    # App/LauncherProfileLayout.h and Packaging/Launcher/Launch.cpp::extras.
    # Desktop has both programs, so the launcher generates two distinct INI files.
    base = (folder/'Bin').as_posix()
    ini = ('[General]\nAutoexecLastProjectFlag=0\nAutoStartProjectFlag=0\n'
           f'LibrariesPath={base}/\nClDescPath={base}/ClDesc/\nConfigsMainPath={base}/Configs/\n'
           f'WatchPresetsPath={base}/WatchPresets/\n\n[Server]\nAutostartServer=0\n'
           'BindAddress=127.0.0.1\n\n[Log]\nLogCreationMode=3\nDebugMode=0\nCoutLogMode=1\n'
           ).encode('mbcs' if os.name == 'nt' else 'utf8')
    expected = files.copy()
    for stem in ('NeuroModeler', 'NeuroModelerConsole'):
        program = 'Bin/Platform/Win/'+stem
        require(program+'.exe' in files and program+'.ini' not in files, 'Wrong desktop profile inputs')
        expected[program+'.ini'] = dict(size=len(ini), sha256=digest(ini), executable=False)
    verify_tree(folder, expected, wrapped, slot)


def exercise(args, index, temp):
    old, app, data = temp/'Old', temp/'App', temp/'Data'
    options = environment(temp/'Home')
    public = samples(args.samples)
    shutil.copytree(args.samples, old)
    require(samples(old) == public, 'Changed sample copy')
    legacy.fixture(old)
    original = legacy.inventory(old)
    write_new(args.work/'files.json', document(dict(public=public, snapshot=original)))
    setup = args.full/index['setup']['name']
    trust = ['--target', index['target'], '--approved', args.layout_sha256]
    calls, stages = [], []
    report = dict(legacy=legacy.OLD, samples=SAMPLES, legacyFiles=len(public), backupFiles=len(original),
                  version=index['version'], target=index['target'], layout=args.layout_sha256,
                  setup=args.setup_sha256, calls=calls, stages=stages, realLegacyInstall=False,
                  cleanSystemProven=False, releaseAuthorized=False)

    def invoke(label, args_list, expected=0):
        require(measure(setup)[1] == args.setup_sha256, 'Changed bootstrap')
        result = sp.run([setup, *args_list], stdin=sp.DEVNULL, capture_output=True, timeout=360, **options)
        write_new(args.work/(label+'.out'), result.stdout)
        write_new(args.work/(label+'.log'), result.stderr)
        calls.append(dict(name=label, code=result.returncode, stdout=digest(result.stdout), stderr=digest(result.stderr)))
        print(label, result.returncode, file=sys.stderr, flush=True)
        require(result.returncode == expected, (label, result.stdout[-350:], result.stderr[-350:]))
        return result.stdout

    def operation(action, label, plan=False, occupied=False):
        argv = [action, *trust, '--json']
        if action != 'verify':
            argv += ['--root', occupant if occupied else app]
        if action in ('verify', 'install', 'change'):
            argv += ['--mode', 'full', '--medium', args.full]
        if action == 'install':
            argv += ['--preset', 'desktop']
        if action == 'change':
            argv += ['--components', 'designer,examples,developer']
        if action not in ('verify', 'check'):
            argv += ['--plan' if plan else '--yes']
        reply = json.loads(invoke(label, argv, 65 if occupied else 0), object_pairs_hook=object_pairs)
        if occupied:
            require(reply['ok'] is False and reply['error'] == 'changed', ('Collision', reply))
        else:
            require(reply['ok'] is True and reply['operation'] == action and reply['downloadBytes'] == 0
                    and reply['target'] == index['target'] and reply['status'] == ('plan' if plan else 'done'),
                    ('Wrong receipt', reply))
        return reply

    def transition(action, order):
        operation(action, action+'-plan', plan=True)
        if action == 'install':
            require(not app.exists(), 'Preview created an installation')
        else:
            inspect(app, index, previous, [])
        change = operation(action, action)
        check = operation('check', action+'-check')
        stages.append(inspect(app, index, order, (change, check)))
        previous[:] = order

    def launch(label, *params, expected=0):
        out = invoke(label, ['--launch', '--root', app, '--data', data, *trust, '--edition', 'base',
                            '--activation', stages[-1]['activation'], 'console', '--', *params], expected)
        if params[0] == '--check-config':
            state = 'INVALID' if expected else 'VALID'
            require(('Configuration is '+state).encode() in out, 'Configuration status: '+label)
        return out

    previous = []
    operation('verify', 'verify')
    occupant = temp/'Occupied'
    shutil.copytree(old, occupant)
    operation('install', 'occupied-refused', occupied=True)
    require(legacy.inventory(occupant) == original, 'Changed occupied tree')
    transition('install', [False])
    slot = stages[0]['activation']
    rows, control = legacy.smoke.reference(app/'versions'/slot/'program')
    require(control == REFERENCE, 'Unexpected Fig5 reference')
    report['reference'] = control
    launch('initial', '--help')
    work, backup = data/'Profile/Configs', temp/'Backup'
    ordinary(work, True)
    transfers = [legacy.transfer(old, original, backup), legacy.transfer(old, original, backup)]
    require(transfers == ['created', 'identical'], 'Repeat transfer')
    report['transfer'] = transfers
    conflict = temp/'Conflict'
    shutil.copytree(backup, conflict)
    (conflict/'Work01/Project/README.md').write_bytes(b'changed after transfer\n')
    before = legacy.inventory(conflict)
    legacy.reject('Destination conflict', lambda: legacy.transfer(old, original, conflict))
    legacy.reject('Source revision changed', lambda: legacy.transfer(conflict, original, temp/'Refused'))
    require(legacy.inventory(conflict) == before and not (temp/'Refused').exists(), 'Conflict changed data')
    report['conflicts'] = ['occupied-root', 'destination-changed', 'source-changed']

    fig, iris = work/'OldFig5', work/'OldIris'
    for project, prefix in ((fig, legacy.FIG), (iris, legacy.IRIS)):
        shutil.copytree(backup/prefix, project)
        require(legacy.inventory(project) == legacy.inventory(old/prefix), 'Sample changed during transfer')
        launch(project.name, '--check-config', project/'project.ini')
    launch('calculate', '-c', fig/'project.ini', '-s', '-t', '0.4', '-x')
    traces = legacy.smoke.check_project(fig, args.work/'calculate.log', rows)
    report['signals'] = {key: len(samples_) for key, samples_ in traces.items()}

    relative = work/'Relative01'
    shutil.copytree(backup/'Work01', relative, ignore=shutil.ignore_patterns('StatisticLog', 'Archive01'))
    project, shared = relative/'Project', relative/'Shared/Parameters_00.xml'
    missing = work/'Missing01/Project'
    shutil.copytree(project, missing)
    launch('missing', '--check-config', missing/'project.ini', expected=1)
    diag = (args.work/'missing.log').read_bytes() + (args.work/'missing.out').read_bytes()
    require(b'Parameters_00.xml' in diag, 'Missing external dependency was not diagnosed')
    launch('relative', '--check-config', project/'project.ini')
    launch('relative-calculate', '-c', project/'project.ini', '-s', '-t', '0.4', '-x')
    report['relativeResult'] = legacy.check_variant(project, rows)
    prior = legacy.inventory(relative)

    local = work/'Rebound01'
    local.mkdir()
    for name in legacy.MODEL:
        if name != 'Parameters_00.xml':
            shutil.copyfile(backup/'Work01/Project'/name, local/name)
    shutil.copyfile(shared, local/'Reviewed_00.xml')
    ini = local/'project.ini'
    ini.write_bytes(ini.read_bytes().replace(b'../Shared/Parameters_00.xml', b'Reviewed_00.xml'))
    launch('rebound', '--check-config', ini)
    launch('personal', '-c', ini, '-s', '-t', '0.4', '-x')
    report['personal'] = legacy.check_variant(local, rows)
    require(report['relativeResult'] == report['personal'] and measure(shared)[1] ==
            original['Work01/Shared/Parameters_00.xml'] == measure(local/'Reviewed_00.xml')[1]
            and measure(local/'README.md')[1] == original['Work01/Project/README.md'], 'Lost personal edits')
    report['recordings'] = {}
    for key, folder in [('original', fig), ('shared', project), ('local', local)]:
        hashes = {}
        for channel in traces:
            signal = folder/'StatisticLog'/(channel+'.Output.txt')
            ordinary(signal)
            contents = signal.read_bytes()
            write_new(args.work/(key+'-'+signal.name), contents)
            hashes[channel] = digest(contents)
        report['recordings'][key] = hashes
    require(report['recordings']['shared'] == report['recordings']['local'], 'Different personal results')
    protected = legacy.inventory(work)
    write_new(args.work/'personal.json', document(protected))
    report['personalFiles'] = len(protected)

    def intact():
        require(legacy.inventory(old) == original == legacy.inventory(backup) == legacy.inventory(occupant),
                'Source or backup changed')
        require(legacy.inventory(conflict) == before and legacy.inventory(relative) == prior, 'Changed copy')
        require(legacy.inventory(work) == protected, 'Personal files changed')

    intact()
    transition('change', [True, False])
    intact()
    transition('rollback', [False, True])
    launch('reopen', '--check-config', ini)
    files, wrapped, _ = composition(index, False)
    desktop_runtime(data/'Runtime'/slot, files, wrapped, slot)
    intact()
    operation('remove', 'remove-plan', plan=True)
    inspect(app, index, previous, [])
    removed = operation('remove', 'remove')
    require(not app.exists() and not removed['folderRemains'] and not removed['retained']
            and removed['removed'] == sum(x['files'] for x in stages[:2]), 'Incomplete removal')
    intact()
    report.update(removed=removed['removed'], rolledBack=True, sourceUnchanged=True)
    return report


def run(args):
    require(os.name == 'nt', 'Windows trial required')
    for folder in (args.full, args.samples, args.work.parent, args.scratch):
        require(folder.is_absolute() and folder == folder.resolve(), 'Absolute ordinary path required')
        ordinary(folder, True)
    for dest in (args.work, args.scratch):
        for root in (legacy.SOURCE, args.full, args.samples):
            require(not dest.is_relative_to(root), 'Keep trial output separate')
    require(not os.path.lexists(args.work) and shutil.disk_usage(args.scratch).free >= 3 * 1024**3,
            'New report folder and sufficient space required')
    index = medium(args)
    require(index['version'] == VERSION and index['target'] == legacy.TARGET, 'Wrong release')
    args.work.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=args.scratch, prefix='a-') as name:
        report = exercise(args, index, Path(name))
    require(medium(args) == index and samples(args.samples), 'Changed input')
    raw = document(report)
    write_new(args.work/'verified.json', raw)
    print(digest(raw))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = cli.add_subparsers(dest='operation', required=True)
    prep = sub.add_parser('prepare', help='Read the pinned installer as data on the controller')
    prep.add_argument('--legacy', type=Path, required=True)
    trial = sub.add_parser('trial', help='Use only the 11 pinned samples and an extracted Full .18')
    for command in (prep, trial):
        command.add_argument('--samples', type=Path, required=True)
    for flag in ('full', 'work', 'scratch'):
        trial.add_argument('--'+flag, type=Path, required=True)
    for flag in ('layout', 'setup'):
        trial.add_argument('--'+flag+'-sha256', required=True)
    args = cli.parse_args()
    if args.operation == 'prepare':
        prepare(args.legacy, args.samples)
    else:
        run(args)
