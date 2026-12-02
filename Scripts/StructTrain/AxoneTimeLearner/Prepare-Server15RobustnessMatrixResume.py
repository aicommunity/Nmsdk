"""Qualify the whole P7 queue and reader-only recovery as source only; no models."""
import argparse
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import traceback

ROOT = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
DATA = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
BIN = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
PROTOCOL = 'Bin/'+BIN+'protocols/P7-matrix-resume-source-v1.json'


def need(value, reason):
    if not value:
        raise RuntimeError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def git(repo, *args, payload=None):
    p = subprocess.run([GIT, '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-C', str(repo), *args],
                       input=payload, capture_output=True, timeout=120)
    need(p.returncode == 0, p.stderr.decode(errors='replace')[-2500:])
    return p.stdout


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root-commit', required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    sys.dont_write_bytecode = True
    need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060' and
         re.fullmatch('[0-9a-f]{40}', a.root_commit), 'P7_batch_source_server_and_commit')
    out = a.output.resolve()
    need(out.parent == CONTROL and not out.exists(), 'P7_batch_source_fresh_namespace')
    out.mkdir()
    artifacts = DATA/'Reviews'/out.name
    need(not artifacts.exists(), 'P7_batch_source_fresh_artifacts')
    artifacts.mkdir()
    temporary = artifacts/'tmp'
    temporary.mkdir()
    os.environ.update(TEMP=str(temporary), TMP=str(temporary))
    result = {'kind': 'axone_robustness_engineering_pipeline_source_qualification', 'schema_version': 1,
              'root_commit': a.root_commit, 'analysis_complete': False, 'models_executed': False,
              'cpp_compiled': False, 'real_P7_native_or_P6_lineage_admitted': False,
              'producer_sha256': sha(Path(__file__).read_bytes())}
    try:
        bin_head = git(ROOT, 'ls-tree', a.root_commit, 'Bin').decode().split()[2]
        source = out/'source'
        root_names = git(ROOT, 'ls-tree', '-rz', '--name-only', a.root_commit,
            'Scripts/StructTrain/AxoneTimeLearner', 'Scripts/StructTrain/TimeLearner').decode().split('\0')
        root_names = sorted(n for n in root_names if n.endswith('.py'))
        root_names += ['Docs/StructTrain/AxoneTimeLearner/RobustnessEngineeringPipelineProtocol-20261202.ru.md',
                       'Docs/StructTrain/AxoneTimeLearner/RobustnessPrimaryClaimProtocol-20261202.ru.md',
                       'Docs/StructTrain/AxoneTimeLearner/RobustnessGroupPlanProtocol-20261202.ru.md',
                       'Docs/StructTrain/AxoneTimeLearner/RobustnessWindowControlProtocol-20261202.ru.md',
                       'Docs/StructTrain/AxoneTimeLearner/RobustnessControlControllerProtocol-20261202.ru.md',
                       'Docs/StructTrain/AxoneTimeLearner/RobustnessControlAggregateProtocol-20261202.ru.md',
                       'Docs/StructTrain/AxoneTimeLearner/RobustnessFullControlProtocol-20261202.ru.md',
                       'Docs/StructTrain/AxoneTimeLearner/RobustnessRecoveredHandoffProtocol-20261202.ru.md',
                       'Docs/StructTrain/AxoneTimeLearner/RobustnessCompletedMainHandoffProtocol-20261202.ru.md',
                       'Docs/StructTrain/AxoneTimeLearner/RobustnessScientificGroupAdmissionProtocol-20261202.ru.md',
                       'Docs/StructTrain/AxoneTimeLearner/RobustnessArchivedGroupReaderProtocol-20261203.ru.md',
                       'Docs/StructTrain/AxoneTimeLearner/RobustnessNativeGroupControllerProtocol-20261203.ru.md',
                       'Docs/StructTrain/AxoneTimeLearner/RobustnessMatrixResumeProtocol-20261203.ru.md']
        root_names += ['Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp',
                       'Tests/Integration/Support/AxoneRobustnessWindow.inc',
                       'Tests/Integration/Support/AxoneRobustnessWindowPlan.h',
                       'Tests/Integration/Support/AxoneStudyArtifacts.h']
        bin_names = git(ROOT/'Bin', 'ls-tree', '-rz', '--name-only', bin_head, BIN+'P7').decode().split('\0')
        bin_names = sorted({'Bin/'+n for n in bin_names if n} | {PROTOCOL})
        records = []
        for repo, head, names in [(ROOT, a.root_commit, root_names), (ROOT/'Bin', bin_head, bin_names)]:
            request = ''.join(head+':'+(n[4:] if repo != ROOT else n)+'\n' for n in names).encode()
            raw = git(repo, 'cat-file', '--batch', payload=request)
            offset = 0
            for name in names:
                end = raw.index(b'\n', offset)
                header = raw[offset:end].split()
                need(len(header) == 3 and header[1] == b'blob', 'P7_batch_source_missing_blob:'+name)
                size = int(header[2])
                content = raw[end+1:end+1+size]
                offset = end+size+2
                need(len(content) == size and raw[offset-1:offset] == b'\n', 'P7_batch_source_truncated')
                path = source/name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content)
                if name.endswith('.py'):
                    ast.parse(content, filename=name)
                records.append({'workspace_path': name, 'repository_commit': head, 'bytes': size, 'sha256': sha(content)})
            need(offset == len(raw), 'P7_batch_source_extra_payload')
        need((source/SCRIPTS/'Prepare-Server15RobustnessMatrixResume.py').read_bytes() == Path(__file__).read_bytes(),
             'P7_batch_source_unpublished_producer')
        protocol = json.loads((source/PROTOCOL).read_bytes())
        profile = protocol['service_profile']
        need(protocol['kind'] == 'axone_robustness_engineering_pipeline_source_protocol' and
             protocol['expected_unit_tests'] == 453 and protocol['model_execution_allowed'] is False and
             profile == {'memory_bytes': 1024**3, 'maximum_processes': 16, 'maximum_wall_seconds': 600}, 'P7_batch_source_profile')
        before = {p.relative_to(source).as_posix(): sha(p.read_bytes()) for p in source.rglob('*') if p.is_file()}
        sys.path.insert(0, str(source))
        owned = load('P7_batch_source_owned', source/SCRIPTS/'windows_owned_worker.py')
        tests = []
        for name, count in protocol['unit_test_modules'].items():
            os.environ['AXONE_READER_SOURCE_ROOT'] = str(source)
            with owned.OwnedWorker(python=sys.executable, entry=source/SCRIPTS/name, arguments=['-v'],
                    output=artifacts/(Path(name).stem+'-job'), **profile) as job:
                closed = job.wait()
            log = (artifacts/(Path(name).stem+'-job/stderr.log')).read_bytes()
            need(closed['returncode'] == 0 and closed['execution'] == 'completed' and closed['validity'] == 'valid' and
                 closed['all_processes_closed'] is True and not closed.get('descendants_terminated') and
                 ('Ran '+str(count)+' tests').encode() in log and b'\nOK\n' in log.replace(b'\r\n', b'\n') and
                 b'skipped' not in log.lower(), 'P7_batch_actual_tests_failed:'+name)
            tests.append({'module': name, 'tests': count, 'service_job': closed, 'stderr_sha256': sha(log)})
        cli = load('P7_batch_reader_real_process_component', source/SCRIPTS/'Analyze-Server15RobustnessBatch.py')
        seal = load('P7_batch_reader_archive', source/SCRIPTS/'Seal-Server15Attempt.py')
        pointer_path = DATA/protocol['real_archived_process_control']
        pointer = cli.h.verified_pointer(DATA, pointer_path, seal, True)
        process_check = cli.audit_process(cli.h.member(DATA, pointer['attempt_relative']))
        need(cli.h.verified_pointer(DATA, pointer_path, seal, True) == pointer, 'P7_batch_process_control_changed')
        process_check.update(native_manifest_sha256=pointer['manifest']['sha256'],
            engineering_process_readback_only=True, P7_or_P6_parent_admitted=False, model_executed=False)
        resource = load('P7_resource_actual_source', source/SCRIPTS/'robustness_runtime_projection.py')
        origin = resource.source_provenance(Path(r'C:\Projects\nmsdk-axone-sdks\41f4f1c4'), {
            'binding_source_root_commit': '41f4f1c4632c520791c84e19d747b8e751b0d879',
            'binding_source_bin_commit': 'c9aa9c6ff5c57c79d1604213f91855bdbf820a89'})
        guard = load('P7_engineering_real_compute_guard', source/SCRIPTS/'robustness_compute_guard.py')
        inventory = guard.process_inventory()
        active = guard.blockers(inventory)
        if active:
            try:
                guard.require_idle(inventory)
                raise RuntimeError('P7_active_model_was_incorrectly_admitted')
            except ValueError as error:
                need(str(error) == 'P7_compute_active_model_or_build', 'P7_actual_compute_refusal')
        else:
            # Absence of Native processes does not complete the P6 matrix.
            # Test that separate handoff below without artificial work.
            guard.require_idle(inventory)
        handoff = json.loads((source/('Bin/'+BIN+'P7/engineering-pipeline-source-v1/compute-predecessor.json')).read_bytes())
        completed = load('P7_completed_main_real_readback', source/SCRIPTS/'p4_completed_handoff.py')
        p4 = handoff['P4']
        p4folder, p4launch, p4state = guard.read_control(p4['control_name'], p4['root_commit'], p4['launch_sha256'])
        try:
            completed.readback(DATA, p4folder, p4launch, p4state, json.loads((p4folder/'progress.json').read_bytes()),
                               seal, guard.owned_instance(inventory, p4launch))
            raise RuntimeError('P7_unfinished_actual_P4_was_admitted')
        except ValueError as error:
            need(str(error) == 'P7_completed_P4_closed_controller_required', 'P7_actual_completed_P4_refusal')
        result['actual_unfinished_P4_refused_without_archive_or_model_execution'] = True
        try:
            guard.ready(DATA, handoff, seal)
            raise RuntimeError('P7_active_P6_handoff_was_incorrectly_admitted')
        except ValueError as error:
            need(str(error) == 'P7_compute_P6_full_matrix_not_complete', 'P7_actual_predecessor_refusal')
        compute_check = {'observed_process_count': len(inventory), 'blocking_processes': active,
                         'active_models_refused': bool(active), 'actual_model_free_interval': not active,
                         'incomplete_P6_handoff_refused': True,
                         'models_executed': False, 'P7_or_P6_parent_admitted': False}
        launch = json.loads((CONTROL/'lineage-evaluation-v5-matrix-control-02/launch.json').read_bytes())
        need(not (DATA/'Reviews/p6-frozen-matrix-recovery-owner-01/result.json').exists(),
             'P7_recovery_source_probe_requires_actual_unclosed_owner')
        try:
            guard.recovery_owner(DATA, handoff['P6'], launch)
            raise RuntimeError('P7_unclosed_recovery_owner_was_admitted')
        except FileNotFoundError as error:
            need(Path(error.filename) == DATA/'Reviews/p6-frozen-matrix-recovery-owner-01/result.json',
                 'P7_recovery_missing_owner_result_scope')
        compute_check.update(actual_recovery_startup_files_verified_against_Git=True,
            actual_missing_owner_closure_refused=True, actual_closed_recovery_owner_admitted=False)
        aggregate = load('P7_aggregate_actual_source', source/SCRIPTS/'robustness_control_aggregate.py')
        old_execution_path = DATA/protocol['real_archived_M4_execution']
        old_execution = cli.h.verified_pointer(DATA, old_execution_path, seal, False)
        need(old_execution['manifest']['sha256'] == '1cbedf19120d2bfc2ad24ae9e71a8a5fb064227092e77f680cb4a06b6bba9bbb',
             'P7_aggregate_real_old_control_manifest')
        old_report = cli.h.read(cli.h.member(DATA, old_execution['attempt_relative'])/'result.json')
        try:
            aggregate.execution_report(old_report)
            raise RuntimeError('P7_old_M4_execution_was_incorrectly_admitted')
        except ValueError as error:
            need(str(error) == 'P7_control_aggregate_real_complete_execution', 'P7_actual_old_control_scope_refusal')
        need(cli.h.verified_pointer(DATA, old_execution_path, seal, False) == old_execution, 'P7_old_execution_changed')
        try:
            aggregate.readback(DATA, old_execution_path, seal, archive_only=True)
            raise RuntimeError('P7_old_M4_was_admitted_by_complete_readback')
        except ValueError as error:
            need(str(error) == 'P7_control_aggregate_real_complete_execution', 'P7_old_M4_readback_refusal')
        scientific = load('P7_real_scientific_group_verifier', source/SCRIPTS/'robustness_group_admission.py')
        try:
            scientific.verify_control(DATA, Path(r'C:\Projects\nmsdk-axone-sdks\41f4f1c4'),
                '41f4f1c4632c520791c84e19d747b8e751b0d879', seal,
                DATA/'Seals/native-group-control-5a7068e2-analysis-01/pointer.archive.json', old_execution_path)
            raise RuntimeError('P7_old_M4_was_admitted_for_scientific_group')
        except ValueError as error:
            need(str(error) == 'P7_group_full_own_control_required', 'P7_old_M4_scientific_group_refusal')
        result['actual_old_M4_refused_by_readback_and_scientific_group_verifier'] = True
        archived = load('P7_real_archived_group_reader', source/SCRIPTS/'robustness_archived_group.py')
        try:
            archived.native_stage(DATA, old_execution_path, Path(r'C:\Projects\nmsdk-axone-sdks\41f4f1c4'),
                '41f4f1c4632c520791c84e19d747b8e751b0d879', seal)
            raise RuntimeError('P7_old_M4_was_admitted_as_scientific_native_stage')
        except ValueError as error:
            need(str(error) == 'P7_archived_group_closed_native_stage_only', 'P7_old_M4_archived_group_refusal')
        result['actual_old_M4_refused_as_archived_scientific_native_stage'] = True
        controller = load('P7_real_scientific_native_controller', source/SCRIPTS/'run_robustness_native_group.py')
        try:
            controller.preflight(argparse.Namespace(root_commit=a.root_commit,
                control_analysis_pointer=DATA/'Seals/native-group-control-5a7068e2-analysis-01/pointer.archive.json',
                control_execution_pointer=old_execution_path), argparse.Namespace(source=source,data=DATA,seal=seal))
            raise RuntimeError('P7_source_projection_was_admitted_for_native_group')
        except ValueError as error:
            need(str(error) in ('P7_compute_active_model_or_build','P7_group_control_source_and_pointer_scope'),
                 'P7_actual_native_controller_refusal')
            result['actual_scientific_native_controller_preflight_refusal'] = str(error)
        need(before == {p.relative_to(source).as_posix(): sha(p.read_bytes()) for p in source.rglob('*') if p.is_file()},
             'P7_batch_reader_source_mutated')
        result.update(analysis_complete=True, bin_commit=bin_head, tests=tests,
            unit_tests_passed=sum(r['tests'] for r in tests), source_records=records,
            source_files=len(records), parsed_python=sum(name.endswith('.py') for name in root_names), artifacts_directory=str(artifacts),
            actual_archived_process_component_check=process_check,
            actual_frozen_source_git_provenance_check=dict(origin, P7_or_P6_parent_admitted=False, models_executed=False),
            actual_compute_handoff_refusal_check=compute_check,
            actual_old_M4_execution_scope_rejection={'manifest_sha256': old_execution['manifest']['sha256'],
                'P7_control_scope_rejected': True, 'models_executed': False, 'P7_or_P6_parent_admitted': False})
    except Exception:
        result['error'] = traceback.format_exc()
    (out/'result.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(json.dumps({k: result.get(k) for k in ('analysis_complete', 'unit_tests_passed', 'source_files', 'error')}))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
