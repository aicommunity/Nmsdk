"""Bind main axone inputs to closed native evidence; never run a model."""
from __future__ import annotations
import argparse
from contextlib import redirect_stdout
from copy import deepcopy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import socket
import subprocess
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from main_execution_budget import resource_limits
from main_capacity import DiskCapacity, record

BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
INPUTS = BASE+'/P4/main-matrix-inputs-v1/manifest.json'
PROTOTYPES = BASE+'/P4/main-axone-training-source-v1'
CONFIGS = BASE+'/P4/main-axone-training-v3'
INDEX = BASE+'/P4/main-axone-training-index.json'
PROTOCOL = BASE+'/protocols/P4-main-axone-training-v3.json'
ARCHIVE = '7d37d9df-beda-4bdd-9cc2-7068e364f154'
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
ANALYSES = ('foundation-full-6d672d96-01-integration-analysis-01',
    'passive-transfer-full-9db86b41-01-analysis-01',
    'common-conditions-full-89d084b1-01-kernel-analysis-01')
CANONICAL = 'canonical-pilot-full-379222ec-01'
CANONICAL_MANIFEST = 'e12032f69ae1e2f8a599e0691344b63d16ca91bb4ad9fcaee5f4d9850234ee02'


def need(value, reason):
    if not value:
        raise ValueError(reason)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def read(path):
    return json.loads(Path(path).read_bytes())


def verified_pointer(seal, data, path, role):
    path = Path(path).resolve(strict=True)
    need(path.is_relative_to(data/'Seals'), 'main_binding_pointer_outside_seals')
    with redirect_stdout(io.StringIO()):
        seal.verify(SimpleNamespace(data_root=data, archive_id=ARCHIVE, verify_pointer=path,
            maximum_bytes=64*1024**3, maximum_files=1000000))
    pointer = read(path)
    need(pointer['status']['role'] == role, 'main_binding_pointer_role')
    return pointer


def git(repo, *args):
    return subprocess.check_output([GIT, '-C', str(repo), *args]).decode().strip()


