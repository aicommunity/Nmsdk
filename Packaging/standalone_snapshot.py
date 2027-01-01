"""Assemble the private standalone trial from new programs and reviewed desktop dependencies.

The previous archive supplies the runtime and partitioning only. No installation,
network, untrusted script execution or selection of files from a user's profile.
"""
import argparse
from gzip import GzipFile
from io import BytesIO
import json
from pathlib import Path
import shutil
import sys
import tarfile
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout
from distribution_identity import inspect_image
from layout import digest, document, measure, require
from LinuxFull import boot_media as boot
from native import locations
from packages import native_format
from release import STYLES, canonical_hash, policy_tools, version_ok
import standalone
sys.path.pop(0)

RUNTIMES = {
    'windows': ('win-x64-qt5', '56e68993e78dd6675e3066d2d5415e72a2c329544794b62ffb7f047fa858a805'),
    'linux': ('linux-x64-qt6', '02db6889e9ccc1dbd9316e3d9e7610e73488be38e84f1acf21ae7bb4a8ff9ec3'),
}
ROLES = {'NeuroModelerSetup': 'installer', 'NeuroModelerLauncher': 'launcher',
         'NeuroModeler': 'standard', 'NeuroModelerConsole': 'standard'}


def source_assets(snapshot, pin, platform):
    """Match the data used for both builds, including the filtered dictionaries."""
    layout.ordinary(snapshot)
    require(layout.sha(pin) and measure(snapshot)[1] == pin, 'Wrong source archive')
    lock = layout.load(layout.HERE / 'Inputs.json')
    src = layout.HERE.parent
    profile = policy_tools(src, lock)
    policy = profile.read_policy()
    data = {}
    with zipfile.ZipFile(snapshot) as z:
        require(len(z.namelist()) == len(set(z.namelist())), 'Duplicate source inputs')
        for leaf, key in [('public_inputs.json', 'profileSha256'), ('public_profile.py', 'toolSha256')]:
            require(canonical_hash(leaf, z.read('Scripts/Distribution/' + leaf)) == lock[key],
                    'Different source review')
        forbidden = profile.check_guards(policy, z.read)
        profile.check_units(policy, z.read, forbidden, False)
        for name, stamp in policy['inputs'].items():
            require(profile.content_id(name, z.read(name)) == stamp, 'Changed public metadata')
        generated = profile.dictionaries(policy, z.read)
        for name, stamp in policy['assets'].items():
            if not name.startswith(('Bin/', STYLES)):
                continue
            body = generated[name] if name in generated else z.read(name)
            require(profile.content_id(name, body) == stamp == lock['pins'][name]
                    and not profile.forbidden(body, forbidden), 'Unreviewed resource: ' + name)
            dest = platform + 'Styles/' + name[len(STYLES):] if name.startswith(STYLES) else name
            require(dest not in data, 'Duplicate resource: ' + dest)
            data[dest] = body
        data['license.txt'] = z.read('license.txt')
        require(canonical_hash('license.txt', data['license.txt']) == lock['pins']['license.txt'],
                'Changed licence')
    for key, blob in standalone.muscle_inputs(src).items():
        require(key not in data, 'Duplicate MC-Muscles resource')
        data[key] = blob
    return data


def dependencies(archive, system):
    """Return original names and runtime bytes from one immutable reference."""
    target, pin = RUNTIMES[system]
    layout.ordinary(archive)
    require(measure(archive)[1] == pin, 'Wrong dependency archive')
    outer = {}
    if system == 'windows':
        with zipfile.ZipFile(archive) as z:
            media = {key: z.read(key) for key in z.namelist()}
    else:
        media = {}
        with tarfile.open(archive, 'r:gz') as tar:
            for entry in tar:
                if entry.isdir():
                    continue
                require(entry.isfile() and entry.name.startswith('Standalone/'), 'Unexpected archive entry')
                key = entry.name.removeprefix('Standalone/')
                if key.startswith('Medium/'):
                    media[key.removeprefix('Medium/')] = tar.extractfile(entry).read()
                elif key != boot.START:
                    outer[key] = tar.extractfile(entry).read()
    index = json.loads(media['layout.json'])
    require(index['version'] == '0.0.0.20' and index['distribution'] == 'standalone'
            and index['target'] == target and index['schema'] == 2, 'Wrong dependency layout')
    platform = locations(target)[0]
    runtime = {}
    for part in ('console', 'designer'):
        info = index['parts'][part]
        raw = media[info['path']]
        require(digest(raw) == info['sha256'], 'Changed runtime payload')
        with zipfile.ZipFile(BytesIO(raw)) as z:
            for key in z.namelist():
                row = index['files'][key]
                if key.startswith(platform) and not row['executable'] and not key.startswith(platform + 'Styles/'):
                    blob = z.read(key)
                    require(row['part'] == part and len(blob) == row['size'] and digest(blob) == row['sha256'],
                            'Invalid dependency: ' + key)
                    runtime[key] = blob
    return index, runtime, outer


def applications(folder, system, version, snapshot, report, report_pin):
    layout.ordinary(report)
    require(layout.sha(report_pin) and measure(report)[1] == report_pin, 'Changed build report')
    proof = layout.load(report)
    require(proof['system'] == system and proof['version'] == version and proof['snapshot'] == snapshot,
            'Mismatched assembly inputs')
    ext = '.exe' if system == 'windows' else ''
    result = {}
    for app, kind in ROLES.items():
        path = layout.safe_file(folder, app + ext)
        row = inspect_image(path, app, kind, version, snapshot)
        require(proof['images'][kind + '/' + app] == row, 'Changed program: ' + app)
        native_format(path, 'setup' if kind == 'installer' else 'program', RUNTIMES[system][0])
        result[app] = path, dict(size=row['bytes'], sha256=row['sha256'], executable=True)
    return result


