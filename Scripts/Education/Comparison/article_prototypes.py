"""Compare the four registered reference prototypes across two lifecycle campaigns."""
from collections import defaultdict
import csv
import gzip
import re
from pathlib import Path

sdk = Path(__file__).resolve().parents[3]
root = sdk / 'Docs/Audit/Neuron-Models-Comparison'
params = root / 'Parameters'
names = ('NArticleNeuron', 'NArticleNeuronN01', 'NArticleNeuron2015', 'NArticleNeuron2022Table')
cut = 'LocateConductanceCuts'


def generate():
    header = (sdk / 'Libraries/Nmsdk-PulseLib/Core/NArticleNeuron.h').read_text(encoding='utf-8')
    fields = re.findall(r'\bptPubParameter>\s+(\w+)', header)
    with (params / 'Parameter-Mapping.csv').open(encoding='utf-8-sig') as f:
        mapping = list(csv.DictReader(f))
    assert len(fields) == len(mapping) == len(set(fields)) == 46
    assert set(fields) == {r['reference'] for r in mapping}
    state = defaultdict(dict)

    def add(r, stage):
        key = r['component'], stage
        assert r['property'] not in state[key], key
        state[key][r['property']] = r['value']

    with gzip.open(params / 'Lifecycle.csv.gz', 'rt', encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if r['class'] == names[0] and r['property'] in fields:
                add(r, r['stage'])
    assert all(set(v) == set(fields) - {cut} for v in state.values())
    override = set()
    with (params / 'Conductance-Lifecycle.csv').open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            stage = r['stage']
            assert r['component'] in names and r['property'] == cut
            if r['profile'] == 'override':
                # Only the Parameters file supplies the override on the initial load.
                assert r['value'] == ('0' if stage == 'ModelXML' else '1')
                assert (r['component'], stage) not in override
                override.add((r['component'], stage))
                continue
            if r['profile'] == 'factory':
                if stage in ('Build', 'Reset'):
                    stage = 'factory' + stage
            else:
                assert r['profile'] == 'default' and stage.startswith('project_')
                stage = stage.removeprefix('project_')
            add(r, stage)
    project = {'opened'} | {prefix + step for prefix in ('', 'cycle1_', 'cycle2_', 'cycle3_')
                            for step in ('ModelXML', 'Parameters', 'Build', 'Reset', 'FirstStep')}
    factory = {'constructor', 'Default', 'prototype', 'TakeObject', 'factoryBuild', 'factoryReset'}
    assert override == {(name, stage) for name in names for stage in project}
    assert set(state) == {(name, stage) for name in names for stage in project | factory}
    for (name, stage), values in state.items():
        assert set(values) == set(fields)
        if stage == 'Default':
            assert values == state[names[0], 'prototype']
        elif stage != 'constructor':
            assert values == state[name, 'prototype'], (name, stage)
    for r in mapping:
        field = r['reference']
        yield [field, r['unit'], *(state[n, 'prototype'][field] for n in names)]


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    rows = list(generate())
    print({name: sum(row[i] != row[2] for row in rows) for i, name in enumerate(names, 2)})
    with (root / 'Reference-Neuron/Prototypes.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['property', 'unit', *names])
        writer.writerows(rows)
