"""Declare a new 143-case source union; never rewrite historical contracts."""
from __future__ import annotations
import copy
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/'
DESTINATION = BASE + 'P2-P8-foundation-integration-v2.json'
BASELINES = {
    'source_binding': ('P2-P8-source-binding-integration-v7', 107),
    'passive_transfer': ('P3-passive-transfer-v5', 36),
}


def source_paths():
    names = []
    for identifier, _ in BASELINES.values():
        path = BASE + identifier + '.json'
        names.append(path)
        value = json.loads((ROOT/path).read_bytes())
        names.extend(record['workspace_path'] for record in value['source_records'])
    names.extend(SCRIPTS + name for name in (
        'foundation_contract.py', 'generate_foundation_integration_contract.py',
        'Analyze-Server15FoundationIntegration.py', 'Validate-Server15FoundationIntegration.ps1',
        'Prepare-Server15FoundationIntegration.py'))
    names.append('Docs/StructTrain/AxoneTimeLearner/FoundationIntegrationProtocol.ru.md')
    return list(dict.fromkeys(names))


def main():
    scopes, ids = {}, []
    for role, (identifier, count) in BASELINES.items():
        path = BASE + identifier + '.json'
        raw = (ROOT/path).read_bytes().replace(b'\r\n', b'\n')
        baseline = json.loads(raw)
        assert baseline['protocol_id'] == identifier and len(baseline['expected_test_ids']) == count
        derived = {key: copy.deepcopy(value) for key, value in baseline.items()
                   if key not in ('source_records', 'protocol_id')}
        derived['protocol_id'] = 'P2-P8-foundation-integration-v2/' + role
        derived['baseline_protocol_id'] = identifier
        scopes[role] = {'baseline_workspace_path': path,
                       'baseline_canonical_lf_sha256': hashlib.sha256(raw).hexdigest(), 'contract': derived}
        ids.extend(derived['expected_test_ids'])
    assert len(ids) == len(set(ids)) == 143
    records = []
    for name in source_paths():
        raw = (ROOT/name).read_bytes().replace(b'\r\n', b'\n')
        records.append({'workspace_path': name, 'canonical_lf_bytes': len(raw),
                        'canonical_lf_sha256': hashlib.sha256(raw).hexdigest()})
    value = {'kind': 'axone_foundation_integration_contract', 'schema_version': 1,
             'protocol_id': 'P2-P8-foundation-integration-v2', 'status': 'declared_before_model_execution',
             'previous_protocol_id': 'P2-P8-foundation-integration-v1',
             'unexecuted_previous_root': 'ad8168a2740de2affb3fecbe8b985bf4ea8655bf',
             'previous_native_smoke': {'root_commit': 'b734a9988cea93dd2d2b59c4e8b4700f60cdc19e',
                 'native_id': 'source-binding-smoke-b734a998-01', 'expected_cases': 1, 'passed_cases': 0,
                 'failure': 'The expected exclusive lease rejection and explicit handoff worked; the assertion omitted the NNeuronAxoneTimeLearner exception prefix.',
                 'full_107_started': False, 'revision': 'Match the complete existing exception string; production code unchanged.'},
             'standalone_source_repeat_required': False,
             'source_acceptance': 'All 107 cases and their independent audit are included in this single 143-case execution, without omitting or weakening a case.',
             'test_target': 'Test_PulseLib_StorageComponents', 'expected_test_ids': ids,
             'scope_contracts': scopes, 'source_records': records,
             'maximum_wall_seconds': 28800, 'maximum_memory_bytes': 4294967296,
             'maximum_expected_primary_bytes': 2*1024**3,
             'single_native_process_and_xml': True, 'subset_native_provenance_fabricated': False,
             'independent_scope_cases': {'source_binding': 107, 'passive_transfer': 36},
             'passive_reference_analysis_id': 'passive-transfer-full-9db86b41-01-analysis-01',
             'passive_reference_analysis_manifest_sha256': '78f5cf62f3a43cbcaaa2a847b5059ba6c9e246af4ed9df3e7157deb5581630a0',
             'model_execution_performed': False, 'scientific_result': None}
    spec = importlib.util.spec_from_file_location('foundation_contract_check', ROOT/SCRIPTS/'foundation_contract.py')
    helper = importlib.util.module_from_spec(spec); spec.loader.exec_module(helper)
    for role in BASELINES:
        helper.scope_contract(value, role, ROOT)
    raw = (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf-8')
    path = ROOT/DESTINATION
    if path.exists() and path.read_bytes().replace(b'\r\n', b'\n') != raw:
        raise FileExistsError('Freeze a new foundation contract version')
    path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)
    print(json.dumps({'native_cases': 143, 'source_files': len(records), 'models_executed': False}))


if __name__ == '__main__':
    main()