def linux_archive(path, outer, medium, *, kind="Standalone"):
    """Write Linux permissions into tar, independent of the producer filesystem."""
    require(digest((boot.HERE/'StartNeuroModeler.in').read_text(encoding='utf-8').encode()) ==
            '9d574454168908e1929828216db64c41ba2641d1d4765d4ed4f642980ed6e972',
            'Review the Linux startup script')
    require(kind in ('Standalone', 'Lite', 'Full'), 'Unexpected archive kind')
    files = dict(outer)
    with zipfile.ZipFile(medium) as z:
        files.update({'Medium/' + name: z.read(name) for name in z.namelist()})
    dirs = {parent.as_posix() for key in files for parent in Path(key).parents if parent != Path('.')}
    files[boot.START] = boot.launcher({n: digest(b) for n, b in files.items()}, dirs)
    names = ['', *sorted(dirs | files.keys())]
    with path.open('xb') as f, GzipFile(filename='', fileobj=f, mode='wb', mtime=0, compresslevel=5) as gz, \
            tarfile.open(fileobj=gz, mode='w|', format=tarfile.USTAR_FORMAT) as tar:
        for key in names:
            ent = tarfile.TarInfo(kind + '/' + key if key else kind)
            if key in files:
                ent.mode = 0o500 if key in (boot.START, 'Medium/' + boot.BOOT) else 0o400
                ent.size = len(files[key])
                tar.addfile(ent, BytesIO(files[key]))
            else:
                ent.type = tarfile.DIRTYPE
                ent.mode = 0o500
                tar.addfile(ent)
    with tarfile.open(path, 'r:gz') as tar:
        actual = []
        for ent in tar:
            require(ent.name == kind or ent.name.startswith(kind + '/'), 'Wrong archive root')
            key = ent.name.removeprefix(kind).removeprefix('/')
            actual.append(key)
            if key in files:
                require(ent.isfile() and tar.extractfile(ent).read() == files[key], 'Changed tar entry')
                require(ent.mode == (0o500 if key in (boot.START, 'Medium/' + boot.BOOT) else 0o400),
                        'Changed tar file mode')
            else:
                require(ent.isdir() and ent.mode == 0o500, 'Wrong tar directory')
        require(actual == names, 'Unexpected Linux archive contents')
    return digest(files[boot.START])


def assemble(a):
    version, system = a.version, a.system
    require(version_ok(version) and version.startswith('0.0.0.') and int(version.split('.')[-1]) > 20,
            'Local test sequence after the reference medium required')
    require(a.output.parent.is_dir() and not a.output.exists() and not a.output.is_symlink(),
            'Select a new output directory')
    apps = applications(a.programs, system, version, a.snapshot_sha256, a.report, a.report_sha256)
    index, runtime, outer = dependencies(a.runtime, system)
    platform = locations(index['target'])[0]
    assets = source_assets(a.snapshot, a.snapshot_sha256, platform)
    require(not runtime.keys() & assets.keys(), 'Runtime overlaps content')
    inputs = {n: layout.record(b) for n, b in {**runtime, **assets}.items()}
    setup, bootstrap = apps.pop('NeuroModelerSetup')
    for app, (path, info) in apps.items():
        dest = ('' if app == 'NeuroModelerLauncher' else platform) + path.name
        require(dest not in inputs, 'Executable overlap')
        inputs[dest] = path, info
    require(inputs.keys() == index['files'].keys(), 'Review changes in standalone layout')
    files = {}
    for key, (src, info) in inputs.items():
        old = index['files'][key]
        executable = info.get('executable', False)
        require(executable == old['executable'], 'Unexpected executable: ' + key)
        files[key] = dict(info, part=old['part'], executable=executable)
    layout.validate_names(files)
    if system == 'linux':
        for name, blob in outer.items():
            require(digest(blob) == files[platform + name]['sha256'], 'Different setup dependency: ' + name)
    examples = standalone.check_examples(files)
    index['version'] = version
    with tempfile.TemporaryDirectory(dir=a.output.parent) as tmp:
        work = Path(tmp)
        info = standalone.assemble(index, inputs, files, setup, bootstrap['sha256'], work)
        ready = work/'verified'
        medium = ready/'Standalone.zip'
        output = medium
        report = dict(schema=1, localTest=True, releaseAuthorized=False, system=system,
                      version=version, snapshot=a.snapshot_sha256, builds=a.report_sha256,
                      dependencies=RUNTIMES[system][1], nativeFiles=len(runtime), resources=len(assets),
                      programs={key: row['sha256'] for key, row in files.items() if row['executable']},
                      setup=bootstrap['sha256'], examples=examples, layout=info['layoutSha256'])
        if system == 'linux':
            output = ready/'Standalone.tar.gz'
            report['start'] = linux_archive(output, outer, medium)
        size, stamp = measure(output)
        report['archive'] = dict(name=output.name, bytes=size, sha256=stamp)
        a.output.mkdir()
        for path in (output, ready/'layout.json'):
            shutil.copyfile(path, a.output/path.name)
            require(measure(path) == measure(a.output/path.name), 'Copy failed')
        layout.write_new(a.output/'result.json', document(report))
        return report


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument('--system', choices=RUNTIMES, required=True)
    for name in ('snapshot', 'programs', 'report', 'runtime', 'output'):
        cli.add_argument('--' + name, type=Path, required=True)
    for name in ('version', 'snapshot-sha256', 'report-sha256'):
        cli.add_argument('--' + name, required=True)
    print(json.dumps(assemble(cli.parse_args()), indent=2, sort_keys=True))
