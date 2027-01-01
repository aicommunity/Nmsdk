"""Build three private Linux Qt 6 media with a self-contained setup runtime from pinned packages."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import prepare
sys.path.insert(1, str(HERE.parent))
import layout
del sys.path[:2]

require = prepare.require
digest = prepare.digest
DOCS = HERE.parents[1]/'Docs/ResearchPortal'
BOOT = 'NeuroModelerSetup'
START = 'StartNeuroModeler'
INPUT = '0.0.0.18'
VERSION = '0.0.0.19'
PROFILE = 'c23d30b05b8e9237a6dc8ec4ff4a410b1292b6a94254d3f2c633d3722d7ca440'


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode()+b'\n'


def sources(proof):
    parts = json.loads((proof/'ModularEvidence.json').read_bytes())['media']['linux'][INPUT]
    old = json.loads((proof/'StandaloneEvidence.json').read_bytes())['packages']['linux']
    return {'Full': (parts['full'], parts['layout']), 'Lite': (parts['lite'], parts['layout']),
            'Standalone': (old['Standalone'], old['layoutSha256'])}


def unpack(path, folder, kind, expected):
    archive, pin = expected
    require(not path.is_symlink() and path.is_file() and path.stat().st_size == archive['size']
            and digest(path) == archive['sha256'], 'Unexpected '+kind+' archive')
    with zipfile.ZipFile(path) as source:
        raw = source.read('layout.json')
        require(sha256(raw).hexdigest() == pin, 'Wrong layout')
        index = json.loads(raw)
        require(canonical(index) == raw and index['target'] == 'linux-x64-qt6' and index['qt'] == '6.2.4'
                and index['schema'] == (2 if kind == 'Standalone' else 3), 'Unexpected platform or layout')
        expected_files = {BOOT: index['setup']['sha256'], 'layout.json': pin}
        if kind != 'Lite':
            expected_files.update({'payload/'+k+'.zip': v['sha256'] for k, v in index['parts'].items()})
        require(sorted(source.namelist()) == sorted(expected_files), 'Medium inventory')
        folder.mkdir()
        if kind != 'Lite':
            (folder/'payload').mkdir()
        for name, stamp in expected_files.items():
            dest = folder/name
            with source.open(name) as src, dest.open('xb') as f:
                shutil.copyfileobj(src, f, 1024**2)
            require(digest(dest) == stamp, 'Wrong file '+name)
    return index


def unify(desktop, current, setup):
    # A new experimental layout is built in a private staging tree. Do not edit the old ZIP.
    require(desktop['distribution'] == 'standalone' and desktop['version'] == '0.0.0.7'
            and set(desktop['parts']) == {'designer', 'console', 'examples'}
            and current['distribution'] == 'components' and current['version'] == INPUT
            and digest(setup) == current['setup']['sha256'], 'Unexpected source for unified setup')
    subset = {n: v for n, v in current['files'].items()
              if v['part'] in ('common', 'designer', 'console', 'examples', 'profiles')}
    require(desktop['files'].keys() == subset.keys() and len(subset) == 2453, 'Unexpected desktop subset')
    for key, row in desktop['files'].items():
        require({**row, 'part': subset[key]['part']} == subset[key], 'Changed desktop content: '+key)
    return dict(desktop, setup=current['setup'], version=current['version'])


def supplements():
    path = HERE/'Base19.json'
    require(digest(path) == PROFILE, 'Unexpected Ubuntu Base profile')
    profile = json.loads(path.read_bytes())
    require(profile['scope'] == 'local-test' and profile['releaseAuthorized'] is False
            and profile['source'] == 'jammy-amd64', 'Local tests only')
    return profile['libraries']


def additions(standalone, libraries):
    # QtCore needs glib in console-only configurations too. The web services
    # run with an independent library directory, as do the Developer programs.
    for name, row in libraries.items():
        group = row['group']
        require(group in ('console', 'shared', 'desktop'), 'Unknown runtime group')
        yield ('console' if group == 'console' else 'designer'), 'Bin/Platform/Linux/lib/'+name, name
        if not standalone:
            yield 'developer', 'Bin/Platform/Developer-Linux/lib/'+name, name
            if group != 'desktop':
                yield 'services', 'Portal/Linux/lib/'+name, name
                yield 'developer', 'Portal/Developer-Linux/lib/'+name, name


def extend(medium, index, sources, libraries):
    changes = {}
    for part, key, name in additions(index['distribution'] == 'standalone', libraries):
        require(key not in index['files'] and part in index['parts'], 'Unexpected library '+key)
        row = libraries[name]
        entry = dict(part=part, executable=False, size=row['size'], sha256=row['sha256'])
        changes.setdefault(part, {})[key] = (sources[name], entry)
    for part, entries in changes.items():
        old = index['parts'][part]
        path = medium/old['path']
        tmp = path.with_suffix('.new')
        require(digest(path) == old['sha256'], 'Unexpected archive '+part)
        with zipfile.ZipFile(path) as src:
            names = sorted(src.namelist())
            items = {name: (zipfile.Path(src, name), row)
                     for name, row in index['files'].items() if row['part'] == part}
            require(names == sorted(items), 'Wrong payload members')
            items.update(entries)
            layout.validate_names(items)
            with tmp.open('xb') as out:
                info = layout.zip_stream(items, out)
            require(layout.same_archive(tmp, items) == info, 'Wrong payload bytes')
        tmp.replace(path)
        index['files'].update({key: row for key, (_, row) in entries.items()})
        index['parts'][part] = dict(old, **info)
    index['version'] = VERSION
    layout.validate_names(index['files'])
    (medium/'layout.json').write_bytes(canonical(index))


def runtime(source, index, root, extra, libraries):
    require(digest(HERE/'Profile04.json') == prepare.PROFILE and digest(HERE/'Desktop04.json') == prepare.DESKTOP,
            'Changed runtime profiles')
    profile = json.loads((HERE/'Profile04.json').read_bytes())
    extension = json.loads((HERE/'Desktop04.json').read_bytes())
    require(digest(HERE/'fonts.conf') == extension['fonts'], 'Changed font configuration')
    files = {'lib/'+n: row for n, row in profile['libraries'].items()}
    files.update(extension['libraries'])
    require(len(files) == 50 and 'plugins/platforms/libqxcb.so' in files, 'Incomplete runtime')
    copied = set()
    for part in ('console', 'designer'):
        with zipfile.ZipFile(source/'payload'/(part+'.zip')) as z:
            for name, info in files.items():
                key = 'Bin/Platform/Linux/'+name
                row = index['files'][key]
                if row['part'] != part:
                    continue
                require(row['size'] == info['size'] and row['sha256'] == info['sha256']
                        and not row['executable'], 'Library differs from profile: '+key)
                dest = root/name
                dest.parent.mkdir(parents=True, exist_ok=True)
                with dest.open('xb') as f:
                    f.write(z.read(key))
                require(digest(dest) == info['sha256'], 'Library copy: '+key)
                copied.add(name)
    require(copied == files.keys(), 'Missing library')
    for name, src in extra.items():
        dest = root/'lib'/name
        require(not dest.exists(), 'Library collision')
        shutil.copyfile(src, dest)
        require(digest(dest) == libraries[name]['sha256'], 'Changed library '+name)
    shutil.copyfile(HERE/'fonts.conf', root/'fonts.conf')


def launcher(files, folders):
    template = (HERE/'StartNeuroModeler.in').read_text(encoding='utf-8')
    dirs = ['.', *sorted(folders)]
    lines = '\n'.join(stamp+'  '+name for name, stamp in sorted(files.items()))
    return (template.replace('@folders@', ' '.join(dirs))
            .replace('@entries@', ' '.join('*' if d == '.' else d+'/*' for d in dirs))
            .replace('@count@', str(len(files)+len(dirs)))
            .replace('@files@', lines)).encode()


def seal(folder):
    files, dirs = {}, set()
    for path in folder.rglob('*'):
        key = path.relative_to(folder).as_posix()
        require(not path.is_symlink(), 'Unexpected link')
        if path.is_dir():
            dirs.add(key)
        else:
            require(path.is_file() and path.stat().st_nlink == 1, 'Unexpected file')
            files[key] = digest(path)
            path.chmod(0o500 if key == 'Medium/'+BOOT else 0o400)
    raw = launcher(files, dirs)
    with (folder/START).open('xb') as f:
        f.write(raw)
    (folder/START).chmod(0o500)
    for name in sorted(dirs, reverse=True):
        (folder/name).chmod(0o500)
    folder.chmod(0o500)
    return dict(layout=files['Medium/layout.json'], setup=files['Medium/'+BOOT], start=sha256(raw).hexdigest(),
                inventory=sha256(canonical(files)).hexdigest(), files=len(files)+1,
                bytes=sum(p.stat().st_size for p in folder.rglob('*') if p.is_file()))


def build(archives, output, proof=DOCS, lib=Path('/usr/lib/x86_64-linux-gnu')):
    require(sys.platform == 'linux' and not os.path.lexists(output) and output.parent.is_dir(),
            'Use Linux and a new output directory')
    pins = sources(proof)
    libraries = supplements()
    extra = prepare.source_files(lib, libraries)
    index = {}
    output.mkdir(mode=0o700)
    for kind, expected in pins.items():
        folder = output/kind
        folder.mkdir(mode=0o700)
        index[kind] = unpack(archives/(kind+'.zip'), folder/'Medium', kind, expected)
    require(index['Lite'] == index['Full'], 'Different Lite and Full')
    setup = output/'Full/Medium'/BOOT
    standalone = output/'Standalone/Medium'
    aligned = unify(index['Standalone'], index['Full'], setup)
    shutil.copyfile(setup, standalone/BOOT)
    extend(standalone, aligned, extra, libraries)
    extend(output/'Full/Medium', index['Full'], extra, libraries)
    shutil.copyfile(output/'Full/Medium/layout.json', output/'Lite/Medium/layout.json')
    require(digest(standalone/BOOT) == aligned['setup']['sha256'], 'Different installer')
    for kind in pins:
        runtime(output/'Full/Medium', index['Full'], output/kind, extra, libraries)
    records = {kind: seal(output/kind) for kind in pins}
    return dict(localTest=True, releaseAuthorized=False, version=VERSION, target=aligned['target'],
                inputArchives={k: v[0]['sha256'] for k, v in pins.items()}, media=records)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument('--archives', type=Path, required=True)
    cli.add_argument('--output', type=Path, required=True)
    cli.add_argument('--lib', type=Path, default=Path('/usr/lib/x86_64-linux-gnu'))
    cli.add_argument('--proof', type=Path, default=DOCS)
    args = cli.parse_args()
    print(json.dumps(build(args.archives, args.output, args.proof, args.lib), indent=2, sort_keys=True))
