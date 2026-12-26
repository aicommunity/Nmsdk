"""Verify GUI research results against the recorded pre-fix run and NeuronLab references."""
import argparse
import hashlib
import json
from pathlib import Path
from catalog_acceptance import studies, load

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / 'Docs/GUI/Research/phase0.json'
CASES = ('boundary', 'changed', 'check', 'Legacy-SpikeTrainer', 'Legacy-XOR', 'mean',
         'network', 'pca', 'steps', 'train')
SIGNALS = ('traces.bin', 'iris-traces.bin', 'initial/Model_00.xml', 'final/Model_00.xml',
           'after.xml', 'before.xml', 'dataset.json')
NUMBERS = ('initial', 'final', 'history', 'seconds', 'effective', 'counts', 'stages',
           'console', 'responses', 'labels', 'structures', 'pattern', 'prototypeIds')


def digest(value):
    data = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(data.encode('utf-8')).hexdigest()


def lines(file):
    return file.read_text(encoding="utf-8").splitlines()


def sweep(folder, count, filename):
    names = []
    for path in folder.glob('*/' + filename):
        events = lines(path)
        assert events[-1] in ('PASS', 'DONE'), path
        assert not any(line.startswith(('FAIL', 'SWEEP_FAIL')) for line in events), path
        names.extend(line[9:] for line in events if line.startswith('SWEEP_OK '))
    assert len(names) == len(set(names)) == count, (folder, len(names), len(set(names)))
    return len(names)


def numerical(folder, label, initial=False):
    reference = folder / (label + 'ref')
    rows = studies([reference])
    results = {}
    for key in CASES:
        assert rows[key]['cycles_verified'] == 3, key
        meta = load(reference / key / 'roundtrip0/experiment.json')
        results[key] = dict(numerical=digest({k: meta[k] for k in NUMBERS}),
                            signals={k: v for k, v in meta['sha256'].items() if k in SIGNALS})
    checks = load(ROOT / 'Docs/GUI/NeuronLab/checks.json')
    expected = {row['id'].split('/')[-1]: row['sha'] for row in checks if row['cycle'] == 0}
    actual = {}
    for path in (folder / (label + 'nl-matrix')).glob('*/tests.log'):
        for line in lines(path):
            if line.startswith('RESULT '):
                _, key, ticks, value, *_ = line.split()
                assert int(ticks) > 0 and key not in actual, key
                actual[key] = value
    assert len(actual) == 68 and actual == expected, set(actual.items()) ^ set(expected.items())
    opened = lines(folder / (label + 'nl-openAll') / '0/tests.log')
    assert opened[-1] == 'DONE' and not any(s.startswith('FAIL') for s in opened)
    lab_sweep = sweep(folder / (label + 'nl-sweep'), 68, 'tests.log')
    summary = dict(archives=results, irisErrors=rows['mean']['errors'],
                   mc01=rows['network']['decisions'], projects=rows['all']['opened'],
                   neuronLab=dict(signalCount=len(actual), digests=digest(actual), sweep=lab_sweep))
    if not initial:
        previous = load(BASELINE)
        for key in results:
            assert results[key] == previous['archives'][key], (key, results[key], previous['archives'][key])
        assert summary == previous, 'historical summary changed'
        complete = folder / (label + 'sweep')
        summaries = [load(p) for p in complete.glob('*/result.json')]
        assert summaries and all(not row['issues'] and row['code'] == 0 for row in summaries)
        assert sum(row['opened'] for row in summaries) == 272
        assert sweep(complete, 272, 'events.txt') == 272
        for p in [*complete.glob('*/process.log'), *reference.glob('*/process.log')]:
            assert not any('SaveFileSafe' in s or 'Core-SaveProject: Can' in s for s in lines(p)), p
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('build', type=Path)
    parser.add_argument('prefix', help='prefix shared by ref, sweep, nl-matrix, nl-openAll and nl-sweep')
    args = parser.parse_args()
    numerical(args.build, args.prefix)
    print("PASS 68 signals and 272 projects, 10 numerical archives x 3 cycles, Iris 150, MC01 30")
