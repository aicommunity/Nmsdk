"""Compose the local Developer part from the exact native build used for the other eleven parts."""

import argparse
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import component_payloads as common
from component_media import check_kit
import layout
from layout import digest, document, load, measure, require
import sdk
sys.path.pop(0)


VERSION = '0.0.0.21'
SNAPSHOT = 'e72244fa3aa0ba6b696cfc512664fc065546de587b36ce45b1b897957b744c6b'
INVENTORY = '2fabcd8c66f6c04e4fe68463295a69d6f52a449cbda404ef2c56def80015cb61'
LINUX_KIT = '82eef6bb37b6119ecb094600304e4d05ada09b799d06191237a249535e8a2f71'
LINUX_INDEX = '6516a1e4b8b96d56798c88f64402b164eb20b43a34482c28143d86bb0b63eee8'
LINUX_LIB = 'Bin/Platform/Developer-Linux/lib/'
PROBE = 'PublicRegistryProbe'


def source_files(snapshot, inventory, names):
    sdk.checked_file(snapshot, SNAPSHOT)
    sdk.checked_file(inventory, INVENTORY)
    record = load(inventory)
    require(record['sha256'] == SNAPSHOT and record['version'] == VERSION, 'Different snapshot')
    with zipfile.ZipFile(snapshot) as z:
        policy = z.read('Scripts/Distribution/public_inputs.json').replace(b'\r\n', b'\n')
        require(digest(policy) == record['policyLF'], 'Different public profile')
        result = {}
        for n in names:
            if not n.startswith(sdk.COURSE):
                continue
            entry = n[len(sdk.COURSE):]
            if entry == 'SourceVersion.json':
                result[n] = document(dict(schema=1, scope='local-test', testSequence=VERSION,
                                          applicationLabel=VERSION, profileSha256=record['policyLF'],
                                          materialsSha256=INVENTORY))
            elif entry in ('CMakeLists.txt', 'README.md'):
                # Use the standalone CMake project, not the in-tree build with its test dependencies.
                file = layout.safe_file(Path(__file__).parent/'Developer', entry)
                result[n] = file.read_bytes().replace(b'\r\n', b'\n')
            else:
                result[n] = z.read(n)
                require(digest(result[n]) == record['files'][n], 'Different course source: ' + n)
    return result


def linux_spec(spec, shared, libraries):
    """Preserve object and archive order. Only directly needed shipped libraries go to ld."""
    sequence, objects, used = [], [], []
    system = {'libstdc++.so.6', 'libm.so.6', 'libc.so.6', 'ld-linux-x86-64.so.2'}
    wanted = [s for s in spec['expected']['needed'] if s not in system]
    require(set(wanted) <= libraries.keys(), 'Missing required library')
    require(spec['sequence'].count('-Wl,-rpath,$ORIGIN/lib') == len(spec['expected']['runpath']),
            'Unexpected runpath')
    for item in spec['sequence']:
        if item == '-Wl,-rpath,$ORIGIN/lib':
            continue
        if item == '-lpthread':
            sequence.append('pthread')
        elif item in shared:
            found = [n for n, r in libraries.items() if r[1] == shared[item]['sha256']]
            require(len(found) <= 1, 'Ambiguous library')
            if found and found[0] in wanted:
                sequence.append('lib/' + found[0])
                used.append(found[0])
        else:
            require(item.startswith('Objects/') or item == '@factory', 'Unknown compiler input')
            objects.append(item)
            sequence.append('object')
    require(used == wanted and objects.count('@factory') == sequence.count('pthread') == 1, 'Incomplete link')
    return dict(spec, sequence=sequence, objects=objects, libraries=used)


def linux_kit(path, kit, staged, files):
    sdk.checked_file(path, LINUX_KIT)
    kit.mkdir()
    with tarfile.open(path, 'r|gz') as archive:
        for member in archive:
            if member.isdir():
                continue
            require(member.isfile() and member.name.startswith('Kit/'), 'Unexpected kit member')
            name = member.name[4:]
            sdk.allowed(name, 'linux-x64-qt6')
            dest = kit/name
            dest.parent.mkdir(parents=True, exist_ok=True)
            layout.write_new(dest, archive.extractfile(member).read())
    sdk.checked_file(kit/'manifest.json', LINUX_INDEX)
    raw = load(kit/'manifest.json')
    require(raw['version'] == VERSION and raw['sourceSha256'] == SNAPSHOT
            and raw['releaseAuthorized'] is False, 'Different build')
    layout.exact_tree(kit, {*raw['files'], 'manifest.json'})
    for k, row in raw['files'].items():
        require(list(measure(kit/k)) == row, 'Different object: ' + k)
    libs = {n[len(LINUX_LIB):]: [len(blob), digest(blob)] for n, blob in staged.items() if n.startswith(LINUX_LIB)}
    require(len(libs) == 97, 'Different shared runtime')
    (kit/'lib').mkdir()
    for name in libs:
        layout.write_new(kit/'lib'/name, staged[LINUX_LIB + name])
    targets = {k: linux_spec(v, raw['hostDSO'], libs) for k, v in raw['targets'].items()}
    require(targets.keys() == {'NeuroModeler', 'NeuroModelerConsole', PROBE}, 'Wrong target set')
    for key, spec in targets.items():
        if key != PROBE:
            require(spec['reference'] == files[LINUX_LIB[:-4] + key]['sha256'], 'SDK target mismatch')
        require(len(spec['libraries']) == (17 if key == 'NeuroModeler' else 7), 'Wrong shared inputs')
    index = dict(schema=1, version=VERSION, target=raw['target'], sourceSha256=SNAPSHOT, producer=LINUX_INDEX,
                 releaseAuthorized=False, files={**raw['files'], **{'lib/' + n: r for n, r in libs.items()}},
                 targets=targets, toolchain=raw['toolchain'])
    body = document(index)
    (kit/'manifest.json').write_bytes(body)
    pins = {k: r[1] for k, r in index['files'].items()}
    pins['manifest.json'] = digest(body)
    return pins, linux_driver(digest(body))