def declaration_admission(source, objects, root_commit, data, pointer_path, seal):
    pointer = read(pointer_path)
    need(pointer['kind'] == 'axone_server15_archive_pointer' and pointer['archive_id'] == ARCHIVE and
         pointer['attempt_relative'].startswith('NativeChecks/main-axone-admission-full-') and
         pointer['status']['role'] == 'native' and pointer['status']['native_checks_passed'] is True,
         'main_binding_wrong_declaration_admission')
    folder = data/pointer['attempt_relative']
    declared, terminal = read(folder/'source-protocol.json'), read(folder/'result.json')
    expected = read(source/BASE/'protocols/P4-main-axone-admission-v1.json')['expected_test_ids']
    need(declared['kind'] == 'axone_main_training_admission_contract' and
         declared['protocol_id'] in ('P4-main-axone-admission-v4', 'P4-main-axone-admission-v5','P4-main-axone-admission-v6','P4-main-axone-admission-v7') and declared['expected_test_ids'] == expected and
         len(expected) == 9 and terminal['native_checks_passed'] is True and terminal['expected_cases'] == 9 and
         terminal['selected_test_id'] is None, 'main_binding_requires_full_nine_case_admission')
    pointer = verified_pointer(seal, data, pointer_path, 'native')
    need(pointer['status']['process_closure'] == 'bound_windows_job_closed', 'main_binding_native_closure')
    compared = []
    for item in declared['source_records']:
        name = item['workspace_path']
        if not (name.endswith(('.cpp', '.h', '.inc')) or name.endswith('CMakeLists.txt')):
            continue
        raw = (source/name).read_bytes().replace(b'\r\n', b'\n')
        need(len(raw) == item['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest() == item['canonical_lf_sha256'],
             'main_binding_admitted_cpp_changed:'+name)
        compared.append(name)
    need('Tests/Integration/Support/AxoneMainTrainingPlan.h' in compared and
         'Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp' in compared, 'main_binding_cpp_admission_scope')
    runtime = read(folder/'runtime.json'); trees = {}
    for module in ('Libraries/Nmsdk-PulseLib', 'Rdk'):
        previous = runtime['source_closure'][module]['head']
        current = git(objects, 'ls-tree', root_commit, module).split()[2]
        previous_tree, current_tree = (git(objects/module, 'rev-parse', head+'^{tree}') for head in (previous, current))
        need(previous_tree == current_tree, 'main_binding_admitted_library_tree_changed:'+module)
        trees[module] = current_tree
    return pointer, {'compiled_cpp_records_compared': compared, 'production_library_trees': trees,
                     'scope': 'declaration_admission_not_model_training'}


def cost_basis(seal, data):
    path = data/'Seals'/CANONICAL/'pointer.archive.json'
    pointer = verified_pointer(seal, data, path, 'native')
    need(pointer['manifest']['sha256'] == CANONICAL_MANIFEST and pointer['status']['native_checks_passed'] is True,
         'main_resource_unaccepted_canonical_basis')
    folder = data/pointer['attempt_relative']
    process = read(folder/'native-gate/process/result.json')
    limits = read(folder/'native-gate/process/limits-after.json')
    study = read(folder/'native-gate/native/AxoneCanonicalStudy/span25_c25pf_ns_b128/study.json')
    need(process['execution'] == 'completed' and process['validity'] == 'valid' and process['all_processes_closed'] is True and
         study['complete'] is True and len(study['index']) == 331 and len({r['id'] for r in study['index']}) == 331,
         'main_resource_canonical_basis_incomplete')
    return {'native_manifest_sha256': CANONICAL_MANIFEST, 'complete_windows': 331,
        'whole_process_wall_seconds': process['wall_seconds'], 'peak_job_memory_bytes': limits['peak_job_memory_bytes'],
        'total_bytes': pointer['total_bytes'], 'whole_process_includes_engineering_and_io_overhead': True,
        'current_condition_per_window_latency_measured': False, 'basis_capacity_f': 25e-12,
        'basis_amplitude_relative_tolerance': .01, 'main_amplitude_absolute_tolerance': 1e-5}


def bind(source, objects, root_commit, data, admission_path, capacity_directory, output, *, ten_workers=False, ten_control_pointer=None):
    need(socket.gethostname().upper() == 'AQUA3060' and re.fullmatch('[0-9a-f]{40}', root_commit), 'main_binding_server15_source')
    need(not output.exists(), 'main_binding_new_output_namespace')
    seal = load('main_binding_archive_adapter', source/SCRIPTS/'Seal-Server15Attempt.py')
    data, marker, _ = seal.root_identity(data, ARCHIVE)
    admitted, admission_evidence = declaration_admission(source, objects, root_commit, data, admission_path, seal)
    prerequisites = {}
    for name in ANALYSES:
        path = data/'Seals'/name/'pointer.archive.json'
        need(path.exists(), 'main_binding_analysis_not_closed:'+name)
        pointer = verified_pointer(seal, data, path, 'analysis')
        need(pointer['status']['analysis_complete'] is True, 'main_binding_analysis_failed:'+name)
        prerequisites[name] = {'archive_relative': path.relative_to(data).as_posix(), **record(path)}
    basis = cost_basis(seal, data)
    group_admission = None
    if ten_workers:
        from Scripts.StructTrain.AxoneTimeLearner import main_group_admission as group
        group_admission = group.verify_control(data, source, root_commit, seal,
            ten_control_pointer if ten_control_pointer is not None else data/'Seals'/group.TEN_ANALYSIS/'pointer.archive.json')
    need(ten_workers or ten_control_pointer is None,'main_binding_control_requires_ten_workers')
    pool = DiskCapacity(capacity_directory)
    need(pool.capability['storage_id'] == ARCHIVE and pool.capability['volume_serial'] == marker['volume_serial'] and
         Path(pool.capability['disk_root']).resolve(strict=True) == data, 'main_binding_capacity_volume')
    audit = load('main_binding_input_audit', source/SCRIPTS/'audit_main_matrix_inputs.py')
    need(audit.audit(source, source)['conditions_verified'] == 780, 'main_binding_input_scope')
    selected = [r for r in read(source/INPUTS)['cases'] if read(source/r['workspace_path'])['method'] == 'axone']
    need(len(selected) == 260, 'main_binding_axone_scope')
    output.mkdir(parents=True)

    def write(name, value):
        raw = (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode()
        need(len(raw) <= 1024**2, 'main_binding_source_file_size')
        path = output/name; path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
        return {'workspace_path': name, 'canonical_lf_bytes': len(raw), 'canonical_lf_sha256': hashlib.sha256(raw).hexdigest()}

    def external(name, path):
        return {'name': name, 'path': str(path), **record(path)}

    configurations = {}; ids = []
    for item in selected:
        original = read(source/item['workspace_path']); case_id = original['id']
        value = deepcopy(read(source/PROTOTYPES/(case_id+'.json')))
        need(value['source_condition_record'] == item and value['runtime_execution_allowed'] is False,
             'main_binding_prototype_changed')
        value.update(kind='axone_main_training_configuration', runtime_execution_allowed=True,
            status='declared_before_scientific_execution', binding_version=2, binding_source_commit=root_commit,
            execution_limits=resource_limits(original['training']['maximum_actual_presentations'], basis),
            resource_forecast_basis=basis, prerequisite_analysis_pointers=prerequisites,
            capacity_policy={'registry_directory': str(pool.directory), 'capability_record': record(pool.directory/'capability.json'),
                             'pool_id': pool.capability['pool_id'], 'capacity_bytes': pool.capability['capacity_bytes']})
        if ten_workers:value = group.apply_resource_profile(value, group_admission)
        archive_path = data/value['receiver_reference']['archive_relative']
        need(record(archive_path)['sha256'] == value['receiver_reference']['archive_sha256'], 'main_binding_receiver_archive_changed')
        files = [external('archive_marker', data/'archive.root.json'), external('declaration_admission', admission_path),
            external('receiver_archive', archive_path)]
        files += [external('required_analysis_'+str(i), data/r['archive_relative']) for i, r in enumerate(prerequisites.values())]
        need(len(files) == 6, 'main_binding_external_input_count')
        if ten_workers:files.append(external('main_group_control_admission_pointer', Path(group_admission['control_pointer']['path'])))
        value['external_data_inputs'] = files
        configurations[case_id] = write(CONFIGS+'/'+case_id+'.json', value); ids.append(case_id)
    write(INDEX, {'kind': 'axone_main_training_index', 'schema_version': 1, 'protocol_id': 'P4-main-axone-training-v3',
        'runtime_execution_allowed': True, 'configurations': configurations,
        'declaration_native_gate_pointer': {'archive_relative': admission_path.relative_to(data).as_posix(), **record(admission_path)},
        'models_executed': False})
    old = read(source/BASE/'protocols/P4-main-axone-training-source-v1.json')
    names = {r['workspace_path'] for r in old['source_records']}
    names.add('Tests/Integration/Support/AxoneMainPlanPrimitives.h')
    names.update(r['workspace_path'] for r in configurations.values())
    names.update(SCRIPTS+n for n in ('main_execution_budget.py', 'main_capacity.py', 'bind_main_axone_training.py',
                                   'run_main_axone_canonical_case.py','run_main_axone_case.py','main_canonical_phase.py',
                                   'main_evaluation_lineage.py','main_training_audit.py','main_recovered_training.py',
                                   'main_analysis_storage.py','native_input_bundle.py',
                                   'main_group_admission.py','native_group_admission.py','windows_group_reservation.py',
                                   'run_main_native_group.py','main_native_group_state.py','run_main_group_batch.py',
                                   'windows_group_coordinator.py',
                                   'main_group_matrix_publication.py','Validate-Server15MainGroupMatrix.ps1',
                                   'Launch-Server15MainGroupMatrix.ps1',
                                   'main_training_claim.py','run_main_matrix_case.py','run_main_matrix_batch.py','windows_owned_worker.py',
                                   'Analyze-Server15MainTraining.py','Analyze-Server15CanonicalStudy.py',
                                   'Prepare-Server15MainTrainingAudit.py'))
    records = []
    for name in sorted(names):
        path = output/name if (output/name).exists() else source/name
        raw = path.read_bytes().replace(b'\r\n', b'\n')
        records.append({'workspace_path': name, 'canonical_lf_bytes': len(raw), 'canonical_lf_sha256': hashlib.sha256(raw).hexdigest()})
    write(PROTOCOL, {'kind': 'axone_main_training_contract', 'schema_version': 1,
        'protocol_id': 'P4-main-axone-training-v3', 'runtime_execution_allowed': True,
        'test_target': 'Test_PulseLib_StorageComponents', 'source_records': records,
        'expected_test_ids': ['P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/'+case_id for case_id in ids],
        'admission_evidence': admission_evidence, 'resource_forecast_basis': basis,
        'one_guarded_condition_per_process_required': True, 'canonical_before_heterogeneous': True,
        'canonical_phase_expected_cases':60,'heterogeneous_expected_cases':200,
        'canonical_phase_analysis_kind':'axone_main_canonical_phase_analysis',
        'models_executed_by_binder': False, 'scientific_result': None, 'full_matrix_complete': False})
    return {'conditions_bound': 260, 'generated_files': 262, 'models_executed': False,
            'native_admission_manifest_sha256': admitted['manifest']['sha256'], 'resource_forecast_basis': basis}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('source-root', 'objects-root', 'data-root', 'admission-pointer', 'capacity-directory', 'output-root'):
        p.add_argument('--'+name, required=True, type=Path)
    p.add_argument('--root-commit', required=True)
    p.add_argument('--ten-workers', action='store_true', help='Require actual ten-worker parity; publish explicit 1 GiB P4 configurations.')
    p.add_argument('--ten-control-pointer',type=Path,help='Exact completed control for the current compiled profile; fully reverified.')
    a = p.parse_args()
    sys.path.insert(0,str(a.source_root.resolve()))
    print(json.dumps(bind(a.source_root.resolve(), a.objects_root.resolve(), a.root_commit, a.data_root.resolve(),
        a.admission_pointer.resolve(), a.capacity_directory.resolve(), a.output_root.resolve(),ten_workers=a.ten_workers,
        ten_control_pointer=a.ten_control_pointer)))


if __name__ == '__main__':
    main()
