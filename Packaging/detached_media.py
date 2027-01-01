"""Repackage approved local fixtures with matched C++ Setup and installed Launcher binaries."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import layout
from LinuxFull import boot_media as boot
sys.path.pop(0)
from layout import document, measure, require

VERSION = '0.0.0.20'
KINDS = ('Full', 'Standalone', 'Lite')


def checked(path, pin):
    layout.ordinary(path)
    size, stamp = measure(path)
    require(size and stamp == pin, 'Wrong SHA-256 for '+path.name)
    return dict(size=size, sha256=stamp)


def input_index(folder, kind, expected, target):
    layout.ordinary(folder, True)
    main = folder/'layout.json'
    checked(main, expected)
    index = json.loads(main.read_bytes())
    require(index['target'] == target and index['schema'] == (2 if kind == 'Standalone' else 3)
            and document(index) == main.read_bytes(), 'Unexpected layout')
    names = {index['setup']['name'], 'layout.json'}
    if kind != 'Lite':
        names.update(r['path'] for r in index['parts'].values())
    layout.exact_tree(folder, names)
    checked(folder/index['setup']['name'], index['setup']['sha256'])
    return index


def new_members(index, launcher, binary, fonts=None):
    standalone = index['distribution'] == 'standalone'
    def add(part, key, src, row, executable):
        require(key not in index['files'] and part in index['parts'], 'Conflicting resource '+key)
        info = dict(**row, part=part, executable=executable)
        index['files'][key] = info
        additions.setdefault(part, {})[key] = (src, info)
    additions = {}
    add('console' if standalone else 'common', launcher.name, launcher, binary, True)
    if fonts:
        info = checked(fonts, json.loads((HERE/'LinuxFull/Desktop04.json').read_bytes())['fonts'])
        add('designer', 'Bin/Platform/Linux/fonts.conf', fonts, info, False)
        if not standalone:
            add('developer', 'Bin/Platform/Developer-Linux/fonts.conf', fonts, info, False)
    return additions


def payload(folder, output, index, part, extra):
    record = index['parts'][part]
    src = folder/record['path']
    dest = output/record['path']
    require(checked(src, record['sha256'])['size'] == record['size'], 'Wrong archive size')
    if not extra:
        shutil.copyfile(src, dest)
        checked(dest, record['sha256'])
        return
    with zipfile.ZipFile(src) as z:
        names = sorted(z.namelist())
        items = {name: (zipfile.Path(z, name), row) for name, row in index['files'].items()
                 if row['part'] == part and name not in extra}
        require(names == sorted(items), 'Wrong source members')
        items.update(extra)
        with dest.open('xb') as f:
            stamp = layout.zip_stream(items, f)
        require(layout.same_archive(dest, items) == stamp, 'Wrong new payload')
        record.update(stamp)


def linux_input(root, proof):
    evidence = json.loads((proof/'LinuxStartup.json').read_bytes())
    for name in ('fonts.conf', 'StartNeuroModeler.in', 'boot_media.py', 'Base19.json', 'Desktop04.json'):
        checked(HERE/'LinuxFull'/name, evidence['inputs'][name])
    # The archived programs are not executed. Reconstruct the verified outer
    # Qt tree using the already authenticated Full payloads and base profile.
    extra = boot.prepare.source_files(root/'Full/lib', boot.supplements())
    return ({k: evidence['media'][k]['layout'] for k in KINDS}, extra)


def windows_input(proof):
    parts = json.loads((proof/'ModularEvidence.json').read_bytes())['media']['windows']['0.0.0.18']
    desktop = json.loads((proof/'StandaloneEvidence.json').read_bytes())['packages']['windows']
    return {'Full': parts['layout'], 'Lite': parts['layout'], 'Standalone': desktop['layoutSha256']}


def create(root, dest, tools, target, setup_sha, launcher_sha, proof):
    linux = target == 'linux-x64-qt6'
    ext = '' if linux else '.exe'
    require(not dest.exists() and not dest.is_symlink() and dest.parent.is_dir(), 'Use a new output directory')
    setup = tools/('NeuroModelerSetup'+ext)
    launcher = tools/('NeuroModelerLauncher'+ext)
    setup_record = dict(name=setup.name, **checked(setup, setup_sha))
    binary = checked(launcher, launcher_sha)
    if linux:
        require(sys.platform == 'linux', 'Use a Linux build host for Linux file permissions')
        pins, extra = linux_input(root, proof)
        source = {k: root/k/'Medium' for k in KINDS}
        fonts = HERE/'LinuxFull/fonts.conf'
    else:
        pins = windows_input(proof)
        source = {k: root/k for k in KINDS}
        fonts = None
    original = {k: input_index(source[k], k, pins[k], target) for k in KINDS}
    require(original['Lite'] == original['Full'], 'Inconsistent Lite and Full')
    dest.mkdir(mode=0o700)
    summary = {}
    for kind in KINDS:
        outer = dest/kind
        outer.mkdir(mode=0o700)
        medium = outer
        if linux:
            medium = outer/'Medium'
            medium.mkdir(mode=0o700)
            boot.runtime(source['Full'], original['Full'], outer, extra, boot.supplements())
        shutil.copyfile(setup, medium/setup.name)
        checked(medium/setup.name, setup_sha)
        if kind == 'Lite':
            index = full
        else:
            index = original[kind]
            index.update(version=VERSION, setup=setup_record)
            additions = new_members(index, launcher, binary, fonts)
            layout.validate_names(index['files'])
            (medium/'payload').mkdir()
            for part in index['parts']:
                payload(source[kind], medium, index, part, additions.get(part))
            if kind == 'Full':
                full = index
        (medium/'layout.json').write_bytes(document(index))
        summary[kind] = boot.seal(outer) if linux else dict(layout=layout.digest(document(index)), setup=setup_sha)
        summary[kind]['programFiles'] = len(index['files'])
        if kind == 'Standalone':
            subset = {n: v for n, v in full['files'].items()
                      if v['part'] in ('common', 'console', 'designer', 'examples', 'profiles')}
            require(index['files'].keys() == subset.keys() and
                    all(dict(row, part=subset[n]['part']) == subset[n] for n, row in index['files'].items()),
                    'Inconsistent desktop files')
    return dict(target=target, version=VERSION, localTest=True, releaseAuthorized=False, inputs=pins,
                setup=setup_record, launcher=dict(name=launcher.name, **binary), media=summary)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('root', 'dest', 'tools'):
        cli.add_argument('--'+name, type=Path, required=True)
    cli.add_argument('--target', choices=('linux-x64-qt6', 'win-x64-qt5'), required=True)
    cli.add_argument('--setup-sha', required=True)
    cli.add_argument('--launcher-sha', required=True)
    cli.add_argument('--proof', type=Path, default=HERE.parent/'Docs/ResearchPortal')
    print(json.dumps(create(**vars(cli.parse_args())), indent=2, sort_keys=True))
