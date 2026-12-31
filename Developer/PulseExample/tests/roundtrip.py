"""Component course. Exercise genuine binaries only on new, private project copies."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

FILES = ('project.ini', 'Model_00.xml', 'Parameters_00.xml', 'Interface.xml', 'README.md')
PULSES = {2, 3, 4, 10, 11, 12, 18, 19, 20}
PARAMETERS = dict(StartTick=2, WidthTicks=3, PeriodTicks=8, Amplitude=.75)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def project_files(path):
    return {f: digest(path / f) for f in FILES}


def inspect(path):
    for name in ('Model_00.xml', 'Parameters_00.xml'):
        root = ET.parse(path / name)
        source = root.find('./Model/Components/Stimulus')
        require(source is not None and source.get('Class') == 'NCoursePulse', name + ': class')
        values = {}
        for key in PARAMETERS:
            entries = source.findall('Parameters/' + key)
            require(len(entries) == 1, f'{name}: missing or duplicate {key}')
            raw = (entries[0].text or '').replace(',', '.')
            values[key] = float(raw) if key == 'Amplitude' else int(raw)
        require(0 < values['WidthTicks'] <= values['PeriodTicks'], f'{name}: WidthTicks outside period')
        require(values['StartTick'] >= 0 and 0 <= values['Amplitude'] <= 1, f'{name}: invalid start or level')
        require(values == PARAMETERS, f'{name}: expected Example01, got {values}')
    root = ET.parse(path / 'Model_00.xml')
    receiver = root.find('./Model/Components/Recorder')
    require(receiver is not None and receiver.get('Class') == 'UStatisticDoubleMatrix', 'recorder')
    links = root.findall('./Model/Links/elem')
    require(len(links) == 1 and len(links[0].findall('Item')) == 1 and
            len(links[0].findall('Connector')) == 1 and links[0].findtext('Item') == 'Stimulus' and
            links[0].find('Item').get('Name') == 'Output' and
            links[0].findtext('Connector') == 'Recorder' and
            links[0].find('Connector').get('Name') == 'InputMatrixData', 'connection')


def read_signal(path):
    data = path / 'StatisticLog' / 'Stimulus.Output.txt'
    rows = [line.split() for line in data.read_text(encoding='ascii').splitlines() if line.strip()]
    require(len(rows) == 24, f'{path.name}: got {len(rows)} samples')
    signal = []
    for k, row in enumerate(rows):
        tick, t, value = (float(x.replace(',', '.')) for x in row)
        require(tick == k and math.isclose(t, k / 1000, abs_tol=1e-12, rel_tol=0),
                f'{path.name}: time at {k}, got {tick}, {t}')
        expected = .75 if k in PULSES else 0
        require(value == expected, f'{path.name}: output at {k}, got {value}, expected {expected}')
        signal.append(value)
    return signal


def check(args, base):
    project = args.project.resolve(strict=True)
    original = project_files(project)
    inspect(project)
    report = {'inputs': original, 'executables': {}, 'samples': {}, 'standard': 'not supplied'}

    def invoke(case, binary, params, source=project, absent=False, invalid=False):
        root = base / case
        work = root / 'Example01'
        home = root / 'profile'
        runtime = root / 'local' / 'runtime' / 'Release'
        for folder in (work, home, root / 'tmp', runtime):
            folder.mkdir(parents=True)
        for f in FILES:
            shutil.copyfile(source / f, work / f)
        if invalid:
            for name in ('Model_00.xml', 'Parameters_00.xml'):
                tree = ET.parse(work / name)
                tree.find('.//Stimulus/Parameters/PeriodTicks').text = '2'
                tree.write(work / name, encoding='utf-8')
            try:
                inspect(work)
            except ValueError as ex:
                require('WidthTicks outside period' in str(ex), 'wrong reason for rejection')
            else:
                raise ValueError('bad width passed verification')
        before = project_files(work)
        binary = binary.resolve(strict=True)
        exe = runtime / binary.name
        shutil.copy2(binary, exe)
        report['executables'][case] = digest(exe)
        env = os.environ.copy()
        for key in ('HOME', 'USERPROFILE', 'APPDATA', 'LOCALAPPDATA', 'XDG_CONFIG_HOME',
                    'XDG_CACHE_HOME', 'XDG_DATA_HOME', 'NMSDK_PORTAL_TEST_HOME'):
            env[key] = str(home)
        for key in ('TEMP', 'TMP', 'TMPDIR'):
            env[key] = str(root / 'tmp')
        for key in ('PATH', 'LD_LIBRARY_PATH'):
            env[key] = os.pathsep.join(filter(None, (str(binary.parent), env.get(key))))
        env['QT_QPA_PLATFORM'] = 'offscreen'
        env['NMSDK_TRAINING_LANGUAGE'] = 'en'
        cmd = [str(exe), params[0], str(work / 'project.ini'), *params[1:]]
        result = subprocess.run(cmd, env=env, cwd=exe.parent, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        (root / 'log.txt').write_bytes(result.stdout)
        tail = result.stdout.decode('utf-8', 'replace')[-700:]
        if invalid:
            # ValidateProject checks loadability. Some releases report a structural
            # pass even after a component rejects its settings in Build/Reset.
            require(result.returncode in (0, 1, 2) and b'Configuration validation results' in result.stdout,
                    f'{case}: {tail}')
            require(before == project_files(work) and not (work / 'StatisticLog').exists(),
                    'invalid pulse: changed inputs or unwanted calculation')
            report['invalid_width'] = {
                'check_config': result.returncode,
                'diagnostic': b'WidthTicks must be in [1,PeriodTicks]' in result.stdout,
                'accepted_by_course': False,
            }
        elif absent:
            require(result.returncode == 1 and b"Class 'NCoursePulse' does not exist in storage" in result.stdout,
                    f'{case}: {tail}')
            require(before == project_files(work) and {f.name for f in work.iterdir()} == set(FILES),
                    'unregistered class: project changed or calculation started')
            report['standard'] = {'code': result.returncode, 'missing': 'NCoursePulse'}
        else:
            require(result.returncode == 0, f'{case}: code {result.returncode} {tail}')
            inspect(work)
            if '--start-calc' in params:
                report['samples'][case] = read_signal(work)
        return work

    config = ['--check-config']
    calculate = ['--config', '--start-calc', '--calc-time', '0.024', '--exit-after-calc']
    invoke('preflight', args.console, config)
    invoke('invalid-width', args.console, config, invalid=True)
    if args.standard:
        invoke('missing', args.standard, config, absent=True)
    saved = invoke('save', args.console, [*calculate, '--save-project'])
    require(digest(saved / 'Model_00.xml') != original['Model_00.xml'] and
            digest(saved / 'Parameters_00.xml') != original['Parameters_00.xml'], 'no saved project')
    invoke('console', args.console, calculate, saved)
    invoke('designer', args.gui, calculate, saved)
    require((base / 'designer' / 'profile' / 'ui-test.ini').is_file(), 'no isolated GUI session')
    require(report['samples']['console'] == report['samples']['designer'] == report['samples']['save'],
            'signals differ')
    require(project_files(project) == original, 'source changed')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--console', type=Path, required=True)
    parser.add_argument('--gui', type=Path, required=True)
    parser.add_argument('--standard', type=Path, help='Console built without the example')
    parser.add_argument('--project', type=Path, default=Path(__file__).resolve().parents[1] / 'Example01')
    parser.add_argument('--out', type=Path, help='Keep private data in a new directory')
    options = parser.parse_args()
    if options.out:
        directory = options.out.resolve()
        require(not directory.is_relative_to(options.project.resolve()), 'choose --out outside the source')
        directory.mkdir(parents=True)
        summary = check(options, directory)
        (directory / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    else:
        with tempfile.TemporaryDirectory(prefix='nc-pulse-') as name:
            summary = check(options, Path(name))
    print(json.dumps(summary, separators=(',', ':')))
