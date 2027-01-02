"""Reconcile six installer runs with reviewed local inputs and the historical data trial."""
import argparse
import json
from pathlib import Path
import struct

from accept_edition_transfer import BASE, DESKTOP, REFERENCE
from layout import digest, document, load, measure, ordinary, require, sha

DOCS = Path(__file__).resolve().parents[1]/'Docs/ResearchPortal'
CASES = ('standalone', 'base', 'developer')
CHANNELS = ('PGenerator', 'CSNM', 'IaF')


def control(folder):
    # Independent records collected from the old sample files and two ways of resolving a user override.
    report = load(folder/'verified.json')
    require(report['sourceUnchanged'] and report['reference'] == REFERENCE and
            report['relativeResult'] == report['personal'] and report['personal']['highTicks'] == 16,
            'No independent input check')
    traces = {}
    for channel in CHANNELS:
        files = [folder/(k+'-'+channel+'.Output.txt') for k in ('shared', 'local')]
        original = report['recordings']['shared'][channel]
        require(original == report['recordings']['local'][channel] and
                all(measure(f)[1] == original for f in files), 'Different personal recordings')
        rows = [list(map(float, s.replace(',', '.').split()))
                for s in files[0].read_text(encoding='utf-8-sig').splitlines()]
        cols = 3 if channel == 'PGenerator' else 5
        require(len(rows) == 3200 and all(len(r) == cols and r[0] == i for i, r in enumerate(rows)),
                'Missing sample')
        traces[channel] = digest(b''.join(struct.pack('<'+'d'*cols, *r) for r in rows))
    return dict(raw=measure(folder/'verified.json')[1], traces=traces)


def validate_logs(folder, report, case):
    separate = case == 'standalone'
    developer = case == 'developer'
    calls = report['calls']
    labels = [r['name'] for r in calls]
    require(len(set(labels)) == len(labels) == dict(standalone=29, base=23, developer=30)[case],
            'Incomplete command log')
    receipts = {}
    for entry in calls:
        key = entry['name']
        require(key.replace('-', '').isalnum() and key.isascii(), 'Wrong command name')
        for field, suffix in (('stdout', '.out'), ('stderr', '.err')):
            path = folder/(key+suffix)
            ordinary(path)
            require(measure(path)[1] == entry[field], 'Changed log: '+key)
        out = folder/(key+'.out')
        if key == '04-blocked':
            require(separate and entry['exit'] == 65 and load(out)['error'] == 'changed', 'Unsafe transition')
            continue
        require(entry['exit'] == 0, 'Command failed')
        if key.endswith('-read'):
            require(all(term in out.read_bytes() for term in
                        (b'Configuration is VALID', b'Errors: 0', b'Channels loaded: 1/1', b'Model empty: No')),
                    'Private project failed to load')
        if key.endswith(('-apply', '-plan', '-check')):
            item = load(out)
            require(item['ok'] and item['target'] == report['target'] and item['downloadBytes'] == 0
                    and item['status'] == ('plan' if key.endswith('-plan') else 'done'), 'Wrong setup receipt')
            receipts[key] = item
    ids = ('03', '05', '06', '07', '09') if separate else ('03', '04', '05', '06')
    for suffix in ('-read', '-calc', '-pulse'):
        expected = set() if suffix == '-pulse' and not developer else {k+suffix for k in ids}
        require({v for v in labels if v.endswith(suffix)} == expected, 'Missing command '+suffix)
    require(('04-blocked' in labels) == separate, 'Refusal missing')
    return receipts


