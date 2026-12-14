"""Reconcile historical and later measurements by identity, without rerunning models."""
import csv
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

root = Path(__file__).resolve().parents[3] / 'Docs/Audit/Neuron-Models-Comparison'
history = root.parent / 'Branch-History'


def rows(name, base=root):
    with (base / (name + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def index(records, *keys):
    result = {}
    for record in records:
        key = tuple(record[k] for k in keys)
        if key in result:
            raise ValueError(f'duplicate {key}')
        result[key] = record
    return result


def alternatives():
    coverage = index(rows('Alternative-Coverage', history), 'commit', 'issue')
    assert len(coverage) == 46 and coverage.keys() == index(rows('Alternative-Fixes', history), 'commit', 'issue').keys()
    count = 0
    for r in coverage.values():
        assert (history / r['evidence']).is_file()
        if r['kind'] == 'compile':
            assert r['evidence'] in ('Vector-Four.csv', 'Shape-Sources.csv')
            continue
        assert int(r['selected_pass']) == int(r['common_cases']) > 0
        count += int(r['selected_pass'])
    vector = index(rows('Vector-Four', history), 'state')
    assert len(vector) == 4 and len({r['probe_sha256'] for r in vector.values()}) == 1
    assert vector['reviewed',]['compiler_exit'] == vector['reviewed',]['test_exit'] == '0'
    assert index(rows('Shape-Sources', history), 'variant')['selected',]['compilation_exit'] == '0'
    shape = [r for r in rows('Shape-Control', history) if r['variant'] == 'selected']
    assert shape and all(r['result'] == 'pass' for r in shape)
    print('selected cases (including reused checks)', count, 'shape', len(shape))


def scalar_summary():
    keys = 'project', 'xpath'
    decisions = index(rows('Configuration-Decisions', history), *keys)
    dependent = index(rows('Dependent-Values', history), *keys)
    assert set(dependent) == {k for k, r in decisions.items() if r['action'] == 'review'}
    assert all(r['historical_intent'] == 'unknown' for r in dependent.values())
    assert len(dependent) == 486 and len(decisions) == 21770
    delta = index(rows('Cable-Scalar-Delta', history), *keys)
    assert delta == index(rows('Array-Scalar-Delta', history), *keys)
    assert set(delta) == {k for k, r in decisions.items() if r['full_status'] == 'unavailable'}
    voltage = index(rows('Array-Voltage', history), 'project', 'file', 'xpath', 'treatment', 'cycle')
    totals = defaultdict(Counter)
    for (file, xpath), record in decisions.items():
        project, xml = file.rsplit('/', 1)
        counts = totals[project]
        counts[record['action']] += 1
        status = record['full_status']
        counts['initial_' + status] += 1
        if (file, xpath) in delta:
            update = delta[file, xpath]
            assert update['prior_status'] == status and float(update['input']) == float(record['repaired'])
            for cycle in '123':
                value = voltage[project, xml, xpath, 'all', cycle]
                assert value['finite'] == 'True' and float(value['saved']) == float(update['final_save']) == 0
            status = update['final_status']
        counts[status] += 1
    profiles = rows('Cable-Full-Profile', history)
    assert len(profiles) == len(totals) == 76
    for profile in profiles:
        name = profile['project'].replace('\\', '/')
        assert profile['exit'] == '0' and not profile['missing_classes']
        counts = totals[name]
        for k in ('equal', 'changed', 'unavailable'):
            assert counts[k] == int(profile[k]), (name, k)
        assert 'invalid_channels' not in counts
        counts['invalid_channels'] = len(profile['invalid_cable_grids'].split())
    return totals


def simulation():
    matrix = index(rows('Experiments/Experiment-Matrix'), 'group', 'id', 'Hz')
    data = index(rows('Results/Measurements'), 'group', 'case', 'hz', 'implementation', 'trial')
    assert len(matrix) == 342 and len(data) == 4 * len(matrix)
    for case, record in matrix.items():
        assert record['repeat'] == '2'
        for code in ('PulseLib', 'NArticleNeuron'):
            a, b = [data[case + (code, trial)] for trial in '12']
            assert a['sha256'] == b['sha256'] and len(a['sha256']) == 64, case
    selection = index(rows('Model-History/Selection'), 'publication', 'group', 'case')
    assert len(selection) == 120
    from model_selection import generate
    for values in generate():
        record = selection[tuple(values[:3])]
        assert list(record.values()) == ['' if v is None else str(v) for v in values], values[:3]
        assert (float(record['max_curve_au']) <= 0.0005) == (record['curve_pass'] == 'True')
        for path in {record['protocol'], record['evidence'], record['curve_table'] or record['evidence']}:
            assert (root / path).is_file(), record
    print('curve criteria', Counter((k[0], r['curve_pass']) for k, r in selection.items()))
    cases = {(g, c) for p, g, c in selection if p == '2022'}
    assert len(cases) == 36
    replay = index(rows('Results/Table2022/Projects/Replay'), 'group', 'case', 'profile', 'Hz', 'trial')
    assert len(replay) == 288
    for case, profile, hz in product(cases, ('C2', 'C3'), ('8000', '64000')):
        a, b = [replay[case + (profile, hz, trial)] for trial in '12']
        assert a['project_sha256'] == b['project_sha256'] == a['experiment_sha256'] == b['experiment_sha256']
        assert a['input_sha256'] == b['input_sha256'] and len(a['project_sha256']) == 64
    runs = index(rows('Results/Wiring-Replay'), 'project', 'key', 'cycle')
    assert set(runs) == {(p, k, c) for p, k, _ in runs for c in '0123'}
    assert len(runs) == 584 and len({p for p, _, _ in runs}) == 29
    for (project, key, cycle), r in runs.items():
        assert cycle in '0123' and len(cycle) == 1
        assert r['current_sha256'] == r['reference_sha256'] == runs[project, key, '0']['current_sha256']
        changed = project == 'IaFMidpoint' and key in ('NIaF.LTZone.Output', 'NIaF.LTZone.OutputPotential')
        assert (r['current_sha256'] != r['prior_sha256']) == changed


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    alternatives()
    totals = scalar_summary()
    simulation()
    print(sum(totals.values(), Counter()))
    fields = 'restore review initial_equal initial_changed initial_unavailable equal changed unavailable invalid_channels'.split()
    with (history / 'Configuration-Reconciliation.csv').open('w', encoding='utf-8', newline='') as stream:
        out = csv.writer(stream, lineterminator='\n')
        out.writerow(['project', *fields])
        for name, counts in sorted(totals.items()):
            out.writerow([name, *(counts[k] for k in fields)])
