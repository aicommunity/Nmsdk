"""Bind finalized Train packet/CSV pairs to execution and restored bundle index.

Temporary raw-trial names are intentionally excluded: the production writer
renames every closed pair when it finalizes a successful or stopped Train.
This verifies metadata inventory, not CSV contents or Native ownership.
"""
import re

from .native_evidence import require


def finalized_trial_inventory(execution, members, *, native_member):
    boundary = execution.get('completed_boundary')
    require(type(boundary) is bool, 'trial_inventory_boundary_missing')
    require(execution.get('execution') == 'completed', 'trial_inventory_execution_not_closed')
    count = execution.get('native_execution_counts', {}).get('native_trials')
    require(type(count) is int and count > 0, 'trial_inventory_invalid_native_count')
    require(type(members) is dict and native_member and
            not native_member.startswith('/') and
            all(p not in ('', '.', '..') for p in native_member.split('/')),
            'trial_inventory_invalid_bundle_scope')
    prefix = 'train_state_trial_' if boundary else 'train_stopped_trial_'
    wanted = {prefix+str(i)+ext for i in range(1, count+1) for ext in ('.csv', '.json')}
    artifacts = execution.get('artifacts')
    require(type(artifacts) is list, 'trial_inventory_artifacts_missing')
    records = {}
    for row in artifacts:
        require(type(row) is dict and type(row.get('path')) is str,
                'trial_inventory_invalid_artifact')
        name = row['path']
        require(name not in records, 'trial_inventory_duplicate_artifact')
        records[name] = row
    def trial_name(name):
        return name.startswith(('raw-trial-', 'train_state_trial_', 'train_stopped_trial_'))
    require({n for n in records if trial_name(n)} == wanted,
            'trial_inventory_execution_pair_set_changed')
    stem = native_member+'/'
    indexed = {n[len(stem):] for n in members if n.startswith(stem) and trial_name(n[len(stem):])}
    require(indexed == wanted, 'trial_inventory_bundle_pair_set_changed')
    for name in sorted(wanted):
        row = records[name]
        require(type(row.get('bytes')) is int and row['bytes'] > 0 and
                type(row.get('sha256')) is str and
                re.fullmatch('[0-9a-f]{64}', row['sha256']) is not None,
                'trial_inventory_invalid_content_record')
        require(members[stem+name] == {k: row[k] for k in ('bytes', 'sha256')},
                'trial_inventory_execution_bundle_content_mismatch')
    return [dict(ordinal=i, packet=records[prefix+str(i)+'.json'],
                 trace=records[prefix+str(i)+'.csv']) for i in range(1, count+1)]
