"""Assemble the local schema 3 trial from two approved SDK editions, one target per call.

No extraction of projects, no program execution and no network. Output uses the
standard layout writer. The reviewed binary pins are inputs, never learned from
a build by this command.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager, ExitStack
from collections import Counter
import json
from pathlib import Path
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import layout
    import standalone
    import web_parts
    from layout import digest, document, measure, ordinary, require
    from native import TARGETS, locations
    from packages import native_format
finally:
    sys.path.pop(0)

ROOT = layout.HERE.parent
VERSIONS = ('0.0.0.17', '0.0.0.18')  # Test media. Binaries retain their original labels.
PARTS = ('common', 'compute', 'console', 'control', 'course', 'designer', 'developer',
         'examples', 'portal', 'profiles', 'publications', 'services')
PROGRAMS = {'compute': 'NeuroModelerCompute', 'portal': 'NeuroModelerPortal',
            'control': 'NeuroModelerDispatcher'}
FIG5 = 'Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5/'
IRIS = 'Bin/Configs/StructuralTraining/Catalog/Profiles/Iris2022/'
PROFILE_NAMES = {prefix + leaf for prefix in (FIG5, IRIS) for leaf in
                 ('project.ini', 'README.md', 'Interface.xml', 'Model_00.xml', 'Parameters_00.xml')}
PROFILE_NAMES.add(IRIS + 'input_data.txt')
DATA = ('data/Fig5.dat', 'data/Fig5.json', 'data/Iris2022.json')
# DeliveryEvidence.installedSdk.media. In particular the Linux .7 with its
# rebuild kit is a different physical medium from the earlier .7 edition.
SOURCES = {
    'win-x64-qt5': ('0.0.0.9', 'c2b2f7d4427c82b596a6f1bf199194f717c43a65278f19289cd0885756185c9c',
                    '3d575255aa66abb86ccfcd83a774d9b41ff00cc931d66e7b23607f7dd2ae31c9'),
    'linux-x64-qt6': ('0.0.0.7', '77ea90f72fc2e88b3426647dc062e6eb0bbfd99fbb38f55b93daa8d6e09c78aa',
                      'cdfaa8e64b97dfedb01956ffc98265fecfbaeacec9a8b0f0048771b0c6ef7ead'),
}


def read_pins(path):
    ordinary(path)
    require(path.stat().st_size <= 4096, 'Oversized pin file')
    pins = layout.load(path)
    roles = {'setup', 'header', *PROGRAMS}
    require(type(pins) is dict and pins.keys() == roles | {'target'}
            and pins['target'] in SOURCES and all(layout.sha(pins[key]) for key in roles)
            and len({pins[key] for key in roles}) == len(roles), 'Invalid binary pins')
    return pins


@contextmanager
def source(full, target):
    """Check all three ZIPs, keeping the nested read-only member streams open."""
    platform, qt = TARGETS[target]
    version, stamp, pin = SOURCES[target]
    record = layout.load(ROOT / 'Docs/ResearchPortal/DeliveryEvidence.json')['installedSdk']['media'][platform]
    require(record['localTest'] is True and record['releaseAuthorized'] is False
            and (record['target'], record['version'], record['Full']['sha256'], record['layoutSha256'])
            == (target, version, stamp, pin), 'Different SDK reference')
    ordinary(full)
    require(full.stat().st_size == record['Full']['size'] and measure(full)[1] == stamp, 'Unreviewed source Full')
    with ExitStack() as stack:
        outer = stack.enter_context(zipfile.ZipFile(full))
        require(outer.getinfo('layout.json').file_size <= 16 * 1024**2, 'Source index size')
        raw = outer.read('layout.json')
        require(digest(raw) == pin, 'Wrong source index')
        doc = json.loads(raw, object_pairs_hook=layout.object_pairs)
        packets, setup = doc['parts'], doc['setup']
        require(document(doc) == raw and doc['schema'] == 1 and doc['target'] == target
                and doc['version'] == version and doc['qt'] == qt and packets == record['parts']
                and set(packets) == {'base', 'developer'}
                and packets['developer']['requiresBase'] == packets['base']['sha256'], 'Wrong source edition')
        layout.validate_names(doc['files'])
        expected = {setup['name']: dict(setup, executable=True), 'layout.json': layout.record(raw)[1]}
        for part, packet in packets.items():
            require(packet['path'] == 'payload/' + part + '.zip', 'Source package path')
            expected[packet['path']] = packet
        streams = standalone.members(outer, expected)
        require(layout.zip_stream(streams) == record['Full'], 'Noncanonical source Full')
        items = {}
        for part, packet in packets.items():
            stream = stack.enter_context(outer.open(packet['path']))
            archive = stack.enter_context(zipfile.ZipFile(stream))
            chosen = {n: row for n, row in doc['files'].items() if row['part'] == part}
            selected = standalone.members(archive, chosen)
            require(layout.zip_stream(selected) == dict(size=packet['size'], sha256=packet['sha256']),
                    'Noncanonical source payload: ' + part)
            items.update(selected)
        require(items.keys() == doc['files'].keys(), 'Unassigned SDK files')
        yield doc, items, streams['payload/developer.zip'][0]


def check_kit(items, files, version):
    """Only installed inputs, not probes in the future output directory."""
    def read(key):
        with items[key][0].open('rb') as f:
            return f.read().decode('utf-8')

    label = json.loads(read('Developer/PulseExample/SourceVersion.json'))['applicationLabel']
    require(label == version, 'Changed SDK identity')
    recipe = read('Developer/Rebuild/Build.cmake')
    installed = re.findall(r'check_file\("\$\{(program|here)\}/([^"]+)" "([0-9a-f]{64})"', recipe)
    dependencies = set()
    for prefix, path, stamp in installed:
        name = path if prefix == 'program' else 'Developer/Rebuild/' + path
        require(files[name]['sha256'] == stamp and files[name]['part'] in ('developer', 'designer'),
                'Missing or changed Developer input: ' + name)
        if files[name]['part'] != 'developer':
            dependencies.add(name)
    require(dependencies == {'Bin/ClDesc/PulseLibrary/Naming.json', 'Bin/Help/ru/components/ComponentGuide.json',
                             'Bin/Help/ru/components/properties.json'}, 'Changed Developer dependencies')
    return dict(applicationLabel=label, installedChecks=len(installed), designerInputs=sorted(dependencies))


def content(directory, header, pin, portal_program):
    """A pinned header addresses each exact content file. No directory glob intake."""
    ordinary(header)
    require(0 < header.stat().st_size <= 1024**2, 'Header size')
    raw = header.read_bytes()
    require(digest(raw) == pin, 'Wrong PortalContent.inc')
    parts = {g: {} for g in web_parts.GROUPS}
    exe = portal_program.read_bytes()
    for line in raw.splitlines():
        m = re.fullmatch(rb'    \{"([a-z]+)/([a-zA-Z0-9._/-]+)", "[^"]*", ([1-9][0-9]*), "([a-f0-9]{64})"\},', line)
        require(m, 'Invalid header entry')
        group, name, size, stamp = (value.decode('ascii') for value in m.groups())
        require(group in parts and name not in parts[group] and int(size) <= web_parts.MAX_FILE,
                'Unexpected header entry')
        key = group + '/' + name
        path = layout.safe_file(directory, key)
        require(path.stat().st_size == int(size), 'Changed content size: ' + key)
        body = path.read_bytes()
        require(digest(body) == stamp and stamp.encode('ascii') in exe, 'Portal/content mismatch: ' + key)
        parts[group][name] = body
    qrc = 'App/ResearchPortal/Portal.qrc'
    xml = layout.safe_file(ROOT, qrc).read_bytes().replace(b'\r\n', b'\n')
    require(digest(xml) == layout.load(web_parts.POLICY)['assets'][qrc], 'Unreviewed portal aliases')
    aliases = [e.attrib['alias'] for e in ET.fromstring(xml).iter('file')]
    assets = web_parts.validate(parts, aliases)
    require(web_parts.header(assets) == raw, 'Noncanonical content header')
    layout.exact_tree(directory, assets)
    return assets


def checked_program(path, stamp, target, kind='program'):
    ordinary(path)
    size, actual = measure(path)
    require(0 < size <= layout.LIMIT and actual == stamp, 'Wrong binary: ' + path.name)
    native_format(path, kind, target)
    return dict(size=size, sha256=actual, executable=True)


def prepare(doc, items, portal, header, setup, pins):
    target = doc['target']
    platform, web, dev, course = locations(target)
    suffix = '.exe' if target.startswith('win-') else ''
    bootstrap = checked_program(setup, pins['setup'], target, 'setup')
    require(pins['setup'] != doc['setup']['sha256'], 'Old setup')
    exe = {web + name + suffix: part for part, name in PROGRAMS.items()}
    files = standalone.partition(doc)
    files['license.txt']['part'] = 'common'
    for name in PROFILE_NAMES:
        require(files[name]['part'] == 'examples', 'Missing profile: ' + name)
        files[name]['part'] = 'profiles'
    require({n for n in files if n.startswith((FIG5, IRIS))} == PROFILE_NAMES, 'Unexpected profile files')
    for name, row in doc['files'].items():
        if row['part'] == 'developer':
            require(name.startswith(('Developer/', dev, course)), 'Unexpected Developer file')
            files[name] = row
        elif name.startswith(web):
            leaf = name[len(web):]
            require(row['executable'] == (name in exe), 'Unexpected service role: ' + name)
            if name in exe:
                part = exe[name]
                program = layout.safe_file(portal, leaf)
                new = dict(checked_program(program, pins[part], target), part=part)
                require(row['sha256'] != new['sha256'], 'Old service: ' + leaf)
                files[name] = new
                items[name] = program, new
            elif leaf.startswith('data/'):
                require(leaf in DATA and measure(layout.safe_file(portal, leaf)) == (row['size'], row['sha256']),
                        'Different reference data: ' + leaf)
                files[name] = dict(row, part='portal')
            else:
                files[name] = dict(row, part='services')
    require(files.keys() == doc['files'].keys(), 'Input file lost')
    required = {**exe, platform + 'NeuroModeler' + suffix: 'designer',
                platform + 'NeuroModelerConsole' + suffix: 'console',
                dev + 'NeuroModeler' + suffix: 'developer', dev + 'NeuroModelerConsole' + suffix: 'developer',
                course + 'NeuroModelerCourseCompute' + suffix: 'developer'}
    require({n: r['part'] for n, r in files.items() if r['executable']} == required, 'Executable roles')
    require(all(web + name in files for name in DATA), 'Incomplete portal data')
    assets = content(portal.parent / 'Content', header, pins['header'],
                     items[web + PROGRAMS['portal'] + suffix][0])
    for key, body in assets.items():
        name = 'Portal/Content/' + key
        require(name not in files, 'Duplicate content')
        files[name] = dict(layout.record(body)[1], part=key.split('/')[0], executable=False)
        items[name] = body, files[name]
    standalone.attach_muscles(items, files, ROOT)
    require(items.keys() == files.keys() and set(row['part'] for row in files.values()) == set(PARTS),
            'Incomplete component inventory')
    require(len(files) <= 32768, 'Too many installed files')
    sdk = check_kit(items, files, doc['version'])
    return files, (setup, bootstrap), sdk


def serialize(index, items, setup, developer, temp, catalog):
    """Build payloads or compute their exact fingerprints in memory during verification."""
    outer = {index['setup']['name']: setup}
    if catalog:
        (catalog / 'payload').mkdir(parents=True)
        executable = catalog / index['setup']['name']
        layout.write_new(executable, setup[0].read_bytes())
        if not index['target'].startswith('win-'):
            executable.chmod(0o755)
    for part in PARTS:
        key = 'payload/' + part + '.zip'
        selected = {n: items[n] for n, row in index['files'].items() if row['part'] == part}
        if temp is None:
            blob = layout.zip_stream(selected)
        elif part == 'developer' and not catalog:
            # The input stream was verified as a canonical package. Reuse it
            # directly in Full to avoid another large temporary file.
            blob = layout.zip_stream(selected)
            outer[key] = developer, blob
        else:
            path = catalog / key if catalog else temp / (part + '.zip')
            with path.open('xb') as f:
                blob = layout.zip_stream(selected, f)
            require(layout.same_archive(path, selected) == blob, 'Payload mismatch: ' + part)
            outer[key] = path, blob
        require(0 < sum(row['size'] for _, row in selected.values()) < blob['size'] <= 0x7fffffff,
                'Payload size: ' + part)
        index['parts'][part] = dict(path=key, **blob)
    raw = document(index)
    require(len(raw) <= 16 * 1024**2, 'Index size')
    outer['layout.json'] = layout.record(raw)
    return raw, outer


def verify_media(directory, mode, index, raw):
    """Read the selected output again, guided by the rebuilt (not supplied) index."""
    setup = index['setup']
    name = setup['name']
    lite = {name: dict(setup, executable=True), 'layout.json': layout.record(raw)[1]}
    full = {**lite, **{p['path']: p for p in index['parts'].values()}}
    names = set()
    if mode != 'archives':
        names.update('Catalog/' + key for key in full)
    else:
        names.add('layout.json')
    if mode != 'catalog':
        names.update(('Full.zip', 'Lite.zip'))
    layout.exact_tree(directory, names)
    results = {}
    if mode != 'archives':
        for key, row in full.items():
            path = directory / 'Catalog' / key
            require(measure(path) == (row['size'], row['sha256']), 'Catalog mismatch: ' + key)
        if sys.platform != 'win32' and not index['target'].startswith('win-'):
            require((directory / 'Catalog' / name).stat().st_mode & 0o111, 'Setup is not executable')
    else:
        require((directory / 'layout.json').read_bytes() == raw, 'Wrong layout companion')
    if mode != 'catalog':
        for kind, expected in (('Lite', lite), ('Full', full)):
            path = directory / (kind + '.zip')
            with zipfile.ZipFile(path) as archive:
                # The nested payload hashes were reconstructed from trusted inputs.
                # This also checks the actual modes, ordering and complete ZIP bytes.
                streams = standalone.members(archive, expected)
                results[kind] = layout.same_archive(path, streams)
    return results


def compose(full, portal, header, setup, pins, output=None, *, mode='both', verify=False, version=VERSIONS[-1]):
    require(version in VERSIONS, 'Unknown trial')
    require(mode in ('both', 'archives', 'catalog'), 'Unknown medium')
    pins = read_pins(pins)
    target = pins['target']
    write = output is not None and not verify
    require(not verify or output is not None, 'Verification needs a directory')
    if write:
        require(output.parent.is_dir() and not output.exists() and not output.is_symlink(),
                'Use a new output directory')
    with source(full, target) as (doc, items, developer), ExitStack() as stack:
        files, bootstrap, sdk = prepare(doc, items, portal, header, setup, pins)
        setup_name = doc['setup']['name']
        index = dict(schema=3, distribution='components', target=target, version=version,
                     qt=doc['qt'], files=files, parts={},
                     setup=dict(name=setup_name, size=bootstrap[1]['size'], sha256=pins['setup']))
        temp = catalog = None
        ready = output
        if write:
            temp = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='.nm-media-', dir=output.parent)))
            ready = temp / 'ready'
            ready.mkdir()
            if mode != 'archives':
                catalog = ready / 'Catalog'
        raw, outer = serialize(index, items, bootstrap, developer, temp, catalog)
        old = doc['parts']['developer']
        require(index['parts']['developer'] == {k: old[k] for k in ('path', 'size', 'sha256')},
                'Developer package changed')
        summary = dict(localTest=True, releaseAuthorized=False, testedInstallation=False,
                       sourceFull=SOURCES[target][1], sourceLayout=SOURCES[target][2], target=target,
                       sdk=sdk, version=version, qt=doc['qt'], setup=index['setup'], parts=index['parts'],
                       header=pins['header'], layoutSha256=digest(raw), musclesLF=standalone.MUSCLE_PIN,
                       counts=dict(Counter(row['part'] for row in files.values())),
                       mode=mode, inspectOnly=output is None, verifyOnly=verify,
                       executables={name: row['sha256'] for name, row in files.items() if row['executable']})
        if write:
            layout.write_new((catalog or ready) / 'layout.json', raw)
            if mode != 'catalog':
                for kind, entries in (('Lite', {k: outer[k] for k in (setup_name, 'layout.json')}), ('Full', outer)):
                    with (ready / (kind + '.zip')).open('xb') as f:
                        layout.zip_stream(entries, f)
        if ready:
            summary.update(verify_media(ready, mode, index, raw))
        if write:
            require(not output.exists() and not output.is_symlink(), 'Destination exists')
            ready.rename(output)
        return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--version', choices=VERSIONS, default=VERSIONS[-1])
    parser.add_argument('--local-test', action='store_true', required=True)
    for name in ('full', 'portal', 'header', 'setup', 'pins'):
        parser.add_argument('--' + name, type=Path, required=True)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--catalog-only', dest='mode', action='store_const', const='catalog')
    modes.add_argument('--archives-only', dest='mode', action='store_const', const='archives')
    parser.set_defaults(mode='both')
    dest = parser.add_mutually_exclusive_group(required=True)
    dest.add_argument('--output', type=Path)
    dest.add_argument('--inspect-only', action='store_true')
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.verify and not args.output:
        parser.error('--verify requires --output')
    try:
        result = compose(args.full, args.portal, args.header, args.setup, args.pins, args.output,
                         mode=args.mode, verify=args.verify, version=args.version)
    except (OSError, KeyError, TypeError, ValueError, zipfile.BadZipFile, ET.ParseError) as exc:
        print('Components: ' + str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
