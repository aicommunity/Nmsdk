"""Verify Windows .20 Developer trials from raw files, without running any product binary."""
import argparse
import json
from pathlib import Path

from Relink.Linux.verify_offline import DOCS, SYSTEMS, read, require, sha, signal
from Relink.Windows09 import build_check


REPORT = DOCS / 'WindowsDeveloper.json'
MODES = ('control', 'half')
APPS = {'console': 'NeuroModelerConsole', 'gui': 'NeuroModeler', 'registry': 'PublicRegistryProbe'}
PARTS = ['common', 'console', 'designer', 'developer']


def tools(folder):
    script = folder/'CheckDeveloper.cmake'
    require(script.read_bytes() == build_check.render(), 'standalone script')
    work = folder/'Check 02'
    check = read(work/'check.json')
    require(check['recipe'] == build_check.RECIPE and check['tools'] == 4 and check['system'] == 13
            and check['includes'] == 298 and check['searchedLibraries'] == 18 and not check['executed']
            and check['binarySha256'] == sha(work/'sample.exe'), 'x64 probe')
    for key, name in [('compile', 'cl'), ('link', 'link')]:
        require(check[key]['exit'] == 0 and sha(work/(name+'.log')) == check[key]['logSha256']
                and sha(work/(name+'.rsp')) == check[key]['responseSha256'], name)
    refused = {}
    for host, version in [('08', '14.44.35207'), ('15', '14.40.33807')]:
        log = folder/f'negative{host}.json'
        row = read(log)
        require(row['script'] == sha(script) and row['vc'] == version, host)
        for key, match in [('default', 'Missing build tools directory'), ('local', 'Wrong MSVC directory '+version)]:
            data = row[key]
            require(data['exit'] == 1 and not data['written'] and match in data['log']
                    and check['msvc'] in data['log'], (key, host))
        refused[host] = dict(msvc=version, log=sha(log), cmake=row['cmake'], codes=[1, 1], outputCreated=False)
    return dict(script=sha(script), probe=check, refused=refused)


def media(folder, layouts, ref):
    source = read(folder/'media.json')
    w = read(folder/'verified.json')
    tree = read(folder/'comparison.json')
    require(w['automatic'] == ['designer', 'console'] and w['requested'] == 'developer' and
            w['selected'] == tree['parts'] == PARTS and w['afterLaunchUnchanged'] and
            w['installFileCount'] == tree['countFull'] == tree['countLite'] == len(tree['fileHashes']) == 530
            and w['programFiles'] == 526 and w['identicalSha256'] == tree['rootSha256'] and
            w['activation'] == tree['activation'] and not tree['differences'], 'Developer selection')
    require(not w['releaseAuthorized'] and not w['stockHttpsPositive'] and w['liteStockCheck'] and
            w['liteStockHttpDenied'] == 64 and w['liteStockHttpsDenied'] == 69 and
            w['sentBytes'] == sum(source['files']['Full'][f'payload/{key}.zip'][1] for key in PARTS),
            'Lite client')
    for name in ('Full', 'Lite'):
        item = layouts[name]
        require(item['layout'] == w['layout'] and item['setup'] == w['fullSetup'] and
                source['inputs'][name+'.zip'] == item['archive']['sha256'], name)
        file = folder/name/'Stimulus.Output.txt'
        require(signal(file, ref) == w['trace']['lfSha256'] and sha(file) == w['trace']['sha256'], name)
    return {k: v for k, v in w.items() if k not in ('free', 'trace')} | {
        'proof': sha(folder/'verified.json'), 'comparison': sha(folder/'comparison.json'),
        'trace': w['trace']['lfSha256']}


def trial(folder, label, row, binary):
    require(read(folder/(label+'.json')) == row and sha(folder/(label+'.log')) == row['logSha256']
            and row['exit'] == (1 if label == 'standard' else 0) and row['binary'] == binary, label)
    if row['app'] == APPS['gui']:
        require(row['privateUi'], label)
    if label.endswith('-registry'):
        require((row['classes'], row['guide'], row['bindings']) == (325, 324, 9648), label)


def trace(folder, name, row, ref, project, save=False):
    file = folder/(name+'.txt')
    require(row['ticks'] == 24 and row['level'] == ref['level'] and row['highTicks'] == ref['highTicks']
            and row['inputs'] == project and (row['after'] != project) == save and
            row['traceSha256'] == sha(file) and row['traceSha256Lf'] == signal(file, ref), name)