def review(folder, platform, case, reference):
    standalone = load(DOCS/'StandaloneEvidence.json')['packages'][platform]
    modular = load(DOCS/'ModularEvidence.json')['media'][platform]['0.0.0.18']
    separate = case == 'standalone'
    sdk = case == 'developer'
    old = standalone['layoutSha256' if separate else 'sourceLayoutSha256']
    path = folder/'report.json'
    r = load(path)
    require(r['case'] == case and r['target'] == standalone['target'] and r['previous'] == old
            and r['latest'] == modular['layout'] and r['latestTool'] == modular['setup']['sha256']
            and not any(r[k] for k in ('cleanSystem', 'releaseAuthorized', 'actualInstaller')), 'Wrong source')
    require(r['samples'] == 3200 and r['amplitude'] == .5 and r['control'] == REFERENCE and
            r['traces'] == reference['traces'], 'Edited signal differs from old project')
    params = r['personal']['Projects/My Fig5/Parameters_00.xml'][1]
    require(params != r['originalParameters'] and len(r['personal']) == 8 and sha(r['protectedDigest']),
            'No private edit')
    receipts = validate_logs(folder, r, case)
    stages = r['stages']
    if separate:
        actions = ['install', 'install', 'change', 'rollback', 'return']
        require(r['refused']['current'] == stages[0]['current'] == stages[-1]['current'] and
                stages[1]['slots'][0] == stages[3]['slots'][0], 'Desktop not restored')
        require([s['components'] for s in stages] == ['', DESKTOP, DESKTOP+',course', DESKTOP, ''],
                'Desktop checkbox mismatch')
        require(not r['difference']['changed'] and not r['difference']['added'], 'Changed desktop content')
    else:
        actions = ['install']+(['developer'] if sdk else [])+['update', 'rollback', 'update']
        a, b, c, d = stages[-4:]
        require(a['page'] == c['page'] != b['page'] == d['page'] and a['portal'] == c['portal'] !=
                b['portal'] == d['portal'] and a['slots'][0] == c['slots'][0]
                and b['current'] == d['current'] and receipts['06-apply']['candidateBytes'] == 0,
                'Wrong portal after recovery')
        require(b['components'] == d['components'] == BASE+(',developer' if sdk else '')
                and not (a['components'] or c['components']), 'Changed selection')
        require(len(r['difference']['changed']) == 3 and r['difference']['added'] == 108,
                'No change to the actual payload')
    require(not r['difference']['missing'] and [s['action'] for s in stages] == actions, 'Missing transition')
    for stage in stages:
        step = stage['name']
        if stage['action'] != 'return':
            for suffix in ('-plan', '-apply', '-check'):
                data = receipts[step+suffix]
                require(data['files'] == stage['files'] and data['version'] == stage['version']
                        and data['developer'] == stage['developer'] and data.get('requested', '') == stage['components']
                        and data['pin'] == (r['latest'] if stage['components'] else old), 'Wrong installation state')
        if sdk and step == '01':
            continue
        require(stage['signals'] == reference['traces'] and ('pulse' in stage) == sdk
                and stage['developer'] == sdk, 'Incorrect trial')
    removals = {}
    for name in (['08-remove-full', '10-remove-original'] if separate else ['07-remove-full']):
        status = receipts[name+'-apply']
        require(status['removed'] == r[name]['removed'] == receipts[name+'-plan']['files']
                and status['retained'] == 0 and not status['folderRemains'] and r[name]['preserved'] >= r['protected'],
                'Incomplete removal')
        removals[name] = r[name]
    return dict(raw=measure(path)[1], commands=len(r['calls']), protected=r['protected'], removals=removals,
                previous=old, previousTool=r['previousTool'], latest=r['latest'], parameters=params,
                files=[s['files'] for s in stages], difference=r['difference'],
                responses=[s['responses'] for s in stages if 'responses' in s],
                pulses=[s['pulse'] for s in stages if 'pulse' in s],
                pages=[s['page'] for s in stages if 'page' in s],
                calculations=sum('signals' in s for s in stages))


def pulse(path, digests):
    raw = path.read_bytes()
    require(len(digests) == 4 and set(digests) == {digest(raw)}, 'Pulse file changed')
    rows = raw.decode('utf-8-sig').splitlines()
    require(len(rows) == 24, 'Expected 24 samples')
    for i, line in enumerate(rows):
        tick, t, level = map(float, line.replace(',', '.').split())
        require(tick == i and abs(t-i/1000) <= 1e-12 and level == (0.75 if 2 <= i % 8 <= 4 else 0),
                'Unexpected example output')
    return digest(raw.replace(b'\r\n', b'\n'))


