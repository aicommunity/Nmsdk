"""Verify run_body_experiments against archived samples without replacing them."""
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3] / 'Docs/Audit/Neuron-Models-Comparison'


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def traces():
    body = ROOT / 'Results/N01-Nonlinear/Body'
    for e, directory in [(7, body), (9, body / 'Fine/Solver')]:
        for r in rows(directory / 'Repeat.csv'):
            mid, key = r['source'], r['key']
            source = ROOT / f'MATLAB/Direct/Ports/{mid}/source.txt'
            model = Path(source.read_text(encoding='utf-8-sig').splitlines()[0]).stem
            archive = (directory / 'Signals' if e == 7 else directory) / f'{mid}-{key}.csv.gz'
            yield f'n01-body-e{e}', model, key, archive, '', r['first_sha256']
    grid = ROOT / 'Results/N02-frequency/Grid64'
    sid = {(r['model'], r['source']): r['SID'] for r in rows(grid.parent / 'Network-Counters.csv')}
    for batch in json.loads((grid / 'Grid.json').read_text())['batches']:
        model = {'007': 'FFCharacteristic', '008': 'FFCharacteristicBySize'}[batch['source']]
        for c in batch['cases']:
            uid = batch['group'] + '-' + c['id']
            for e in ([7, 9, 11] if batch['source'] == '007' else [7]):
                archive = grid / 'Body' / (f'{uid}-Simulink.npz' if e == 7 else f'Tolerance/{uid}-e{e}.npz')
                for k, field in [(1, 'output'), (3, 'potential_sum')]:
                    key = f"x{sid[model, c['cell']]}_{k}"
                    yield f'n02-body-e{e}', model, key, archive, field, ''
    mat = ROOT / 'Results/Table2022/MATLAB'
    for r in rows(mat / 'Repeat.csv'):
        mode, key = r['profile'], r['key']
        yield 'table2022', mode, key, mat / f'{mode}-{key}.csv.gz', '', r['sha256']


def check_sources(base, log):
    clone = ROOT.parents[2] / '.lab/NeuroMatlab'
    pin = '38938b6858dd26b4492f1f8e1c2b08bcbcd611a0'
    def git(*args):
        return subprocess.check_output(['git', '--no-optional-locks', '-C', clone, *args])
    if git('rev-parse', 'HEAD').decode().strip() != pin or git('status', '--porcelain'):
        raise ValueError('Expected clean NeuroMatlab clone at ' + pin)
    for name in ('source', 'n01-body-e7', 'n01-body-e9'):
        folder = base / name
        files = [Path('NeuroModelerLibrary.mdl')]
        if name == 'source':
            files.append(Path('Experiments/Neuroinfo21Msk/Experiment_for_article.slx'))
            files.extend(Path('N02 Typical neuron model activity tests') / (m + '.mdl')
                         for m in ['FFCharacteristic', 'FFCharacteristicBySize'])
        else:
            for mid in ['003', '004', '005']:
                source = ROOT / f'MATLAB/Direct/Ports/{mid}/source.txt'
                files.append(Path(source.read_text(encoding='utf-8-sig').splitlines()[0]))
        for file in files:
            if (clone / file).read_bytes() != (folder / file).read_bytes():
                raise ValueError(f'Changed source {name}/{file}')
    text = log.read_text(encoding='utf-8', errors='replace')
    for model, signals in [('SimpleNeuronTest', 5), ('NeuronSizeActivity', 33), ('PresynapticInhibition', 17)]:
        for e in [7, 9]:
            with (base / f'n01-body-e{e}' / (model + '-settings.csv')).open(encoding='utf-8-sig') as f:
                version, solver, exponent, _ = next(csv.reader(f))
            if solver != 'ode45' or int(exponent) != e or 'R2023b' not in version:
                raise ValueError(f'Unexpected settings in {model} e{e}')
        for trial in (1, 2):
            if text.count(f'OBSERVED {model} {trial} {signals} ode45 2023b') != 2:
                raise ValueError(f'Unexpected observations in {model}')
    for model, runs in [('FFCharacteristic', 3), ('FFCharacteristicBySize', 1)]:
        for trial in (1, 2):
            if text.count(f'{model} {trial} ode45 2023b') != runs:
                raise ValueError(f'Unexpected solver log in {model}')
    reported = re.findall(r"Solver:\s+'([^']+)'\s+MaxStepSize:\s+([\de.+-]+)\s+Table2022 (on|off) (\d+)", text)
    applied = rows(ROOT / 'Results/Table2022/MATLAB/Applied.csv')
    if len(reported) != 4 or reported != [(r['solver'], r['max_step_s'], r['profile'], r['trial']) for r in applied]:
        raise ValueError('Check actual solver and step in MATLAB log')
    if "error was caught while executing 'onCleanup'" in text or 'Error using Simulink.fileGenControl' in text:
        raise ValueError('Check MATLAB cleanup and cache folder configuration')
    if 'Body observations complete in ' not in text:
        raise ValueError('Incomplete run')


def verify(base):
    result = []
    expected = set()
    for folder, model, key, archive, field, digest in traces():
        a, b = [base / folder / f'{model}-{n}-{key}.csv' for n in (1, 2)]
        if a in expected:
            raise ValueError(f'duplicate signal {a}')
        expected.update([a, b])
        raw = a.read_bytes()
        if raw != b.read_bytes():
            raise ValueError(f'repeat differs {a}')
        sha = hashlib.sha256(raw).hexdigest()
        if field:
            with np.load(archive) as prior:
                xy = np.column_stack([prior['time_s'], prior[field]])
            if not np.array_equal(xy, np.loadtxt(io.BytesIO(raw), delimiter=',')):
                raise ValueError(f'array differs {a} {field}')
        elif sha != digest or gzip.decompress(archive.read_bytes()) != raw:
            raise ValueError(f'archive differs {a}')
        result.append([folder, model, key, len(raw.splitlines()), archive.relative_to(ROOT).as_posix(), field, sha])
    actual = {f for directory in {p.parent for p in expected} for f in directory.glob('*-[12]-*.csv')}
    if len(result) != 326:
        raise ValueError(f'Expected 326 signal pairs, got {len(result)}')
    if actual != expected:
        raise ValueError(actual ^ expected)
    for name in ('ports.csv', 'solver.csv', 'masks.csv'):
        if rows(base / 'table2022' / name) != rows(ROOT / 'Results/Table2022/MATLAB' / name):
            raise ValueError(f'Simulink settings differ in {name}')
    return result


if __name__ == '__main__':
    check_sources(Path(sys.argv[1]), Path(sys.argv[3]))
    records = verify(Path(sys.argv[1]))
    with Path(sys.argv[2]).open('x', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow('batch model signal samples archive field repeat_sha256'.split())
        writer.writerows(records)
    print(len(records), 'verified pairs,', sum(r[3] for r in records), 'samples per run')
