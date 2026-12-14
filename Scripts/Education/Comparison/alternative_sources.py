"""Resolve the decisions to file versions in isolated history and pinned checkouts."""
import csv
import subprocess
from pathlib import Path

docs = Path('Docs/Audit/Branch-History')
repos = {
    'Rdk': ('Rdk', 'f0d6078d0a', '29a574885d', 'f78abae3af49'),
    'Nmsdk-PulseLib': ('Libraries/Nmsdk-PulseLib', '0d5f11094', '50e3814', 'cdbd9a2322d9'),
    'Nmsdk-Bin': ('Bin', 'b2b398787', '70a7b3720', 'e7b0eb41aa0c'),
    'Nmsdk': ('.', '939a35b4ad', '9c0829a721', '2e8d6f056792'),
}
specific = {
    'c7d2b19b26': ('Nmsdk', ['App/NeuroModelerConsole/main.cpp']),
    '4d93d8df09': ('Rdk', ['GUI/Qt/UComponentsListWidgetModern.cpp']),
    'd9b6d1529a': ('Nmsdk-PulseLib', ['Core/NPulseGeneratorMulti.cpp']),
    '9d8bac51ca': ('Nmsdk-PulseLib', ['Core/NConstGenerator.cpp', 'Core/NPulseSynapseCommon.cpp']),
    '272cb92390': ('Rdk', ['Core/Engine/UNet.cpp']),
    '2cfda44d73': ('Rdk', ['Core/Engine/UContainer.cpp']),
    'b34223ef11': ('Rdk', ['Core/Math/MUIOStream.h']),
    'c346ff7505': ('Rdk', ['Core/Utilities/UIniFile.h']),
    '52a5132633': ('Rdk', ['Core/Utilities/UIniFile.h']),
    'b0a31b889c': ('Nmsdk', ['Tests/Integration/Libraries/Test_PulseLib_ConfigDialect.cpp']),
    'da4f2b9ef6': ('Rdk', ['Core/Math/MUXMLSerialize.h']),
}


def read(name):
    with (docs / name).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def git(repo, *args, data=None):
    return subprocess.check_output(['git', '-C', str(repo), *args], input=data).decode('utf8').strip()


def versions(repo, commits, files):
    queries = [c + ':' + p for c in commits for p in files]
    output = git(repo, 'cat-file', '--batch-check', data=('\n'.join(queries)+'\n').encode()).splitlines()
    result = {}
    for q, line in zip(queries, output, strict=True):
        if line == q + ' missing':
            result[q] = ''
        else:
            oid, kind, size = line.split()
            assert kind == 'blob' and len(oid) == 40
            result[q] = oid
    return result


history = read('File-History.csv')
rows = []
for item in read('Alternative-Fixes.csv'):
    key = item['commit']
    hits = [h for h in history if h['sha'].startswith(key)]
    if key in specific:
        repo, files = specific[key]
    else:
        repo, = {h['repository'] for h in hits}
        files = sorted({h['path'] for h in hits})
    store = Path('.lab/history') / (repo + '.git')
    work, *pins = repos[repo]
    sha, date, *parents = git(store, 'show', '-s', '--format=%H %cI %P', key).split()
    old = versions(store, [sha, *parents], files)
    pairs = [(path, path) for path in files]
    if repo == 'Nmsdk-Bin':
        pairs = [(r['old_path'], r['candidate']) for r in read('Bin-Blob-Review.csv')
                 if r['commit'] == sha]
        assert set(files) == {p for p, q in pairs}
    if key=='c7d2b19b26':
        pins[-1]='8ba5bbb04658'
    current = versions(work, pins, [q for p, q in pairs])
    for path, target in pairs:
        alt = old[sha + ':' + path]
        states = [current[c + ':' + target] for c in pins]
        assert all(states) or key == 'b0a31b889c', (key, target, states)
        indexed = any(h['path'] == path and h['repository'] == repo for h in hits)
        changed = False
        for parent in parents or ['']:
            prev = old[parent + ':' + path] if parent else ''
            if prev == alt:
                continue
            changed = True
            rows.append([key, item['issue'], repo, sha, date, parent, path, target, int(indexed), prev, alt,
                         *states, int(bool(alt) and alt == states[-1])])
        assert changed, (repo, key, path)
assert len({r[0] for r in rows}) == 46
with (docs / 'Alternative-Sources.csv').open('w', encoding='utf-8-sig', newline='') as f:
    writer = csv.writer(f, lineterminator='\n')
    writer.writerow('commit issue repository sha time parent path reviewed_path indexed parent_blob alternative_blob '
                    'before_blob first_fix_blob reviewed_blob identical_to_alternative'.split())
    writer.writerows(rows)
print(len(rows), sum(not r[8] for r in rows), sum(r[-1] for r in rows))
