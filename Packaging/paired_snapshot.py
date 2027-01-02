"""Assemble Lite and Full from one complete verified index. No installation or publication."""

import argparse
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import component_payloads as common
from developer_payload import VERSION, SNAPSHOT, reviewed_build
import layout
from layout import digest, document, load, measure, require
from standalone_snapshot import linux_archive, RUNTIMES, boot
from standalone import members
sys.path.pop(0)


def merge(prepared, dev, desktop):
    build = reviewed_build(prepared)
    system = prepared['system']
    require(system in RUNTIMES and desktop['target'] == RUNTIMES[system][0]
            and desktop['version'] == build.version and desktop['schema'] == 2 and desktop['distribution'] == 'standalone'
            and desktop['setup'] == prepared['setup'], 'Different standalone program')
    for row in (prepared, dev):
        require(row['schema'] == 1 and row['system'] == system and row['version'] == build.version
                and row['snapshot'] == build.snapshot and row['scope'] == 'local-test'
                and row['releaseAuthorized'] is False, 'Different build')
    require(prepared['missing'] == ['developer'] and prepared['parts'].keys() == common.PARTS
            and digest(document(prepared)) == dev['prepared'] and dev['sdk']['applicationLabel'] == build.version,
            'Developer belongs to another build')
    files = prepared['files']
    require(not files.keys() & dev['files'].keys() and all(v['part'] == 'developer' for v in dev['files'].values())
            and all(v['part'] in common.PARTS for v in files.values()), 'Package overlap')
    require(prepared['developerImages'] == {n: r['sha256'] for n, r in dev['files'].items() if r['executable']}
            and len(prepared['developerImages']) == 3, 'Changed Developer program')
    subset = {n: v for n, v in files.items() if v['part'] in common.DESKTOP}
    require(subset.keys() == desktop['files'].keys() and all(
        dict(v, part=subset[n]['part']) == subset[n] for n, v in desktop['files'].items()), 'Desktop mismatch')
    all_files = {**files, **dev['files']}
    layout.validate_names(all_files)
    parts = dict(prepared['parts'], developer=dev['part'])
    require(parts.keys() == {r['part'] for r in all_files.values()}, 'Empty package')
    for key, info in parts.items():
        require(info['path'] == 'payload/' + key + '.zip' and layout.sha(info['sha256'])
                and 0 < info['size'] <= 0x7fffffff, 'Invalid package')
    return dict(schema=3, distribution='components', target=desktop['target'], version=build.version,
                qt=desktop['qt'], files=all_files, parts=parts, setup=prepared['setup'])


def checked(path, pin):
    layout.ordinary(path)
    require(layout.sha(pin) and measure(path)[1] == pin, 'Wrong file: ' + path.name)


def bootstrap(path, prepared):
    checked(path, prepared['standalone'])
    setup = prepared['setup']
    name = setup['name']
    outer = {}
    if prepared['system'] == 'windows':
        with zipfile.ZipFile(path) as z:
            data, raw = z.read(name), z.read('layout.json')
    else:
        subset = {}
        with tarfile.open(path, 'r|gz') as tar:
            for entry in tar:
                if entry.isdir():
                    continue
                require(entry.isfile() and entry.name.startswith('Standalone/'), 'Bad bootstrap source')
                key = entry.name.removeprefix('Standalone/')
                if key in ('Medium/' + name, 'Medium/layout.json'):
                    subset[key[7:]] = tar.extractfile(entry).read()
                elif not key.startswith('Medium/') and key != boot.START:
                    outer[key] = tar.extractfile(entry).read()
        data, raw = subset[name], subset['layout.json']
    require(len(data) == setup['size'] and digest(data) == setup['sha256'], 'Different setup')
    doc = json.loads(raw, object_pairs_hook=layout.object_pairs)
    require(document(doc) == raw, 'Wrong desktop index')
    return doc, (data, dict(setup, executable=True)), outer


def verify_part(path, index, key):
    part = index['parts'][key]
    checked(path, part['sha256'])
    require(path.stat().st_size == part['size'], 'Wrong payload size')
    entries = {n: v for n, v in index['files'].items() if v['part'] == key}
    with zipfile.ZipFile(path) as z:
        members(z, entries)
        for n, r in entries.items():
            require(digest(z.read(n)) == r['sha256'], 'Wrong member: ' + n)


def assemble(a):
    checked(a.developer, a.developer_sha256)
    dev = load(a.developer)
    checked(a.prepared, dev['prepared'])
    prepared = load(a.prepared)
    build = reviewed_build(prepared)
    desktop, setup, outer = bootstrap(a.standalone, prepared)
    index = merge(prepared, dev, desktop)
    raw = document(index)
    require(len(raw) <= 16 * 1024**2, 'Index too large')
    lite = {index['setup']['name']: setup, 'layout.json': layout.record(raw)}
    full = dict(lite)
    for key, part in index['parts'].items():
        path = (a.developer.parent/'developer.zip' if key == 'developer' else a.prepared.parent/part['path'])
        verify_part(path, index, key)
        full[part['path']] = path, part
    require(a.output.parent.is_dir() and not a.output.is_symlink() and not a.output.exists(), 'Use a new folder')
    linux = prepared['system'] == 'linux'
    archives = {}
    with tempfile.TemporaryDirectory(dir=a.output.parent, prefix='nm-pair21-') as tmp:
        folder = Path(tmp)
        ready = folder/'verified'
        ready.mkdir()
        layout.write_new(ready/'layout.json', raw)
        for kind, items in [('Lite', lite), ('Full', full)]:
            medium = (folder if linux else ready)/(kind + '.zip')
            with medium.open('xb') as f:
                expected = layout.zip_stream(items, f)
            require(layout.same_archive(medium, items) == expected, 'Changed medium')
            archive = medium
            if linux:
                archive = ready/(kind + '.tar.gz')
                linux_archive(archive, outer, medium, kind=kind)
            size, sha = measure(archive)
            archives[kind] = dict(name=archive.name, bytes=size, sha256=sha)
        proof = dict(schema=1, system=prepared['system'], version=build.version, scope='local-test',
                     releaseAuthorized=False, snapshot=build.snapshot, standalone=prepared['standalone'],
                     prepared=dev['prepared'], developer=a.developer_sha256, parts=len(index['parts']),
                     files=len(index['files']), layout=digest(raw), archives=archives)
        layout.write_new(ready/'result.json', document(proof))
        ready.rename(a.output)
        return proof


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('prepared', 'developer', 'standalone', 'output'):
        cli.add_argument('--' + name, type=Path, required=True)
    cli.add_argument('--developer-sha256', required=True)
    print(json.dumps(assemble(cli.parse_args()), indent=2))
