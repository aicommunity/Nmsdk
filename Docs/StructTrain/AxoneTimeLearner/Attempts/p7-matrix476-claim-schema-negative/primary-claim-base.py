"""Permanent P7 dispatch claims; source/resource metadata never permits replay.

Identity validation is not parent admission. Callers must first verify the
sealed P6 parent and complete declaration with robustness_native_contract.
"""
import hashlib
import json
import os
from pathlib import Path
import re

REGISTRY = Path(r'C:\Projects\nmsdk-axone-control\p7-primary-dispatch-v1')


def need(value, reason):
    if not value:
        raise ValueError('P7_claim_'+reason)


def sha256(value):
    need(type(value) is str and re.fullmatch('[0-9a-f]{64}', value), 'digest')
    return value


def identity(condition, binding):
    from robustness_runtime_projection import original_condition
    science = original_condition(condition)
    need(set(science) == {'kind', 'schema_version', 'runtime_execution_allowed', 'id', 'model_id',
         'batch_id', 'data_root', 'parent_binding_record', 'corpus_record', 'plan_record',
         'batch_source_record', 'group_indices', 'samples', 'root_windows'} and
         science['kind'] == 'axone_robustness_window_batch_configuration' and
         type(science['schema_version']) is int and science['schema_version'] == 1 and
         science['runtime_execution_allowed'] is True and
         science['data_root'] == r'E:\Nmsdk-AxoneTimeLearner-Data', 'condition_schema')
    need(type(science['id']) is str and re.fullmatch('[A-Za-z0-9_]{1,160}', science['id']) and
         type(science['batch_id']) is str and re.fullmatch('batch[0-9]{3}', science['batch_id']) and
         int(science['batch_id'][5:]) < 54 and
         science['id'] == science['model_id']+'__'+science['batch_id'], 'condition_id')
    retained = type(binding.get('schema_version')) is int and binding['schema_version'] == 2 and binding.get('evidence_kind') == 'retained_main_composite'
    postcal = type(binding.get('schema_version')) is int and binding['schema_version'] == 3 and binding.get('evidence_kind') == 'retained_postcal_partial'
    need(binding.get('kind') == 'axone_robustness_frozen_parent_binding' and
         type(binding.get('schema_version')) is int and (binding['schema_version'] == 1 or retained or postcal) and
         binding.get('model_id') == science['model_id'] and binding.get('source_family') in ('P4', 'P5') and
         type(binding.get('span_ms')) is int and binding['span_ms'] in (25, 50, 100, 200, 480) and
         type(binding.get('classifier_accepted_before_test')) is bool, 'parent_identity')
    if retained:
        from retained_p7_parent import shape
        shape(binding)
    if postcal:
        from retained_postcal_p7_parent import shape
        shape(binding)
    indices = science['group_indices']
    need(type(indices) is list and indices and all(type(i) is int and i >= 0 for i in indices) and
         len(set(indices)) == len(indices) and all(type(science[k]) is int and science[k] > 0
         for k in ('samples', 'root_windows')), 'batch_inventory')
    # Pointer paths and an analysis-only reseal are not a different model.
    science.pop('parent_binding_record')
    for key in ('corpus_record', 'plan_record', 'batch_source_record'):
        ref = science[key]
        need(type(ref.get('bytes')) is int and ref['bytes'] > 0, 'input_size')
        science[key] = {'bytes': ref['bytes'], 'sha256': sha256(ref['sha256'])}
    parent = {key: binding[key] for key in ('model_id', 'source_family', 'span_ms',
                                           'classifier_accepted_before_test')}
    # A captured continuation is new evidence for the same frozen original
    # model; it does not create another scientific task or release a claim.
    parent_native = binding['retained_parent_evidence']['pointers']['original_native_pointer'] if retained else binding['evaluation_native_pointer']
    parent['P6_native_manifest_sha256'] = sha256(parent_native['manifest_sha256'])
    for key in ('evaluation_archive', 'pre_test_lock'):
        ref = binding[key]
        need(type(ref.get('raw_bytes')) is int and ref['raw_bytes'] > 0, 'parent_state_size')
        parent[key] = {'raw_bytes': ref['raw_bytes'], 'raw_sha256': sha256(ref['raw_sha256'])}
    value = {'protocol_id': 'P7-robustness-window-batches-v1', 'condition': science, 'frozen_parent': parent}
    raw = json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest(), value