def review(root):
    here = root/'WDev20'
    full = read(DOCS/'InstalledLauncher.json')['os']['windows']['media']
    refs = read(DOCS/'DeliveryEvidence.json')['relink']['Linux']['variants']
    parts = media(root/'winDev20/parts01/proof', full, refs['control'])
    probe = tools(here)
    before = read(here/'logs/before.out')
    for step in ('after-control', 'after-half', 'after-trial'):
        require(read(here/f'logs/{step}.out') == before, step)
    require(before['ok'] and not before['portal'] and before['requested'] == 'developer' and
            before['files'] == parts['programFiles'] and before['fileBytes'] == parts['programBytes'],
            'installed image')
    folder = here/'trial01/report'
    summary = read(folder.parent/'review.json')
    app = read(folder/'runtime.json')
    runs = app['runs']
    require(summary['activation'] == before['activation'] == parts['activation']
            and summary['pin'] == before['pin'] == parts['layout']
            and summary['full'] == full['Full']['archive']['sha256']
            and summary['approvedRecipe'] == probe['probe']['recipe'] == app['kit']['approved']
            and summary['msvc'] == probe['probe']['msvc'] and summary['sdk'] == probe['probe']['sdk']
            and summary['runtime'] == sha(folder/'runtime.json')
            and app['desktopClosed'] and not app['releaseAuthorized'] and len(runs) == 11, 'trial')
    normal = runs['standard']
    trial(folder, 'standard', normal, app['kit']['standard'])
    require(normal['missing'] == 'NCoursePulse' and normal['inputs'] == normal['after'] == app['example'],
            'ordinary program')
    variants = {}
    for mode in MODES:
        build = summary['reports'][mode]
        require(sha(here/mode/'Build/result.json') == build['result'] and
                build['builds'] == app['builds'][mode] and
                (build['kitFiles'], build['kitBytes'], build['objects'], build['libraries'])
                == (373, 2542609055, 170, 34), mode)
        saved = runs[mode+'-save']['after']
        for action in ('registry', 'inspect', 'save', 'console', 'gui'):
            name = mode+'-'+action
            run = runs[name]
            role = APPS.get(action, APPS['console'])
            image = here/mode/'Build/runtime'/(role+'.exe')
            require(role == run['app'] and build['builds'][role]['binary'] == sha(image), name)
            trial(folder, name, run, sha(image))
            if action in ('save', 'console', 'gui'):
                trace(folder, name, run, refs[mode], app['example'] if action == 'save' else saved, action == 'save')
        variants[mode] = dict(build=build, trace=runs[mode+'-save']['traceSha256Lf'])
    require(runs['control-save']['after'] == runs['half-save']['after'], 'same saved Windows project')
    for role in APPS.values():
        require(app['builds']['control'][role]['binary'] != app['builds']['half'][role]['binary'], role)

    folder = here/'exchange01/report'
    exchange = read(folder/'transfer.json')
    require(exchange['rows'] == 288 and len(exchange['runs']) == 12 and exchange['sourcesIdentical'],
            'Ubuntu transfer')
    project = exchange['runs']['22.04-control-console']['inputs']
    require(len(project) == 5, 'project file count')
    for system in SYSTEMS:
        for mode in MODES:
            source = root/'dev20/linux01'/system/('run-'+mode+'01')/'saved'
            require({p.name: sha(p) for p in source.iterdir()} == project, (system, mode))
            for action in ('console', 'gui'):
                name = '-'.join([system, mode, action])
                run = exchange['runs'][name]
                require(run['app'] == APPS[action], name)
                trial(folder, name, run, app['builds'][mode][APPS[action]]['binary'])
                trace(folder, name, run, refs[mode], project)
    return dict(version=before['version'], parts=parts, check=probe, variants=variants,
                ordinaryExit=normal['exit'], rows=144, runs=len(runs), plugin=app['kit']['plugin'],
                cmake=summary['cmake'], runtime=summary['runtime'], review=sha(here/'trial01/review.json'),
                windowsProject=runs['control-save']['after'], linuxProject=project,
                transfer=dict(systems=SYSTEMS, rows=288, runs=12, log=sha(folder/'transfer.json')),
                compilerInstalled=True, cleanWindows=False, releaseAuthorized=False, humanObservations=0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage14', type=Path)
    parser.add_argument('--write', action='store_true', help='Create a new report without overwriting an old one')
    args = parser.parse_args()
    doc = review(args.stage14)
    if args.write:
        with REPORT.open('x', encoding='utf-8', newline='\n') as stream:
            json.dump(doc, stream, ensure_ascii=False, sort_keys=True, indent=2)
            stream.write('\n')
    require(read(REPORT) == json.loads(json.dumps(doc)), 'recorded evidence')
    print('Windows Developer: 11 local runs, 12 runs from Ubuntu, 432 signal samples and two installations.')
