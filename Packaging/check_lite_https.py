"""Verify the isolated Ubuntu Base stock Lite results offline, without running Setup."""
import argparse
import hashlib
import json
from pathlib import Path


DOCS = Path(__file__).resolve().parents[1] / 'Docs/ResearchPortal'
CODES = {
    '01-no-trust': 69, '01b-unrelated-ca': 69, '02-wrong-address': 69,
    '03-length': 65, '04-altered-byte': 65, '05-publications': 0,
    '06-check': 0, '07-remove': 0, '08-control': 0, '09-check': 0,
    '10-remove': 0, '11-no-trust-again': 69,
}
CHOICES = {
    'publications': ('common portal publications services', 65679132, 77, '00010000'),
    'control': ('common console control portal profiles services', 150799700, 117, '00100000'),
}


def require(ok, label):
    if not ok:
        raise ValueError(f'Inconsistent Lite HTTPS evidence: {label}')


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest(items):
    data = json.dumps(items, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256((data + '\n').encode()).hexdigest()


def check_matrix(report, build):
    system = build['os']['linux']
    media = system['media']['Lite']
    require(build['localTest'] and not build['releaseAuthorized'], 'distribution')
    require(report['target'] == system['target'] and report['series'] == build['version'], 'version')
    require(report['setup'] == media['setup'] and report['wrapper'] == media['start']
            and report['layout'] == media['layout'], 'medium')
    require(report['protocol'] == 'TLSv1.3' and report['client'] == 'unmodified Lite'
            and report['server'] == 'temporary HTTPS loopback', 'trial')
    for key in ('CTest', 'externalSite', 'officialRelease', 'signatureVerified'):
        require(report[key] is False, key)
    rows = report['matrix']
    require([r['name'] for r in rows] == ['run02', 'run03', 'run04'], 'main series')
    require(len({r['trustSha256'] for r in rows}) == 3, 'independent trust')
    for row, version in zip(rows, ['22.04.5', '24.04.5', '26.04.1']):
        require(row['base'] == f'PRETTY_NAME="Ubuntu {version} LTS"', version)
        require(row['removed'] and row['cases'] == len(CODES) and row['codes'] == CODES, version)
    require(report['choices'].keys() == CHOICES.keys(), 'choices')
    for name, (parts, size, count, bits) in CHOICES.items():
        choice = report['choices'][name]
        tree = choice['tree']
        require(choice['downloadBytes'] == size and tree['files'] == count
                and tree['choices'] == bits, name)
        require(set(choice['archives']) == {f'payload/{k}.zip' for k in parts.split()}, name)
        validator = choice['archives']['payload/services.zip']
        resumed = [dict(offset=8388745, bytes=49404560, range=['bytes=8388745-'],
                        validator=[f'"{validator}"'])] if name == 'publications' else []
        require(choice['resumed'] == resumed and
                choice['requests'] == len(choice['archives']) + len(resumed), 'resume')


def check_download(logs, choice, full, setup, check, remove):
    name = setup['reply']['requested']
    archives = choice['archives']
    require({k: full['Medium/' + k] for k in setup['verified']} == archives, name)
    require(setup['reply']['downloadBytes'] == choice['downloadBytes'], name)
    require(not check['requests'] and check['reply']['downloadBytes'] == 0, 'offline check')
    require(not remove['reply']['folderRemains'] and not remove['reply']['retained'], 'remove')
    for step in (setup, check):
        files = read(logs / (step['label'] + '-installed.json'))
        tree = choice['tree']
        require(step['tree'] == tree and manifest(files) == tree['manifestSha256']
                and len(files) == tree['files'] and sum(f['size'] for f in files.values()) == tree['fileBytes']
                and step['reply']['activation'] == tree['activation'], step['label'])
    received, totals, resumed = {}, {}, []
    for req in setup['requests']:
        key = 'payload/' + req['part'] + '.zip'
        offset = received.get(key, 0)
        require(req['offset'] == offset and req['total'] == totals.setdefault(key, req['total'])
                and req['etag'] == f'"{archives[key]}"' and req['path'] == '/release/' + key, key)
        if offset:
            require(req['status'] == 206 and req['range'] == [f'bytes={offset}-']
                    and req['validator'] == [req['etag']], 'partial response')
            resumed.append(dict(offset=offset, bytes=req['written'], range=req['range'],
                                validator=req['validator']))
        else:
            require(req['status'] == 200 and not req['range'] and not req['validator'], key)
        received[key] = offset + req['written']
    require(received == totals and received.keys() == archives.keys()
            and len(setup['requests']) == choice['requests'] and resumed == choice['resumed']
            and sum(received.values()) == choice['downloadBytes'], name)


def check_run(folder, row, report, media):
    logs = folder / 'logs'
    roster = logs / 'collection.sha256'
    require(digest(roster) == row['rosterSha256'] and digest(folder / 'trial.py') == row['trialSha256']
            and digest(logs / 'summary.json') == row['summarySha256'], folder)
    entries = {name: sha for sha, name in
               (line.split('  ') for line in roster.read_text(encoding='ascii').splitlines())}
    require(len(entries) == row['logsMatched'] and
            {p.name for p in logs.iterdir()} == set(entries) | {roster.name}, 'inventory')
    for key, sha in entries.items():
        require(Path(key).name == key and digest(logs / key) == sha, key)
    data = read(logs / 'summary.json')
    require(data['os'] == row['base'] and data['temporaryCaPemSha256'] == row['trustSha256']
            and data['keysRemoved'] and data['interface'] == 'lo' and not data['externalNetwork']
            and data['source'] == report['source'], 'isolation')
    inventories = {}
    for kind in ('Lite', 'Full'):
        hashes = inventories[kind] = read(logs / (kind + '-hashes.json'))
        require(hashes.pop('StartNeuroModeler') == media[kind]['start']
                and manifest(hashes) == media[kind]['inventory'], kind)
    steps = data['cases']
    require([(s['label'], s['code']) for s in steps] == list(CODES.items()), 'cases')
    for step in steps:
        label, code = step['label'], step['code']
        reply = read(logs / (label + '.stdout'))
        require(reply == step['reply'] and reply['ok'] == (code == 0), label)
        if step['operation'] == 'install':
            server = read(logs / (label + '-https.json'))
            require(not server['errors'] and server['requests'] == step['requests'], label)
            require(all(r['peer'] == '127.0.0.1' and r['tls'] == report['protocol']
                        for r in server['requests']), label)
        if code == 69:
            require(reply['error'] == 'unavailable' and not step['requests'] and not step['verified'], label)
        if code == 65:
            require(reply['error'] == 'changed' and step['requests'] and not step['verified'], label)
    for name, start in [('publications', 5), ('control', 8)]:
        check_download(logs, report['choices'][name], inventories['Full'], *steps[start:start + 3])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, help='Directory with linux.json and lite/run02 through run04')
    root = parser.parse_args().folder
    report, build = read(DOCS / 'LiteHttps.json'), read(DOCS / 'InstalledLauncher.json')
    check_matrix(report, build)
    require(digest(root / 'linux.json') == report['source'], 'build report')
    for row in report['matrix']:
        check_run(root / 'lite' / row['name'], row, report, build['os']['linux']['media'])
        print(row['base'], row['cases'], 'OK')


if __name__ == '__main__':
    main()
