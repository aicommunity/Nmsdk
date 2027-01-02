"""Reconcile two independent --check-config runs and the separate model warnings."""
from __future__ import annotations

import argparse
import base64
from collections import Counter
import csv
import json
from pathlib import Path
import re

from layout import digest, document, load, measure, require
import standalone

DOCS = Path(__file__).resolve().parents[1]/'Docs/ResearchPortal'
MESSAGE = re.compile(r'дендрит (\d+) не нормализован: deviation (-[\d.]+)% exceeds tolerance 5% '
                     r'\(target unreachable at T=([\de+.-]+), N=(\d+): max ([\de+.-]+) < ref ([\de+.-]+)\)')


def outcomes(windows, linux):
    def indexed(cases):
        result = {c['project']: c for c in cases}
        stamp = digest('\n'.join(sorted(result)).encode())
        require(len(result) == len(cases) and (len(result), stamp) == standalone.APPROVED_PROJECTS,
                'Wrong or duplicate project paths')
        return result

    win, lin = indexed(windows), indexed(linux)
    results = {}
    for key in sorted(win):
        a, b = win[key], lin[key]
        for c in (a, b):
            require(c['exitCode'] == c['errors'] == c['warnings'] == 0 and c['channels'] == '1/1'
                    and c['modelExists'] == 'Yes' and c['modelEmpty'] == 'No' and c['unchanged']
                    and not c['changed'], 'Console diagnostics or file change: ' + key)
        require(not a['timeout'] and a['exeUnchanged'] and a['valid'] and not a['invalid']
                and not a['added'] and not b['newProjectFiles'] and b['diagnosticsConsistent']
                and b['cliClean'] and b['verdict'] == 'VALID', 'Invalid check: ' + key)
        count = b['componentsCount']
        require(type(count) is int and count > 0 and a['components'] == {'0': count}
                and b['components'] == '[0]=' + str(count), 'Inconsistent model: ' + key)
        results[key] = count
    return results


def messages(windows, linux, projects):
    win = {r['project']: r for r in windows['records']}
    require(len(win) == len(windows['records']) == windows['files'] and win.keys() == linux.keys()
            and win.keys() <= projects.keys(), 'Unexpected warning projects')
    warnings = {}
    for path, w in sorted(win.items()):
        raw = base64.b64decode(linux[path]['data'], validate=True)
        require(digest(raw) == linux[path]['sha256'], 'Changed warning log')
        rows = [s for s in raw.decode().splitlines() if re.match(r'[WEF]\d{4} ', s)]
        require(rows and all('ComputeInitialStructureByAutoPreset - Model.Subject - UseAutoPreset: ' in x
                             for x in [*rows, *w['types']]), 'Unknown service message')
        a = Counter()
        for text, repeats in w['types'].items():
            a[text.split('UseAutoPreset: ')[1]] += repeats
        b = Counter(line.split('UseAutoPreset: ')[1] for line in rows)
        require(a == b and len(rows) == w['messages'], 'Mismatched warnings: ' + path)
        details = []
        for message, n in sorted(a.items()):
            match = MESSAGE.fullmatch(message)
            require(match is not None, 'Unreviewed AutoPreset message')
            part, deviation, period, inputs, maximum, reference = match.groups()
            require(float(deviation) < -5 and float(maximum) < float(reference), 'Unexpected normalization')
            details.append(dict(dendrite=int(part), percent=float(deviation), T=float(period),
                                N=int(inputs), maximum=float(maximum), reference=float(reference), repeats=n))
        warnings[path] = details
    require(sum(d['repeats'] for details in warnings.values() for d in details) == windows['lines'],
            'Unaccounted service messages')
    return warnings


