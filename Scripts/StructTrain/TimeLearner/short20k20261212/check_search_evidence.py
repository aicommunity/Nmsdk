"""Exercise the report reader against an existing engineering audit, without new windows."""
import copy
import json
import sys
from pathlib import Path
from search_evidence import check_final

report = json.loads(Path(sys.argv[1]).read_bytes())
sync = report['synchronization_tolerance_s']


def check(data):
    result = dict(criteria=data['criteria'], source_state_sha256=report['source_boundary']['sha256'],
                  actual_model_revision=report['model_revision'])
    return check_final(data, result, sync)


assert check(report)['joint'] == {'F': False, 'F1': False, 'F5': False}
for name in ('duplicate', 'amplitude', 'anchor', 'changed_score', 'wrong_state', 'sync'):
    changed = copy.deepcopy(report)
    if name == 'duplicate':
        changed['groups'][2]['fresh_trial_ids'][0] = changed['groups'][1]['fresh_trial_ids'][0]
    elif name == 'amplitude':
        changed['groups'][1]['measurement']['raw_potential'] += 0.00001
    elif name == 'anchor':
        changed['groups'][4]['measurement']['plateau_end'] += 0.00005
    elif name == 'changed_score':
        changed['criteria']['F5']['fresh_two_pass_convergence'] = True
    elif name == 'wrong_state':
        changed['source_boundary']['sha256'] = '0'*64
    else:
        changed['synchronization_tolerance_s'] *= 10
    try:
        check(changed)
    except ValueError as exc:
        print(name, 'rejected', str(exc))
    else:
        raise AssertionError(name)
missing = copy.deepcopy(report)
missing['groups'][1]['measurement'] = None
for value in missing['criteria'].values():
    value['passes'][0] = dict(status='invalid_observation', within_tolerance=False, residuals=[])
assert check(missing)['joint'] == dict(F=None, F1=None, F5=None)
print('Original and missing-measurement cases passed')