def browser_record(folder, source):
    path = folder/'report.json'
    r = load(path)
    require(source['previous'] == r['old'] and source['latest'] == r['new']
            and not any(r[k] for k in ('cleanSystem', 'releaseAuthorized', 'independentReview')),
            'Unrelated browser report')
    expected = ['install', 'update', 'update', 'rollback', 'update', 'change', 'rollback', 'remove', 'install', 'remove']
    require([c['operation'] for c in r['commands']] == expected, 'Missing installation operation')
    receipts = {}
    for entry in r['commands']:
        key = entry['step']
        require(key in ('01', '01-busy', '02', '03', '04', '05', '06', '06-remove', '07', '07-remove')
                and key not in receipts, 'Unexpected setup step')
        receipt = folder/(key+'.out')
        require(measure(receipt)[1] == entry['receipt'], 'Changed setup result')
        item = load(receipt)
        if key == '01-busy':
            require(entry['code'] == 75 and item['ok'] is False and item['error'] == 'busy', 'No busy refusal')
        else:
            require(entry['code'] == 0 and item['ok'] is True and item['operation'] == entry['operation']
                    and item['target'] == r['target'] and item['downloadBytes'] == 0, 'Setup error')
            if key.endswith('-remove'):
                require(not item['retained'] and not item['folderRemains'] and item['removed'] == item['files'],
                        'Incomplete removal')
        receipts[key] = item
    items = r['states']
    require([row['step'] for row in items] == [f'{i:02}' for i in range(1,8)], 'Missing browser state')
    screens = {'01-after-refusal': measure(folder/'01-after-refusal.png')[1]}
    for state in items:
        step = state['step']
        actual = load(folder/(step+'-browser.json'))
        require({k: v for k, v in state.items() if k not in ('current', 'slot', 'screen')} == actual
                and actual['origin'] == 'http://127.0.0.1:18724' and not actual['errors'] and actual['count'] == 2
                and actual['course'] == (step != '05'), 'Mismatched browser results')
        receipt = receipts[step]
        require(state['slot'] == receipt.get('activation', receipt['pin']+'b'), 'Wrong active program')
        screens[step] = measure(folder/(step+'.png'))[1]
        require(screens[step] == state['screen'], 'Changed screenshot')
    entry = items[0]
    require(entry['unsavedWhileBusy'] and entry['reload'] and sha(entry['value']) and
            {i['value'] for i in items} == {entry['value']} and items[4]['disabledStatus'] == 404 and
            receipts['05']['installed'] == 'publications' and receipts['05']['automatic'] == '',
            'Missing history or unavailable course check')
    return dict(raw=measure(path)[1], driver=r['driver'], browser=entry['browser'], node=r['node'],
                codes=[c['code'] for c in r['commands']], record=entry['value'], attempts=entry['count'],
                origin=entry['origin'], available=[i['course'] for i in items], screenshots=screens,
                disabledStatus=items[4]['disabledStatus'], unsavedWhileBusy=entry['unsavedWhileBusy'],
                checkedReload=entry['reload'], programFiles=[receipts[i['step']]['files'] for i in items])


def reconcile(windows, linux, actual, stimuli, histories):
    reference = control(actual)
    result = {}
    for platform, folders in [('windows', windows), ('linux', linux)]:
        result[platform] = {case: review(folder, platform, case, reference) for case, folder in zip(CASES, folders)}
    trials = [r for by_os in result.values() for r in by_os.values()]
    require(len(trials) == 6 and len({r['parameters'] for r in trials}) == 1, 'Different private cases')
    for case in CASES:
        require(result['windows'][case]['pages'] == result['linux'][case]['pages'], 'Different portal pages')
    pulse_hashes = [pulse(path, result[platform]['developer']['pulses'])
                    for platform, path in zip(('windows', 'linux'), stimuli)]
    require(len(pulse_hashes) == 2 and pulse_hashes[0] == pulse_hashes[1], 'Pulse data differ after LF conversion')
    records = {p: browser_record(folder, result[p]['base']) for p, folder in zip(('windows', 'linux'), histories)}
    require(len(records) == 2, 'Expected one profile per platform')
    return dict(control=reference, platforms=result, samples=3200, amplitude=.5, pulseLF=pulse_hashes[0],
                courseHistory=records,
                commands=sum(t['commands'] for t in trials), runs=sum(t['calculations'] for t in trials),
                cleanSystem=False, realLegacyInstall=False, independentReview=False, releaseAuthorized=False)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('windows', 'linux'):
        cli.add_argument('--'+name, nargs=3, type=Path, required=True, metavar=('STANDALONE', 'BASE', 'DEVELOPER'))
    cli.add_argument('--actual', type=Path, required=True)
    cli.add_argument('--stimuli', nargs=2, type=Path, required=True, metavar=('WINDOWS', 'LINUX'))
    cli.add_argument('--histories', nargs=2, type=Path, required=True, metavar=('WINDOWS', 'LINUX'))
    args = cli.parse_args()
    result = reconcile(args.windows, args.linux, args.actual, args.stimuli, args.histories)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
