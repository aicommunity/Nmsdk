"""Make one local build input ZIP from a committed revision and its seven Git links."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout
from release import MODULES, canonical_hash, version_ok
sys.path.insert(0, str(layout.HERE.parent / 'Scripts/Distribution'))
import public_profile as profile
del sys.path[:2]

ROOT = layout.HERE.parent
POLICY = 'Scripts/Distribution/public_inputs.json'
ALLOW = layout.HERE / 'BuildSources.txt'
REQUIRED = {
    'Rdk/Deploy/Include/rdk_exceptions.ansi.cpp', 'Rdk/Deploy/Include/rdk_exceptions.ansi.h',
    'Rdk/Deploy/Include/rdk_exceptions.gcc.h', 'Rdk/Core/System/Gcc/USharedMemoryLoader.gcc.cpp',
    'Rdk/Deploy/Include/rdk_exceptions.win.cpp', 'Rdk/Deploy/Include/rdk_exceptions.win.h',
    'cmake/DistributionIdentity.cmake', 'Packaging/distribution_identity.py',
    'Packaging/Installer/SetupMain.cpp', 'Packaging/Launcher/main.cpp', 'license.txt', POLICY,
}


def git(repo, *args, data=b''):
    return subprocess.run(['git', '--no-optional-locks', *args], cwd=repo, input=data,
                          stdout=subprocess.PIPE, check=True).stdout


def tree(repo, revision):
    entries = {}
    for item in git(repo, 'ls-tree', '-r', '-z', revision).split(b'\0'):
        if item:
            meta, name = item.split(b'\t', 1)
            mode, kind, oid = meta.decode('ascii').split()
            entries[name.decode('utf-8')] = (mode, kind, oid)
    return entries


def selected(policy, extra):
    """The build source list can never extend the approved Bin tree."""
    policy_names = set(policy['inputs']) | set(policy['assets']) | set(policy['code'])
    layout.require(extra == sorted(set(extra)) and not policy_names.intersection(extra)
                   and not any(k.lower().startswith('bin/') for k in extra), 'Review source list')
    keys = sorted(policy_names | set(extra))
    layout.require(REQUIRED.issubset(keys), 'Incomplete Windows and Linux source selection')
    layout.require(len({k.lower() for k in keys}) == len(keys), 'Duplicate source path')
    for key in keys:
        layout.require(re.fullmatch(r'[A-Za-z0-9._+/-]+', key)
                       and not set(key.split('/')).intersection(('', '.', '..', '.git'))
                       and not layout.MARKER.search(key), 'Invalid source path: ' + key)
    return keys


def blobs(repo, entries, paths):
    ids = []
    for path in paths:
        entry = entries.get(path)
        layout.require(entry and entry[0] in ('100644', '100755') and entry[1] == 'blob',
                       'Missing tracked regular file: ' + path)
        ids.append(entry[2])
    raw = git(repo, 'cat-file', '--batch', data=('\n'.join(ids) + '\n').encode())
    cursor = 0
    for path, oid in zip(paths, ids):
        end = raw.index(b'\n', cursor)
        actual, kind, length = raw[cursor:end].decode('ascii').split()
        cursor = end + 1 + int(length)
        layout.require(actual == oid and kind == 'blob' and raw[cursor:cursor + 1] == b'\n',
                       'Invalid Git object: ' + path)
        yield path, raw[end + 1:cursor]
        cursor += 1
    layout.require(cursor == len(raw), 'Unexpected Git data')


def review(files, policy):
    read = files.__getitem__
    excluded = profile.check_guards(policy, read)
    profile.check_units(policy, read, excluded, True)
    for name, stamp in policy['inputs'].items():
        layout.require(profile.content_id(name, read(name)) == stamp, 'Changed public metadata: ' + name)
    generated = profile.dictionaries(policy, read)
    for name, stamp in policy['assets'].items():
        body = generated[name] if name in generated else read(name)
        layout.require(profile.content_id(name, body) == stamp and not profile.forbidden(body, excluded),
                       'Changed public resource: ' + name)
        if name.endswith('.qrc'):
            profile.verify_qrc(name, body, set(policy['assets']))
    return [sum(not key.startswith(profile.COURSE) for key in policy['assets']), len(policy['assets'])]


def export(revision, version, output):
    layout.require(version_ok(version) and version.count('.') == 3, 'Expected four version numbers')
    layout.require(re.fullmatch('[a-f0-9]{40}', revision), 'Use the full Nmsdk commit ID')
    layout.require(git(ROOT, 'rev-parse', '--verify', revision + '^{commit}').decode().strip() == revision,
                   'Not the selected commit')
    layout.require(output.parent.is_dir() and not output.exists() and not output.is_symlink()
                   and not output.resolve().is_relative_to(ROOT), 'Select a new folder outside the source tree')
    main = tree(ROOT, revision)
    links = {k: v[2] for k, v in main.items() if v[0] == '160000'}
    expected = {key if key in ('Bin', 'Rdk') else 'Libraries/' + key for key in MODULES}
    layout.require(links.keys() == expected, 'Unexpected submodule list')
    _, policy_blob = next(blobs(ROOT, main, [POLICY]))
    policy = profile.read_json(policy_blob)
    lock = profile.read_json(git(ROOT, 'show', revision + ':Packaging/Inputs.json'))
    layout.require(canonical_hash(POLICY, policy_blob) == lock['profileSha256'], 'Unreviewed source profile')
    selected_paths = selected(policy, ALLOW.read_text(encoding='ascii').splitlines())
    groups = {name: [] for name in ('', *links)}
    for path in selected_paths:
        repo = next((name for name in links if path.startswith(name + '/')), '')
        groups[repo].append(path[len(repo) + 1:] if repo else path)
    files = {}
    for sub, paths in groups.items():
        repo = ROOT / sub
        entries = tree(repo, links[sub]) if sub else main
        prefix = sub + '/' if sub else ''
        for key, blob in blobs(repo, entries, paths):
            files[prefix + key] = blob
    script = 'Scripts/Distribution/public_profile.py'
    layout.require(canonical_hash(script, files[script]) == lock['toolSha256'] ==
                   canonical_hash(script, Path(profile.__file__).read_bytes()), 'Review public preparation tool')
    counts = review(files, policy)
    output.mkdir()
    bundle = output / 'snapshot.zip'
    with zipfile.ZipFile(bundle, 'x', zipfile.ZIP_DEFLATED) as z:
        for name in selected_paths:
            zi = zipfile.ZipInfo(name)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.create_system = 3
            zi.external_attr = 0o100644 << 16
            z.writestr(zi, files[name], compresslevel=3)
    with zipfile.ZipFile(bundle) as z:
        layout.require(z.namelist() == selected_paths and all(z.read(k) == v for k, v in files.items()),
                       'Exported bytes differ from Git')
    size, pin = layout.measure(bundle)
    report = dict(base=revision, submodules=links, sha256=pin, bytes=size, version=version, count=len(files),
                  policyLF=lock['profileSha256'], assets=counts,
                  files={k: sha256(v).hexdigest() for k, v in files.items()})
    layout.write_new(output / 'snapshot.json', layout.document(report))
    return {k: v for k, v in report.items() if k != 'files'}


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument('--revision', required=True)
    cli.add_argument('--version', required=True)
    cli.add_argument('--output', type=Path, required=True)
    a = cli.parse_args()
    print(json.dumps(export(a.revision, a.version, a.output), indent=2))