def linux_driver(pin):
    require(layout.sha(pin), 'Missing manifest pin')
    source = (sdk.HERE/'Linux.cmake').read_text(encoding='utf-8')
    flags = '    list(APPEND flags -O3 -DNDEBUG -std=gnu++20 -fPIC)'
    options = '    set(options -O3 -DNDEBUG -Wl,-z,defs -Wl,-t)'
    replacements = {
        sdk.PROFILES['linux-x64-qt6'][2]: pin, 'профиль .7 Linux': 'профиль .21 Linux',
        '0.0.0.7': VERSION,
        flags: flags + '\n    list(APPEND flags "-ffile-prefix-map=${OUT}=build" '
        '"-ffile-prefix-map=${KIT}/Include=src" "-ffile-prefix-map=${OUT}/Example=src/Developer/PulseExample")',
        options: options + '\n    if(NOT target STREQUAL "PublicRegistryProbe")\n'
        '        list(APPEND options -Wl,--undefined=nmsdk_distribution_identity)\n    endif()',
    }
    for old, new in replacements.items():
        require(source.count(old) == 1, 'Revisit Linux SDK driver: ' + old)
        source = source.replace(old, new)
    return source.encode()


def instructions(platform):
    source = (sdk.HERE/'Exercise.md').read_text(encoding='utf-8')
    start = source.index('Сценарий рассчитан')
    end = source.index('### Как поставить', start)
    text = ('Для сборки ' + VERSION + ' требуются CMake 3.21 или новее и ' + platform +
            '. Точные версии инструментов сверяет сценарий сборки.\n\n')
    return (source[:start] + text + source[end:]).encode()


def stage(a):
    sdk.checked_file(a.prepared, a.prepared_sha256)
    prepared = load(a.prepared)
    system = prepared['system']
    require(system == 'linux' and prepared['version'] == VERSION and prepared['snapshot'] == SNAPSHOT
            and prepared['parts'].keys() == common.PARTS and prepared['missing'] == ['developer']
            and not prepared['releaseAuthorized'], 'Wrong trial or platform')
    reference, data, _ = common.medium(a.runtime, common.BASE[system], system, False, developer=True)
    desired = {n: r for n, r in reference['files'].items() if r['part'] == 'developer'}
    target = reference['target']
    data.update(source_files(a.snapshot, a.inventory, desired))
    programs = {n for n, r in desired.items() if r['executable']}
    require(programs == prepared['developerImages'].keys(), 'Wrong Developer tools')
    for n in programs:
        path = layout.safe_file(a.components, 'developer/' + Path(n).name)
        sdk.checked_file(path, prepared['developerImages'][n])
        data[n] = path.read_bytes()
    require(data.keys() == {n for n in desired if not n.startswith(sdk.FOLDER)}, 'Changed SDK layout')

    def metadata():
        return {k: dict(desired[k], size=len(v), sha256=digest(v)) for k, v in data.items()}

    require(a.output.parent.is_dir() and not a.output.is_symlink() and not a.output.exists(), 'New output required')
    with tempfile.TemporaryDirectory(dir=a.output.parent, prefix='nm-rebuild-') as tmp:
        kit, dest = Path(tmp)/'kit', Path(tmp)/'driver'
        files = {**prepared['files'], **metadata()}
        pins, driver = linux_kit(a.kit, kit, data, files)
        toolchain = 'GCC 11.4.0, GNU ld 2.38, glibc 2.35 и Qt 6.2.4 для Linux x86-64'
        layout.exact_tree(kit, pins)
        doc = dict(version=VERSION, files=files)
        entries = sdk.inspect(kit, pins, target, doc)
        volumes = sdk.compress_kit(kit, entries, dest)
        sdk.build_files(dest, entries, volumes, target, doc, driver=driver, instructions=instructions(toolchain))
        for p in dest.iterdir():
            data[sdk.FOLDER + p.name] = p.read_bytes()
        require(data.keys() == desired.keys(), 'Review SDK volume count')
        payload = metadata()
        layout.validate_names([*prepared['files'], *payload])
        version = sdk.COURSE + 'SourceVersion.json'
        label = Path(tmp)/'SourceVersion.json'
        layout.write_new(label, data[version])
        checks = check_kit({version: (label,), sdk.FOLDER + 'Build.cmake': (dest/'Build.cmake',)},
                           {**prepared['files'], **payload}, VERSION)
    a.output.mkdir()
    path = a.output/'developer.zip'
    items = {n: (blob, payload[n]) for n, blob in data.items()}
    with path.open('xb') as f:
        blob = layout.zip_stream(items, f)
    require(layout.same_archive(path, items) == blob, 'Different Developer payload')
    proof = dict(schema=1, system=system, version=VERSION, scope='local-test', releaseAuthorized=False,
                 snapshot=SNAPSHOT, prepared=a.prepared_sha256, sdk=checks, files=payload,
                 part=dict(path='payload/developer.zip', **blob), members=len(entries), inputs=len(volumes))
    layout.write_new(a.output/'developer.json', document(proof))
    return dict(files=len(payload), members=len(entries), checks=checks, part=blob, proof=digest(document(proof)))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('runtime', 'snapshot', 'inventory', 'prepared', 'components', 'kit', 'output'):
        cli.add_argument('--' + name, type=Path, required=True)
    cli.add_argument('--prepared-sha256', required=True)
    print(json.dumps(stage(cli.parse_args()), indent=2))
