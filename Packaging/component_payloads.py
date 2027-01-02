"""Prepare the eleven shared payloads once for Lite and Full. Do not create incomplete installers."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import component_media as components
import distribution_identity as identity
import layout
from layout import digest, document, measure, require
from native import locations
from packages import native_format
from release import version_ok
from standalone import check_examples
from standalone_snapshot import RUNTIMES
sys.path.pop(0)


BASE = {
    'windows': '30ee6b88ee8368ef0317e954ad78b4aafda9d308fbcaa25ea5ac991fa78b9408',
    'linux': '6de23ac07cca3c6d43d639b9406fb9e331168a652a7143be2ba764f07637e86b',
}
PARTS = set(components.PARTS) - {'developer'}
DESKTOP = {'common', 'designer', 'console', 'examples', 'profiles'}


def medium(archive, pin, system, desktop, *, developer=False):
    """Use only verified non-program inputs from the preceding Full."""
    require(not (desktop and developer), 'Separate media required')
    layout.ordinary(archive)
    require(layout.sha(pin) and measure(archive)[1] == pin, 'Wrong medium digest')
    payloads = ('console', 'designer', 'examples') if desktop else ('services',)
    if developer:
        payloads = ('developer',)
    keys = {'layout.json', *('payload/' + k + '.zip' for k in payloads)}
    if desktop:
        keys.add('NeuroModelerSetup' + ('.exe' if system == 'windows' else ''))
    if system == 'windows':
        with zipfile.ZipFile(archive) as z:
            blobs = {k: z.read(k) for k in keys}
    else:
        prefix = ('Standalone' if desktop else 'Full') + '/Medium/'
        blobs = {}
        with tarfile.open(archive, 'r|gz') as tar:
            for entry in tar:
                if entry.name.startswith(prefix) and entry.name[len(prefix):] in keys:
                    key = entry.name[len(prefix):]
                    require(entry.isfile() and key not in blobs, 'Unexpected medium entry')
                    blobs[key] = tar.extractfile(entry).read()
    doc = json.loads(blobs['layout.json'])
    require(blobs.keys() == keys and document(doc) == blobs['layout.json'] and
            doc['distribution'] == ('standalone' if desktop else 'components') and
            doc['target'] == RUNTIMES[system][0], 'Wrong distribution')
    result = {}
    for part in payloads:
        name = 'payload/' + part + '.zip'
        raw = blobs[name]
        require(doc['parts'][part] == dict(path=name, size=len(raw), sha256=digest(raw)), 'Wrong part')
        with zipfile.ZipFile(BytesIO(raw)) as z:
            members = {n for n, r in doc['files'].items() if r['part'] == part}
            require(z.namelist() == sorted(members), 'Unexpected payload names')
            for n in members:
                row = doc['files'][n]
                if developer and (row['executable'] or n.startswith('Developer/')):
                    continue
                body = z.read(n)
                require(len(body) == row['size'] and digest(body) == row['sha256']
                        and (desktop or not row['executable']), 'Wrong input: ' + n)
                result[n] = body
    setup = blobs.get(doc['setup']['name'])
    if desktop:
        require(digest(setup) == doc['setup']['sha256'] and len(setup) == doc['setup']['size'], 'Wrong installer')
    return doc, result, setup


def catalog(files, original):
    """No payload, web resource or desktop file may silently move between editions."""
    records = {k: row for k, row in original.items() if row['part'] in PARTS}
    require(records.keys() == files.keys(), 'Review changes in the component inventory')
    layout.validate_names(files)
    updated = {key: dict(row, size=len(files[key]), sha256=digest(files[key])) for key, row in records.items()}
    require({row['part'] for row in updated.values()} == PARTS, 'Missing package')
    check_examples(updated)
    return updated


def emit(data, files, out):
    result = {}
    for part in sorted(PARTS):
        entries = {n: (data[n], r) for n, r in files.items() if r['part'] == part}
        path = out / (part + '.zip')
        with path.open('xb') as f:
            blob = layout.zip_stream(entries, f)
        require(layout.same_archive(path, entries) == blob, 'Payload mismatch: ' + part)
        result[part] = dict(path='payload/' + path.name, **blob)
    return result


def stamp(blob, app, kind, report):
    key = kind + '/' + app
    require(dict(bytes=len(blob), sha256=digest(blob)) == report['images'][key], 'Wrong executable: ' + key)
    identity.check_bytes(blob, app, kind, report['version'], report['snapshot'])


def stage(a):
    layout.ordinary(a.report)
    require(layout.sha(a.report_sha256) and measure(a.report)[1] == a.report_sha256, 'Wrong build report')
    report = layout.load(a.report)
    system = report['system']
    version = report['version']
    require(system in BASE and version_ok(version) and version.startswith('0.0.0.')
            and int(version.split('.')[-1]) > 20, 'Expected a new local trial')
    layout.ordinary(a.snapshot)
    require(measure(a.snapshot)[1] == report['snapshot'], 'Wrong build source')
    reference, data, _ = medium(a.runtime, BASE[system], system, False)
    desktop, programs, setup = medium(a.standalone, a.standalone_sha256, system, True)
    gui, web, dev, course = locations(reference['target'])
    ext = '.exe' if system == 'windows' else ''
    require(version == desktop['version'] and reference['qt'] == desktop['qt'], 'Mixed editions')
    roles = {gui + name + ext: (name, 'standard') for name in ('NeuroModeler', 'NeuroModelerConsole')}
    roles['NeuroModelerLauncher' + ext] = ('NeuroModelerLauncher', 'launcher')
    names = {k for k, r in reference['files'].items() if r['part'] in DESKTOP}
    require(names == programs.keys() and roles.keys() ==
            {k for k, r in desktop['files'].items() if r['executable']}, 'Different desktop')
    data.update(programs)
    stamp(setup, 'NeuroModelerSetup', 'installer', report)
    for n, (app, kind) in roles.items():
        stamp(programs[n], app, kind, report)

    # Developer images are verified here, but remain outside the shared packages.
    verified = {}
    for app, kind in [('NeuroModelerPortal', 'modular'), ('NeuroModelerDispatcher', 'standard'),
                      ('NeuroModelerCompute', 'standard'), ('NeuroModeler', 'developer'),
                      ('NeuroModelerConsole', 'developer'), ('NeuroModelerCourseCompute', 'developer')]:
        path = layout.safe_file(a.components, kind + '/' + app + ext)
        native_format(path, 'program', reference['target'])
        image = path.read_bytes()
        stamp(image, app, kind, report)
        if kind == 'developer':
            key = (course if app.endswith('CourseCompute') else dev) + path.name
            verified[key] = digest(image)
        else:
            data[web + path.name] = image
            roles[web + path.name] = app, kind
    modular = a.components/'modular'
    header = layout.safe_file(modular, 'PortalContent.inc')
    content = components.content(modular/'Content', header, measure(header)[1], modular/('NeuroModelerPortal' + ext))
    data.update({'Portal/Content/' + name: body for name, body in content.items()})
    with zipfile.ZipFile(a.snapshot) as z:
        for key in components.DATA:
            name = 'Bin/Configs/NeuronLab/References/Fig5.dat' if key.endswith('.dat') else 'App/ResearchPortal/' + key
            body = z.read(name)
            require(digest(body) == reference['files'][web + key]['sha256'], 'Review changed pilot data')
            data[web + key] = body
    files = catalog(data, reference['files'])
    require(roles.keys() == {k for k, r in files.items() if r['executable']}, 'Unexpected service image')
    require(a.output.parent.is_dir() and not a.output.is_symlink() and not a.output.exists(), 'Choose a new folder')
    a.output.mkdir()
    folder = a.output/'payload'
    folder.mkdir()
    parts = emit(data, files, folder)
    # This is deliberately not layout.json. Rebuild inputs still need a separate check.
    prepared = dict(schema=1, system=system, version=version, scope='local-test', releaseAuthorized=False,
                    snapshot=report['snapshot'], builds=a.report_sha256, standalone=a.standalone_sha256,
                    runtime=BASE[system], setup=desktop['setup'], parts=parts, files=files,
                    developerImages=verified, missing=['developer'])
    layout.write_new(a.output/'prepared.json', document(prepared))
    return dict(parts=len(parts), files=len(files), content=len(content), images=len(roles)+1,
                developerImages=len(verified), prepared=digest(document(prepared)))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('runtime', 'standalone', 'components', 'report', 'snapshot', 'output'):
        cli.add_argument('--' + name, type=Path, required=True)
    for name in ('report-sha256', 'standalone-sha256'):
        cli.add_argument('--' + name, required=True)
    print(json.dumps(stage(cli.parse_args()), indent=2))
