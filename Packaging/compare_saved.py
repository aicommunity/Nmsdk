"""Read the trial archives in place. Compare originals with saved copies and both platforms."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import tarfile
import zipfile

from layout import digest, document, load, measure, object_pairs, require
import project_graph as graph
import standalone

OPTIONS = ['--start-calc', '--calc-time', '0.01', '--exit-after-calc', '--save-project']
LIMIT = 32 * 1024**2
DOCS = Path(__file__).resolve().parents[1]/'Docs/ResearchPortal'
CONSOLES = {'windows': 'b3653ef0c16fb458d6902b3ea407dfbc7f0d8d9cafae9f5d7d9c726bcf5dfbfa',
            'linux': 'd287549b1f2c6a7994d047d411627f100cce84fba76970cbfb2a1f9ed6ba4cfc'}
NAMES = {'Project.ini', 'project.ini', 'model.xml', 'Model_00.xml', 'Parameters.xml', 'Parameters_00.xml'}


def inventory(files):
    projects = sorted(k for k in files if k.lower().endswith('/project.ini'))
    require((len(projects), digest('\n'.join(projects).encode())) == standalone.APPROVED_PROJECTS,
            'Wrong project inventory')
    return projects


def original(catalog):
    result = {}
    evidence = load(DOCS/'ExampleSetEvidence.json')
    for part, pin in evidence['media']['windows']['Lite']['parts'].items():
        path = catalog/'payload'/(part+'.zip')
        require(measure(path)[1] == pin, 'Wrong data payload')
        with zipfile.ZipFile(path) as source:
            for n in source.namelist():
                folder, name = n.rsplit('/', 1)
                if name in NAMES:
                    result.setdefault(folder, {})[name] = source.read(n)
    return {f'{folder}/{name}': files for folder, files in result.items()
            for name in files if name.lower() == 'project.ini'}


def put(result, key, files, hashes):
    require(key not in result, 'Duplicate trial for ' + key)
    require(files and all(digest(v) == hashes[k] for k, v in files.items()), 'Changed saved files')
    result[key] = files


def win(paths):
    result, stopped = {}, []
    for path in paths:
        with zipfile.ZipFile(path) as source:
            require(len(source.namelist()) == len(set(source.namelist())), 'Duplicate ZIP member')
            raw = source.read('report.json')
            require(digest(raw) == json.loads(source.read('manifest.json'))['report.json'], 'Changed report')
            report = json.loads(raw, object_pairs_hook=object_pairs)
            require(report['binaryUnchanged'] and report['sourceUnchanged'] and
                    report['executable'] == CONSOLES['windows'], 'Windows input changed')
            for case in report['records']:
                key = case['project']
                save = case['save']
                require(save['args'][0] == '--config' and save['args'][2:] == OPTIONS and
                        case['verifiedOriginal'], 'Unexpected save options')
                if save['forcedStop'] == 'size' and not save['saved']:
                    stopped.append(key)
                    continue
                require(save['saved'] and not save['forcedStop'] and save['exitCode'] == 0, 'Save failed: ' + key)
                check = case['check']
                require(check and check['exitCode'] == 0 and not check['forcedStop']
                        and check['report']['valid'] and check['report']['channels'] == '1/1'
                        and not check['report']['errors'] and check['report']['modelEmpty'] == 'No'
                        and case['checkUnchanged'], 'Reopen failed: ' + key)
                require('Interface.xml' not in case['changed'], 'Console changed original interface')
                prefix = f"case{case['index']:03}/Project/"
                files = {}
                for name in NAMES & case['after'].keys():
                    require(source.getinfo(prefix+name).file_size <= LIMIT, 'Large document')
                    files[name] = source.read(prefix+name)
                put(result, key, files, case['after'])
    require(set(stopped) <= result.keys(), 'Missing retry after size stop')
    return result, stopped


def lin(paths):
    result = {}
    for path in paths:
        report = load(path)
        bundle = path.with_suffix('.tgz')
        require(report['pin']['exe'] == CONSOLES['linux'] and
                report['parts'] == load(DOCS/'ProjectChecks.json')['parts']['linux'], 'Linux input changed')
        require(report['evidence'] == measure(bundle)[1] and report['final'] == report['original']
                and report['run'][-len(OPTIONS):] == OPTIONS, 'Wrong Linux run')
        by_case = {}
        with tarfile.open(bundle, 'r|gz') as source:
            for member in source:
                match = re.fullmatch(r'case([0-9]{3})/copy/([^/]+)', member.name)
                if not match or match[2] not in NAMES:
                    continue
                files = by_case.setdefault(int(match[1]), {})
                require(member.isfile() and member.size <= LIMIT and match[2] not in files,
                        'Unexpected saved file')
                files[match[2]] = source.extractfile(member).read()
        for case in report['cases']:
            key = case['project']
            save, check = case['save'], case.get('check')
            require(save['exitCode'] == 0 and not case['pressure'] and
                    'Project saved.' in (save['stdout']['text'] + save['stderr']['text']), 'Save failed: ' + key)
            require(check and check['exitCode'] == 0 and case['saved'] == case['after']
                    and all(x in check['stdout']['text'] for x in ('Configuration is VALID', 'Errors: 0',
                             'Channels loaded: 1/1', 'Model empty: No')), 'Reopen failed: ' + key)
            require(case['before'].get('Interface.xml') == case['saved'].get('Interface.xml'),
                    'Console changed original interface')
            put(result, key, by_case.pop(case['id']), case['saved'])
        require(not by_case, 'Missing case record')
    return result


def compare(originals, windows, linux):
    require(originals.keys() == windows.keys() == linux.keys(), 'Unmatched projects')
    rows = {}
    for key in inventory(originals):
        ini = key.rsplit('/', 1)[1]
        a, b, c = (graph.read(group[key], ini) for group in (originals, windows, linux))
        rows[key] = dict(input=graph.evidence(a), windows=graph.evidence(b), linux=graph.evidence(c))
        overrides = [n for n, value in a['parameters'].items() if a['defaults'].get(n) != value]
        rows[key]['overrides'] = {n: [x['parameters'].get(n) == a['parameters'][n] for x in (b, c)]
                                  for n in overrides}
        for name, left, right in (('winChanges', a, b), ('linuxChanges', a, c), ('platforms', b, c)):
            delta = graph.compare(left, right)
            delta['numeric'] = graph.numeric_changes(left['parameters'], right['parameters'],
                                                      delta['parameters']['changed'])
            rows[key][name] = delta
    return rows


def topology(rows, stage):
    """Report orders separately. Distinguish generated children from all removals."""
    counts = Counter()
    exceptions = {}
    for key, row in rows.items():
        d = row[stage]
        nodes, links = d['nodes'], d['links']
        if nodes['changed'] or nodes['removed'] or links['removed']:
            counts['removalsOrReplacements'] += 1
            exceptions[key] = dict(nodes=nodes, removed=len(links['removed']), added=len(links['added']),
                                   linksDigest=digest(document(links)))
        elif nodes['added'] or links['added']:
            counts['additionsOnly'] += 1
        else:
            counts['unchanged'] += 1
    return dict(counts=dict(counts), exceptions=exceptions)


def summary(rows):
    overrides = [status for row in rows.values() for status in row['overrides'].values()]
    result = dict(overrides=len(overrides), overridesPreserved=sum(all(pair) for pair in overrides))
    for kind in ('input', 'windows', 'linux'):
        items = [row[kind] for row in rows.values()]
        result[kind] = dict(**{k: sum(i[k] for i in items)
                               for k in ('nodes', 'links', 'parameters', 'sameNodes', 'sameValues')},
                            digests=digest(document({p: r[kind] for p, r in rows.items()})))
    for kind in ('winChanges', 'linuxChanges', 'platforms'):
        cases = [r[kind] for r in rows.values()]
        counts = topology(rows, kind)
        for group in ('nodes', 'configured', 'links', 'defaults', 'parameters'):
            counts[group] = {}
            for part in cases[0][group]:
                lengths = [len(c[group][part]) for c in cases]
                counts[group][part] = dict(projects=sum(bool(i) for i in lengths), items=sum(lengths))
        if kind == 'platforms':
            changed = {path: row[kind]['parameters']['changed'] for path, row in rows.items()
                       if row[kind]['parameters']['changed']}
            counts['changedFields'] = dict(Counter(key.rsplit('/', 1)[-1]
                                                   for keys in changed.values() for key in keys))
            counts['affectedProjects'] = sorted(changed)
        counts['otherParameters'] = sum(bool(c['numeric']['other']) for c in cases)
        counts['changedNumbers'] = sum(c['numeric']['numbers'] for c in cases)
        counts['maxRelative'] = max(c['numeric']['maxRelative'] for c in cases)
        for key in ('frequencyEqual', 'nodeOrderEqual', 'linkOrderEqual'):
            counts[key] = sum(c[key] for c in cases)
        result[kind] = counts
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument('--catalog', type=Path, required=True)
    cli.add_argument('--windows', nargs='+', type=Path, required=True)
    cli.add_argument('--linux', nargs='+', type=Path, required=True)
    cli.add_argument('--detail', type=Path, help='New local file for the differences by project')
    args = cli.parse_args()
    originals = original(args.catalog)
    windows, stopped = win(args.windows)
    linux = lin(args.linux)
    rows = compare(originals, windows, linux)
    if args.detail:
        with args.detail.open('xb') as output:
            output.write(document(rows))
    answer = summary(rows)
    answer.update(retried=stopped, details=digest(document(rows)), projects=len(rows),
                  trials=dict(windows={p.name: measure(p)[1] for p in args.windows},
                              linux={p.name: measure(p)[1] for p in args.linux}),
                  consoleSeconds=0.01, guiReopen=False, exactResume=False,
                  scientificAcceptance=False, releaseAuthorized=False)
    print(json.dumps(answer, sort_keys=True, indent=2))