def dispatch(root, attempt):
    need(type(root) is str and re.fullmatch('[0-9a-f]{40}', root) and type(attempt) is str and
         re.fullmatch('[a-z][a-z0-9-]{1,95}', attempt), 'dispatch_identity')


def registry(directory):
    directory = Path(directory).absolute()
    for path in (directory, *directory.parents):
        need(not path.is_symlink() and not path.is_junction(), 'registry_reparse')
    need(directory.is_dir(), 'registry_missing')
    return directory.resolve(strict=True)


def acquire(directory, condition, binding, root, attempt):
    key, value = identity(condition, binding)
    dispatch(root, attempt)
    path = registry(directory)/key
    try:
        path.mkdir()
    except FileExistsError as error:
        raise ValueError('P7_primary_already_claimed_no_retry') from error
    # A partial claim remains claimed, even when writing or the owner fails.
    row = {'kind': 'axone_robustness_primary_claim', 'schema_version': 1, 'claim_key': key,
           'primary_identity': value, 'root_commit_at_dispatch': root, 'attempt_id': attempt,
           'owner_pid_at_claim': os.getpid(), 'expiry_releases_claim': False,
           'metadata_change_releases_claim': False}
    with (path/'claim.json').open('xb') as stream:
        stream.write((json.dumps(row, indent=2, allow_nan=False)+'\n').encode())
        stream.flush()
        os.fsync(stream.fileno())
    return path/'claim.json'


def existing(directory, condition, binding, root, attempt):
    key, _ = identity(condition, binding)
    folder = registry(directory)/key
    for path in (folder, folder/'claim.json'):
        need(not path.is_symlink() and not path.is_junction(), 'registry_reparse')
    path = folder/'claim.json'
    row = json.loads(path.read_bytes())
    validate(row, condition, binding, root, attempt)
    return path


def validate(row, condition, binding, root, attempt):
    key, value = identity(condition, binding)
    dispatch(root, attempt)
    need(row.get('kind') == 'axone_robustness_primary_claim' and type(row.get('schema_version')) is int and
         row['schema_version'] == 1 and row.get('claim_key') == key and row.get('primary_identity') == value and
         row.get('root_commit_at_dispatch') == root and row.get('attempt_id') == attempt and
         type(row.get('owner_pid_at_claim')) is int and row['owner_pid_at_claim'] > 0 and
         row.get('expiry_releases_claim') is False and row.get('metadata_change_releases_claim') is False,
         'changed_or_different_attempt')
    return row


def from_source(source, condition):
    from main_evaluation_lineage import member, read
    return read(member(source, condition['parent_binding_record']['workspace_path']))


def archived(gate, condition, binding, root, attempt):
    """Verify the captured claim; independent reading needs no live C: registry."""
    import base64
    from Scripts.StructTrain.AxoneTimeLearner.native_input_bundle import verify_gate
    verify_gate(gate)
    bundle = json.loads((Path(gate)/'external-inputs.bundle.json').read_bytes())
    selected = [m for m in bundle['members'] if m['declaration']['name'] == 'P7_primary_claim']
    need(len(selected) == 1, 'archived_member_missing_or_duplicate')
    row = json.loads(base64.b64decode(selected[0]['base64'], validate=True))
    validate(row, condition, binding, root, attempt)
    return {'claim_key': row['claim_key'], 'root_commit_at_dispatch': root, 'attempt_id': attempt,
            'retained_input_bundle_verified': True, 'live_registry_required_for_readback': False}