def check_nominal(warnings):
    """Match the 4 information inputs for each pattern to independent archived values."""
    source = DOCS.parents[1]/'Reports/StructTrainAutoPreset/Validation/III/nominal.csv'
    raw = source.read_bytes().replace(b'\r\n', b'\n')
    seen, expected = set(), {}
    for row in csv.reader(raw.decode('utf-8-sig').splitlines()):
        pattern, channel = row[0], int(row[1])
        require(len(row) == 11 and 1 <= channel <= 5 and (pattern, channel) not in seen,
                'Invalid nominal record')
        seen.add((pattern, channel))
        deviation = 100 * float(row[9])
        require(row[10] == ('1' if abs(deviation) <= 5 else '0'), 'Nominal tolerance changed')
        if channel == 5 or row[10] == '1':
            continue
        # The C++ service message carries six significant digits.
        for mode in ('B', 'C'):
            key = f'Bin/Configs/StructTrainAutoPreset/Comparison/{pattern}/{mode}/project.ini'
            expected[key, channel] = (int(row[2]), *(float(format(v, '.6g')) for v in
                                                       (float(row[3]), float(row[7]), deviation)))
    observed = {}
    for path, records in warnings.items():
        for r in records:
            key = path, r['dendrite']
            require(key not in observed and r['repeats'] == 2, 'Unexpected diagnostic multiplicity')
            observed[key] = r['N'], r['T'], r['reference'], r['percent']
    require(len(seen) == 65 and len({p for p, _ in seen}) == 13 and len(expected) == 30
            and expected == observed, 'Unexpected difference from nominal normalization results')
    return digest(raw)


def compare(windows, linux):
    pins = load(DOCS/'ModularEvidence.json')['media']
    sources = {}
    for os, folder, files in [('windows', windows, ('summary.json', 'report.json', 'service-warnings.json')),
                              ('linux', linux, ('summary.json', 'report.json', 'warnings.json'))]:
        sources[os] = {n: measure(folder/n)[1] for n in files}
    w, l = load(windows/'summary.json'), load(linux/'summary.json')
    require(w['verifiedReport'] == sources['windows']['report.json']
            and l['reportSha256'] == sources['linux']['report.json'], 'Report digest mismatch')
    require(w['remote']['sha256'] == pins['windows']['0.0.0.17']['full']['sha256']
            and w['local']['sha256'] == pins['windows']['0.0.0.18']['full']['sha256']
            and w['local']['filesSha256'] == w['remote']['filesSha256']
            and l['pins']['full'] == pins['linux']['0.0.0.18']['full']['sha256'], 'Wrong editions')
    for part in ('console', 'examples', 'profiles'):
        name = 'payload/' + part + '.zip'
        require(w['local']['archives'][name] == w['remote']['archives'][name] == w['parts'][part],
                'Windows archives differ')
        if part != 'console':
            require(l['parts'][part] == w['parts'][part], 'Different project inputs')
    cases = outcomes(load(windows/'report.json')['cases'], l['cases'])
    warnings = messages(load(windows/'service-warnings.json'), load(linux/'warnings.json'), cases)
    for row in l['cases']:
        count = sum(w['repeats'] for w in warnings.get(row['project'], []))
        require(count == row['eventWarnings'] and row['acceptedWithoutWarnings'] == (count == 0),
                'Missing service log: ' + row['project'])
    return dict(schema=1, sources=sources, windowsFull=w['remote']['version'], linuxFull=l['version'],
                parts=dict(windows=w['parts'], linux=l['parts']), projectCount=len(cases),
                nominalSha256=check_nominal(warnings),
                componentCountsSha256=digest(document(cases)), components=sum(cases.values()),
                countsBySize=dict(sorted(Counter(cases.values()).items())), initWarnings=warnings,
                errors=0, validatorWarnings=0, changedInputs=0, calculation=False, gui=False,
                numericalAcceptance=False, releaseAuthorized=False)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('windows', 'linux'):
        cli.add_argument('--'+name, type=Path, required=True)
    print(json.dumps(compare(**vars(cli.parse_args())), indent=2, sort_keys=True))
