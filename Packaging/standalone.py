"""Build or inspect the offline standalone trial with all approved examples. Never run either installer."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import sys
import tempfile
import zipfile

import layout
from layout import digest, document, measure, ordinary, require
from native import TARGETS, locations, native_files
from packages import native_format

# Deliberately separate from the release inventory. Both the entire input
# medium and the canonical schema 1 index must match a reviewed local trial.
FULL = {
    'c2b2f7d4427c82b596a6f1bf199194f717c43a65278f19289cd0885756185c9c':
        ('win-x64-qt5', '0.0.0.9', '3d575255aa66abb86ccfcd83a774d9b41ff00cc931d66e7b23607f7dd2ae31c9'),
    'd907af3d45e49673434397fb1dbfc08f9339e709db13bae362c19463d7a47692':
        ('linux-x64-qt6', '0.0.0.7', '94d9b2669067cbbb234bd67d24417043a4607c971bd812296389710230983cac'),
}
# Sorted case-sensitive project paths, LF between names. The source schema 1
# medium predates MC-Muscles. Schema 2/3 must contain the same final collection.
APPROVED_PROJECTS = (340, '624223070c9bced44ba52f4f57b193163b0aad582e2c8ce986eb76b241bbc383')
PROJECTS = (338, '0d41490003ea55ebc5b035d22121708149f0e9b1b75f70c25c8e80fc84182a91')
PARTS = ('console', 'designer', 'examples')
RESOURCES = ('Bin/ClDesc/', 'Bin/Help/', 'Bin/Styles/', 'Bin/WatchPresets/',
             'Bin/WatchTemplates/', 'Bin/Docs/')
EMPTY = 'Bin/Configs/SpikeSamples/Classifier/SpikeIrisClassifier/Description.rtf'


class Member:
    """Read an unextracted member through layout.checked_chunks."""
    def __init__(self, archive, name):
        self.archive, self.name = archive, name

    def open(self, mode):
        require(mode == 'rb', 'Read-only source')
        return self.archive.open(self.name)


def members(archive, expected):
    require(archive.namelist() == sorted(expected), 'Unexpected or missing ZIP members')
    for info in archive.infolist():
        row = expected[info.filename]
        mode = 0o100755 if row.get('executable') else 0o100644
        require(info.compress_type == zipfile.ZIP_STORED and info.file_size == row['size']
                and info.external_attr >> 16 == mode, 'Incorrect ZIP entry: ' + info.filename)
    return {n: (Member(archive, n), row) for n, row in expected.items()}


@contextmanager
def source(full):
    ordinary(full)
    size, stamp = measure(full)
    require(stamp in FULL, 'Unreviewed Full archive')
    target, version, pin = FULL[stamp]
    with zipfile.ZipFile(full) as outer:
        require(outer.getinfo('layout.json').file_size <= 16 * 1024**2, 'Index size')
        raw = outer.read('layout.json')
        require(digest(raw) == pin, 'Wrong source index')
        doc = json.loads(raw, object_pairs_hook=layout.object_pairs)
        require(document(doc) == raw and doc['schema'] == 1 and doc['target'] == target
                and doc['version'] == version and doc['qt'] == TARGETS[target][1], 'Wrong source edition')
        setup, packets, files = doc['setup'], doc['parts'], doc['files']
        require(set(packets) == {'base', 'developer'} and
                packets['developer']['requiresBase'] == packets['base']['sha256'], 'Wrong source pair')
        layout.validate_names(files)
        require(set(row['part'] for row in files.values()) == set(packets), 'Wrong source parts')
        expected = {setup['name']: dict(setup, executable=True), 'layout.json': layout.record(raw)[1]}
        for part, packet in packets.items():
            require(packet['path'] == 'payload/' + part + '.zip', 'Wrong source payload name')
            expected[packet['path']] = packet
        # Reconstruct the canonical outer stream, checking the old bootstrap and
        # both payload hashes, including the contents we will not redistribute.
        require(layout.zip_stream(members(outer, expected)) == dict(size=size, sha256=stamp),
                'Noncanonical Full archive')
        for part in ('developer', 'base'):
            packet = packets[part]
            selected = {n: row for n, row in files.items() if row['part'] == part}
            with outer.open(packet['path']) as stream, zipfile.ZipFile(stream) as inner:
                items = members(inner, selected)
                require(layout.zip_stream(items) == dict(size=packet['size'], sha256=packet['sha256']),
                        'Noncanonical payload: ' + part)
                if part == 'base':
                    yield doc, items, dict(fullSha256=stamp, sourceLayoutSha256=pin)


def console_runtime(name):
    # The designer requires the console. Keep common dependencies with it.
    if name.startswith(('Styles/', 'plugins/platforms/', 'plugins/iconengines/',
                        'plugins/imageformats/', 'plugins/styles/')):
        return False
    return not Path(name).name.startswith((
        'Qt5Charts', 'Qt5Gui', 'Qt5Svg', 'Qt5Widgets', 'libQt6Charts', 'libQt6Gui',
        'libQt6Svg', 'libQt6Widgets', 'libQt6OpenGL', 'libQt6Xcb', 'libGL', 'libEGL',
        'libOpenGL', 'libX', 'libxcb', 'libxkb', 'd3dcompiler_', 'opengl32sw', 'libICE',
        'libSM.', 'libfontconfig', 'libharfbuzz', 'libgraphite', 'libjpeg', 'libmd4c'))


def partition(doc):
    target = doc['target']
    win = target.startswith('win-')
    platform, portal, _, _ = locations(target)
    native = {n for n in native_files(target, core22=not win, vc143=win) if n.startswith(platform)}
    suffix = '.exe' if win else ''
    programs = {platform + 'NeuroModeler' + suffix: 'designer',
                platform + 'NeuroModelerConsole' + suffix: 'console'}
    files = {}
    for name, row in doc['files'].items():
        if row['part'] != 'base' or name.startswith(portal):
            continue
        require(row['executable'] is (name in programs), 'Unexpected executable flag: ' + name)
        require(0 < row['size'] <= layout.LIMIT or
                (name == EMPTY and row['size'] == 0 and row['sha256'] == digest(b'')), 'Wrong file size')
        if name.startswith('Bin/Configs/'):
            part = 'examples'
        elif name.startswith(RESOURCES):
            part = 'designer'
        elif name == 'license.txt':
            part = 'console'
        else:
            require(name in native or name.startswith(platform + 'Styles/'), 'Unlisted base file: ' + name)
            part = programs.get(name, 'console' if console_runtime(name[len(platform):]) else 'designer')
        files[name] = dict(row, part=part)
    require(native <= files.keys() and 'license.txt' in files, 'Incomplete desktop runtime or license')
    projects = sorted(n for n, row in files.items()
                      if row['part'] == 'examples' and n.lower().endswith('/project.ini'))
    require((len(projects), digest('\n'.join(projects).encode())) == PROJECTS, 'Changed source project set')
    return files


# Source data of the two historical MC-Muscles projects, not an installed profile.
# Preserve Windows and Linux paths exactly. Never include History.xml or local settings.
MUSCLE_ROOT = 'Bin/Configs/SpikeSamples/MC-Muscles/'
MUSCLE_NAMES = ('MC-M-00-EyeMuscle', 'MC-M-01-EyeMuscle')
MUSCLE_FILES = ('Description.rtf', 'Interface.xml', 'model.xml', 'Parameters.xml', 'Project.ini', 'README.md')
MUSCLE_PIN = '7fc51a4b1e840af26382bbd345b4ecf0d21ed2564422032292fc2fb571440ae9'


def muscle_inputs(source):
    names = [MUSCLE_ROOT + 'README.md']
    names += [MUSCLE_ROOT + group + '/' + name for group in MUSCLE_NAMES for name in MUSCLE_FILES]
    approved = {}
    for name in names:
        path = layout.safe_file(source, name)
        require(0 < path.stat().st_size <= 1024**2, 'Unexpected sample size')
        approved[name] = path.read_bytes().replace(b'\r\n', b'\n')
    require(digest(document({n: digest(data) for n, data in approved.items()})) == MUSCLE_PIN,
            'Unreviewed MC-Muscles input')
    return approved


def check_examples(files):
    """Count the desktop selection. Schema 3 also installs two shared profiles."""
    projects = []
    for name, row in files.items():
        require('mc0-rcn' not in name.casefold(), 'MC0-RCN is repository only')
        config = name.startswith('Bin/Configs/')
        require(config == (row['part'] in ('examples', 'profiles')), 'Unexpected sample location')
        if config:
            require(not row['executable'], 'Executable sample')
            if name.lower().endswith('/project.ini'):
                projects.append(name)
    fingerprint = digest('\n'.join(sorted(projects)).encode())
    require((len(projects), fingerprint) == APPROVED_PROJECTS, 'Changed approved project set')
    return dict(included=len(projects), pathsSha256=fingerprint, repositoryOnly=['MC0-RCN'], missing=[])


def attach_muscles(items, files, source):
    for name, data in muscle_inputs(source).items():
        require(name not in files and name not in items, 'Duplicate sample')
        row = dict(part='examples', size=len(data), sha256=digest(data), executable=False)
        items[name] = (data, row)
        files[name] = row
    layout.validate_names(files)
    return check_examples(files)


def assemble(doc, source_items, files, setup, setup_sha256, folder):
    ordinary(setup)
    size, stamp = measure(setup)
    require(0 < size <= layout.LIMIT and layout.sha(setup_sha256) and stamp == setup_sha256
            and stamp != doc['setup']['sha256'], 'Expected the reviewed new setup')
    native_format(setup, 'setup', doc['target'])
    bootstrap = dict(name=doc['setup']['name'], size=size, sha256=stamp)
    index = dict(schema=2, distribution='standalone', target=doc['target'], version=doc['version'],
                 qt=doc['qt'], files=files, parts={}, setup=bootstrap)
    outer = {bootstrap['name']: (setup, dict(bootstrap, executable=True))}
    for part in PARTS:
        items = {n: source_items[n] for n, row in files.items() if row['part'] == part}
        require(items, 'Empty ' + part)
        path = folder / (part + '.zip')
        with path.open('xb') as f:
            blob = layout.zip_stream(items, f)
        require(0 < blob['size'] <= 0x7fffffff and layout.same_archive(path, items) == blob,
                'Payload verification failed')
        key = 'payload/' + path.name
        index['parts'][part] = dict(path=key, **blob)
        outer[key] = (path, blob)
    raw = document(index)
    require(len(raw) <= 16 * 1024**2, 'Index size')
    outer['layout.json'] = layout.record(raw)
    ready = folder / 'verified'
    ready.mkdir()
    layout.write_new(ready / 'layout.json', raw)
    archive = ready / 'Standalone.zip'
    with archive.open('xb') as f:
        blob = layout.zip_stream(outer, f)
    require(layout.same_archive(archive, outer) == blob and (ready / 'layout.json').read_bytes() == raw,
            'Standalone verification failed')
    return dict(layoutSha256=digest(raw), Standalone=blob, parts=index['parts'], setup=bootstrap)


def compose(full, setup=None, setup_sha256=None, output=None, *, muscles=True):
    require(muscles is True, 'Both MC-Muscles projects are required')
    inspect = output is None
    require((inspect and setup is None and setup_sha256 is None) or
            (not inspect and setup is not None and setup_sha256 is not None), 'Incomplete build arguments')
    with source(full) as (doc, items, result):
        files = partition(doc)
        examples = attach_muscles(items, files, Path(__file__).resolve().parents[1])
        result['musclesLF'] = MUSCLE_PIN
        result.update(target=doc['target'], version=doc['version'], qt=doc['qt'], localTest=True,
                      releaseAuthorized=False, inspectOnly=inspect, partial=False,
                      examples=examples,
                      counts={p: sum(f['part'] == p for f in files.values()) for p in PARTS})
        if not inspect:
            require(output.parent.is_dir() and not output.exists() and not output.is_symlink(),
                    'Use a new output directory')
            with tempfile.TemporaryDirectory(prefix='.nm-standalone-', dir=output.parent) as tmp:
                folder = Path(tmp)
                result.update(assemble(doc, items, files, setup, setup_sha256, folder))
                require(not output.exists() and not output.is_symlink(), 'Destination exists')
                (folder / 'verified').rename(output)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--local-test', action='store_true', required=True)
    parser.add_argument('--full', type=Path, required=True)
    parser.add_argument('--inspect-only', action='store_true')
    parser.add_argument('--include-muscles', action='store_true', help='Accepted for older build commands. Both projects are always included.')
    parser.add_argument('--setup', type=Path)
    parser.add_argument('--setup-sha256')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.inspect_only != (args.output is None):
        parser.error('Choose --inspect-only or --setup FILE --setup-sha256 HEX --output NEW_DIRECTORY')
    try:
        result = compose(args.full, args.setup, args.setup_sha256, args.output)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        print('Standalone: ' + str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
