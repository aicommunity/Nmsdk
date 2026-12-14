"""Declare native adapter inputs; no build, model, or runnable binding is made."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import socket
import sys

BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
INPUT_MANIFEST = BASE+'/P4/main-matrix-inputs-v1/manifest.json'
CONFIGS = BASE+'/P4/main-axone-training-source-v1'
INDEX = BASE+'/P4/main-axone-training-index.json'
ADMISSION = BASE+'/protocols/P4-main-axone-admission-v1.json'
TRAINING = BASE+'/protocols/P4-main-axone-training-source-v1.json'
NATIVE_ID = 'common-conditions-full-89d084b1-01'
NATIVE_MANIFEST = '3415e8d02df139c712c18cb7960ac1956aec7835d079dd96d6bd1abbe27937bd'
PREREQUISITES = (
    'foundation-full-6d672d96-01-integration-analysis-01',
    'dendritic-policy-full-8bc08af9-01-analysis-01',
    'passive-transfer-full-9db86b41-01-analysis-01',
    'common-conditions-full-89d084b1-01-kernel-analysis-01',
)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def source_paths(root):
    manifest = json.loads((root/INPUT_MANIFEST).read_bytes())
    names = [INPUT_MANIFEST, BASE+'/P6/canonical-pilot-v1/span25_c25pf_ns_b128.json',
        'Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp',
        'Tests/Integration/Support/AxoneMainTrainingPlan.h', 'Tests/Integration/Support/AxoneStudyArtifacts.h',
        'Tests/Integration/Support/AxoneTrainingLineage.h',
        'Tests/Integration/Libraries/CMakeLists.txt', 'Docs/StructTrain/AxoneTimeLearner/MainAxoneTrainingProtocol.ru.md',
        'Docs/StructTrain/AxoneTimeLearner/MainAxoneAdmissionExecution.ru.md']
    names += [r['workspace_path'] for r in manifest['cases']+manifest['corpora']+manifest['source_dependencies']]
    names += [SCRIPTS+n for n in ('generate_main_axone_training_source.py', 'Prepare-Server15MainAxoneAdapter.py',
        'audit_main_matrix_inputs.py', 'Run-Server15NativeGate.py', 'Seal-Server15Attempt.py',
        'Analyze-Server15NativeProbeCost.py', 'Validate-Server15MainAxoneAdmission.ps1',
        'Prefetch-Server15MainInputBlobs.py')]
    pulse = 'Libraries/Nmsdk-PulseLib/Core/'
    names += [pulse+n for n in ('NNeuronAxoneTimeLearner.cpp', 'NNeuronAxoneTimeLearner.h',
        'NAxoneTreeChain.cpp', 'NAxoneTreeChain.h', 'NDatasetMatrix.cpp', 'NPulseGenerator.cpp')]
    names.append(pulse+'TimeLearner/AxoneNetworkArchive.h')
    names.append(pulse+'TimeLearner/AxoneArchiveLineage.h')
    for stem in ('AxoneManagedTraining', 'AxoneNativeModelBuilder', 'AxoneNativeProbe', 'ModelArchive',
                 'AxoneReceiverEdit', 'NativeModelBuilder', 'NativeModelEditor', 'ModelIdentity', 'ProbeEvidenceJson'):
        names += [pulse+'TimeLearner/'+stem+suffix for suffix in ('.cpp', '.h')]
    # The preparer materializes this complete package from Git before calling
    # source_paths; a partial rglob must never omit runtime dependencies.
    names += [p.relative_to(root).as_posix() for p in sorted((root/'Scripts/StructTrain/TimeLearner').rglob('*.py'))]
    return sorted(set(names))


def generate(root, output, data):
    assert socket.gethostname().upper() == 'AQUA3060' and not output.exists()
    output.mkdir(parents=True)
    audit = load('main_input_audit', root/SCRIPTS/'audit_main_matrix_inputs.py')
    checked = audit.audit(root, root); assert checked['conditions_verified'] == 780
    seal = load('main_source_archive_reader', root/SCRIPTS/'Seal-Server15Attempt.py')
    data, marker, marker_record = seal.root_identity(data, '7d37d9df-beda-4bdd-9cc2-7068e364f154')
    pointer = json.loads((data/'Seals'/NATIVE_ID/'pointer.archive.json').read_bytes())
    manifest_path = data/'Seals'/NATIVE_ID/'manifest.json'
    assert pointer['manifest'] == seal.record(manifest_path) and pointer['manifest']['sha256'] == NATIVE_MANIFEST
    native_manifest = json.loads(manifest_path.read_bytes())
    assert pointer['status']['native_checks_passed'] is True and native_manifest['marker'] == marker_record
    assert pointer['attempt_relative'] == native_manifest['attempt_relative'] == 'NativeChecks/'+NATIVE_ID

    def member(relative):
        path = seal.private(data/pointer['attempt_relative']/relative)
        assert path.is_relative_to(data/pointer['attempt_relative'])
        assert seal.record(path) == native_manifest['files'][relative]
        return path.read_bytes()

    references = {}
    for capacity, suffix, tolerance in ((1e-9, 'c1000pf', .001223388540446074), (25e-12, 'c25pf', .0001)):
        folder = 'native-gate/native/AxoneReceiverKernel/independent_'+suffix+'/'
        report_raw, archive_raw = member(folder+'kernel.json'), member(folder+'receiver-archive.json')
        report = json.loads(report_raw)
        assert report['receiver_capacity_f'] == capacity and report['branch'] is False and report['somas'] == 4
        assert report['receiver_archive_sha256'] == hashlib.sha256(archive_raw).hexdigest()
        assert report['soma_features'][0]['suggested_sync_tolerance_s'] == tolerance
        references[capacity] = {'capacity_f': capacity, 'neuron_class': report['receiver_neuron_class'],
            'synchronization_tolerance_s': tolerance,
            'archive_relative': 'NativeChecks/'+NATIVE_ID+'/'+folder+'receiver-archive.json',
            'archive_sha256': hashlib.sha256(archive_raw).hexdigest(),
            'source_native_manifest_sha256': NATIVE_MANIFEST,
            'source_kernel_report_sha256': hashlib.sha256(report_raw).hexdigest()}

    def record(name, raw):
        return {'workspace_path': name, 'canonical_lf_bytes': len(raw),
                'canonical_lf_sha256': hashlib.sha256(raw).hexdigest()}

    def write(name, value):
        raw = (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode()
        assert len(raw) <= 1024**2
        path = output/name; path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
        return record(name, raw)

    manifest = json.loads((root/INPUT_MANIFEST).read_bytes()); configurations = {}
    input_cases = []
    for input_record in manifest['cases']:
        condition = audit.record_value(root, input_record)
        if condition['method'] != 'axone':
            continue
        ns = condition['normalization'] == 'ns'; case_id = condition['id']
        value = {'kind': 'axone_main_training_source_configuration', 'schema_version': 1,
            'id': case_id, 'runtime_execution_allowed': False,
            'status': 'source_prepared_not_compiled_or_bound', 'controller_version': 2,
            'source_condition_record': input_record,
            'source_input_fingerprint_sha256': condition['input_fingerprint_sha256'],
            'corpus_record': condition['corpus_record'], 'frequency_hz': 20000, 'end_tick': 30000,
            'data_root': str(data), 'archive_id': marker['archive_id'],
            'receiver_reference': references[condition['receiver_capacity_f']],
            'limits': {'maximum_presentations': condition['training']['maximum_actual_presentations'],
                'maximum_delay_ticks': 12575, 'maximum_synapses': 128 if ns else 1,
                'minimum_resistance_ohm': 86e6 if ns else 8.6e6, 'maximum_resistance_ohm': 86e6 if ns else 860e6},
            'execution_limits': None,
            'prerequisite_analysis_pointers': {name: {'archive_relative': 'Seals/'+name+'/pointer.archive.json',
                'sha256': None} for name in PREREQUISITES},
            'declaration_native_admission_required': True,
            'phase': 'training_export_cold_graph_readback', 'calibration_and_test_executed': False,
            'counter_rule': 'actual_on_first_source_front; requested_and_completed_separate',
            'scientific_result': None, 'models_executed': False}
        configurations[case_id] = write(CONFIGS+'/'+case_id+'.json', value)
        input_cases.append(case_id)
    assert len(configurations) == 260
    write(INDEX, {'kind': 'axone_main_training_index', 'schema_version': 1,
        'protocol_id': 'P4-main-axone-training-source-v1', 'runtime_execution_allowed': False,
        'configurations': configurations, 'declaration_native_gate_pointer': None,
        'models_executed': False})
    cpp = (root/'Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp').read_text(encoding='utf-8')
    names = re.findall(r'TEST\(P4MainPlan,\s*(\w+)\)', cpp)
    assert len(names) == len(set(names)) == 9
    assert 'INSTANTIATE_TEST_SUITE_P(P4Main,AxoneMainStudy,' in cpp
    records = []
    for name in source_paths(root)+[INDEX]+[r['workspace_path'] for r in configurations.values()]:
        path = output/name if (output/name).exists() else root/name
        records.append(record(name, path.read_bytes().replace(b'\r\n', b'\n')))
    common = {'schema_version': 1, 'test_target': 'Test_PulseLib_StorageComponents', 'source_records': records,
        'models_executed_by_generator': False, 'source_only_configurations': 260,
        'scientific_result': None, 'full_matrix_complete': False}
    admission = dict(common, kind='axone_main_training_admission_contract', protocol_id='P4-main-axone-admission-v1',
        runtime_execution_allowed=True, scope='declaration_decoder_only_no_model_calculation',
        expected_test_ids=['P4MainPlan.'+name for name in names],
        maximum_wall_seconds=900, maximum_memory_bytes=2*1024**3, maximum_expected_primary_bytes=64*1024**2)
    training = dict(common, kind='axone_main_training_contract', protocol_id='P4-main-axone-training-source-v1',
        runtime_execution_allowed=False, scope='unbound_training_adapter_source',
        expected_test_ids=['P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/'+name for name in input_cases],
        full_evaluation_executed=False, execution_limits_bound=False)
    write(ADMISSION, admission); write(TRAINING, training)
    return {'declared_training_conditions': 260, 'declared_cpp_admission_cases': 9,
        'generated_files': 263, 'source_records_per_contract': len(records),
        'native_models_executed': False, 'native_build_started': False, 'runtime_training_allowed': False,
        'selected_receiver_metadata_verified_against_native_manifest': NATIVE_MANIFEST}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-root', required=True, type=Path); p.add_argument('--output-root', required=True, type=Path)
    p.add_argument('--data-root', required=True, type=Path); a = p.parse_args()
    print(json.dumps(generate(a.source_root.resolve(), a.output_root.resolve(), a.data_root.resolve())))


if __name__ == '__main__':
    main()
