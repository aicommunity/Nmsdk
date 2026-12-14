"""Bounded exact-byte input packages; no execution or scientific authority."""
from __future__ import annotations

import base64
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path

from ..TimeLearner.collector_provenance import _frozen, _json
from ..TimeLearner.native_gate_inputs import valid_windows_declarations

MAXIMUM_MEMBERS = 32
MAXIMUM_SOURCE_BYTES = 32*1024**2
MAXIMUM_BUNDLE_BYTES = 64*1024**2
KIND = 'axone_native_exact_input_bundle'


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


def validate_rows(rows):
    need(type(rows) is list and 1 <= len(rows) <= MAXIMUM_MEMBERS and
         all(valid_windows_declarations([r]) for r in rows), 'input_bundle_declarations')
    need(len({r['name'].casefold() for r in rows}) == len(rows) and
         len({os.path.normcase(r['path']) for r in rows}) == len(rows), 'input_bundle_duplicate_member')
    need(sum(r['bytes'] for r in rows) <= MAXIMUM_SOURCE_BYTES, 'input_bundle_source_size_budget')


def private(path, *, exists=True):
    path = Path(path).absolute()
    need(not any(p.is_symlink() or p.is_junction() for p in (path, *path.parents)),
         'input_bundle_reparse_path')
    need(path.resolve(strict=exists) == path, 'input_bundle_noncanonical_path')
    return path


def checked_source(row):
    raw, rec = _frozen(private(row['path']), MAXIMUM_SOURCE_BYTES)
    need(rec['bytes'] == row['bytes'] and rec['sha256'] == row['sha256'], 'input_bundle_source_changed')
    return raw


def create(rows, destination):
    validate_rows(rows)
    destination = private(destination, exists=False)
    need(destination.parent.is_dir() and not destination.exists(), 'input_bundle_fresh_destination')
    need(all(destination != Path(r['path']) for r in rows), 'input_bundle_destination_is_source')
    value = {'kind': KIND, 'schema_version': 1, 'members': [
        {'declaration': deepcopy(row), 'base64': base64.b64encode(checked_source(row)).decode('ascii')}
        for row in rows], 'native_execution_attested': False, 'scientific_verdict': None}
    raw = (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode()
    need(len(raw) <= MAXIMUM_BUNDLE_BYTES, 'input_bundle_encoded_size_budget')
    with destination.open('xb') as stream:
        stream.write(raw)
    # Check every original again after the full capture, including early members.
    verify(destination, expected_rows=rows)
    return {'name': 'exact_input_bundle', 'path': str(destination), 'bytes': len(raw),
            'sha256': hashlib.sha256(raw).hexdigest()}


def verify(path, *, expected_rows=None, verify_originals=True):
    need(type(verify_originals) is bool, 'input_bundle_verification_mode')
    raw, _ = _frozen(private(path), MAXIMUM_BUNDLE_BYTES)
    value = _json(raw)
    need(type(value) is dict and set(value) == {'kind', 'schema_version', 'members',
         'native_execution_attested', 'scientific_verdict'} and value['kind'] == KIND and
         type(value['schema_version']) is int and value['schema_version'] == 1 and
         value['native_execution_attested'] is False and value['scientific_verdict'] is None and
         type(value['members']) is list and all(type(m) is dict and set(m) == {'declaration', 'base64'}
         for m in value['members']), 'input_bundle_schema')
    rows = [m['declaration'] for m in value['members']]
    validate_rows(rows)
    need(expected_rows is None or rows == expected_rows, 'input_bundle_expected_members_changed')
    for member in value['members']:
        row = member['declaration']
        need(type(member['base64']) is str, 'input_bundle_base64_type')
        try:
            payload = base64.b64decode(member['base64'], validate=True)
        except (ValueError, UnicodeError) as error:
            raise RuntimeError('input_bundle_base64_invalid') from error
        need(base64.b64encode(payload).decode('ascii') == member['base64'] and
             len(payload) == row['bytes'] and hashlib.sha256(payload).hexdigest() == row['sha256'],
             'input_bundle_member_bytes_changed')
        if verify_originals:
            need(checked_source(row) == payload, 'input_bundle_source_changed')
    return {'kind': 'axone_native_input_bundle_verification', 'schema_version': 1,
            'members': len(rows), 'total_source_bytes': sum(r['bytes'] for r in rows),
            'packed_member_bytes_verified': True, 'original_sources_rechecked': verify_originals,
            'native_execution_attested': False, 'scientific_verdict': None}


def verify_gate(gate):
    """Recheck a retained package and its actual staged copy, without originals."""
    gate = private(gate)
    bundle = gate/'external-inputs.bundle.json'
    need(bundle.exists(), 'input_bundle_gate_package_missing')
    before = _json(_frozen(private(gate/'input-bundle-before.json'), 1024**2)[0])
    after = _json(_frozen(private(gate/'input-bundle-after.json'), 1024**2)[0])
    proof = verify(bundle, verify_originals=False)
    need(before == after == {**proof, 'original_sources_rechecked': True}, 'input_bundle_execution_checks_changed')
    spec = _json(_frozen(private(gate/'gate-specification.json'), MAXIMUM_BUNDLE_BYTES)[0])
    raw, rec = _frozen(bundle, MAXIMUM_BUNDLE_BYTES)
    declaration = {'name': 'exact_input_bundle', 'path': str(bundle), 'bytes': len(raw), 'sha256': rec['sha256']}
    need(spec.get('data_inputs') == [declaration], 'input_bundle_gate_declaration_changed')
    captured = _json(_frozen(private(gate/'native-gate/data-inputs-after.json'), MAXIMUM_BUNDLE_BYTES)[0])
    need(captured.get('source_bytes_unchanged') is True and captured.get('staged_bytes_unchanged') is True and
         captured.get('native_execution_attested') is False, 'input_bundle_gate_capture_incomplete')
    roles = captured.get('descriptor', {}).get('roles')
    need(type(roles) is dict and set(roles) == {'input0'}, 'input_bundle_gate_role_inventory')
    role = roles['input0']
    need(role['source_path'] == str(bundle) and role['staged_name'] == 'exact_input_bundle' and
         role['bytes'] == rec['bytes'] and role['sha256'] == rec['sha256'], 'input_bundle_gate_role_changed')
    staged = private(gate/'native-gate/native-inputs/exact_input_bundle')
    need(_frozen(staged, MAXIMUM_BUNDLE_BYTES)[0] == raw, 'input_bundle_gate_staged_bytes_changed')
    return {**proof, 'execution_input_checks_equal': True, 'staged_copy_equal': True}
