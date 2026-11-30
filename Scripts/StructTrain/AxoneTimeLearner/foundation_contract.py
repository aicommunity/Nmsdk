"""Strict analytical views of the single, unsplit foundation native gate."""
from __future__ import annotations
import copy
import hashlib
import json
from pathlib import Path

PROTOCOL_ID = 'P2-P8-foundation-integration-v2'
KIND = 'axone_foundation_integration_contract'
SCOPES = {
    'source_binding': ('P2-P8-source-binding-integration-v7', 107),
    'passive_transfer': ('P3-passive-transfer-v5', 36),
}


def require(value, reason):
    if not value:
        raise RuntimeError(reason)


def scope_contract(envelope, role, source: Path):
    require(envelope.get('kind') == KIND and envelope.get('schema_version') == 1
            and envelope.get('protocol_id') == PROTOCOL_ID, 'foundation_envelope_changed')
    require(set(envelope['scope_contracts']) == set(SCOPES), 'foundation_scope_inventory')
    all_ids = []
    selected = None
    for name, (baseline_id, count) in SCOPES.items():
        record = envelope['scope_contracts'][name]
        path = (source / record['baseline_workspace_path']).resolve(strict=True)
        require(path.is_relative_to(source.resolve()), 'foundation_baseline_outside_sdk')
        raw = path.read_bytes().replace(b'\r\n', b'\n')
        require(hashlib.sha256(raw).hexdigest() == record['baseline_canonical_lf_sha256'],
                'foundation_baseline_protocol_changed')
        original = json.loads(raw)
        require(original['protocol_id'] == baseline_id and len(original['expected_test_ids']) == count,
                'foundation_baseline_identity_changed')
        derived = {key: copy.deepcopy(value) for key, value in original.items()
                   if key not in ('source_records', 'protocol_id')}
        derived['protocol_id'] = PROTOCOL_ID + '/' + name
        derived['baseline_protocol_id'] = baseline_id
        require(record['contract'] == derived, 'foundation_scope_metadata_changed')
        ids = derived['expected_test_ids']
        require(len(set(ids)) == count, 'foundation_scope_duplicate_case')
        all_ids.extend(ids)
        if name == role:
            selected = copy.deepcopy(derived)
    require(len(all_ids) == len(set(all_ids)) == 143 and all_ids == envelope['expected_test_ids'],
            'foundation_native_union_changed')
    records = envelope['source_records']
    paths = [record['workspace_path'] for record in records]
    require(len(paths) == len(set(paths)), 'foundation_duplicate_source_record')
    for record in records:
        path = (source / record['workspace_path']).resolve(strict=True)
        require(path.is_relative_to(source.resolve()), 'foundation_source_outside_sdk')
        raw = path.read_bytes().replace(b'\r\n', b'\n')
        require(len(raw) == record['canonical_lf_bytes']
                and hashlib.sha256(raw).hexdigest() == record['canonical_lf_sha256'],
                'foundation_declared_source_changed')
    require(selected is not None, 'foundation_unknown_scope')
    selected['source_records'] = copy.deepcopy(records)
    return selected
