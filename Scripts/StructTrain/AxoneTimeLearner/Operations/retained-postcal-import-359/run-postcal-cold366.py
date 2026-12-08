"""First ten real cold imports of retained g06 graphs; no Calculate or Train."""
import ctypes
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import uuid

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C/'postcal-cold366-source-02'
PREFLIGHT = Path(__file__).name == 'qualify-postcal-cold366-02.py'
OWNER = C/('postcal-cold366-preflight-owner-02' if PREFLIGHT else 'postcal-cold366-owner-01')
ATTEMPT = 'postcal-cold10-11f9820c-n15-01'
PREFLIGHT_OUT = D/'Reviews/postcal-cold366-preflight-02'
OUT = PREFLIGHT_OUT if PREFLIGHT else D/'NativeChecks'/ATTEMPT
ARTIFACT = D/'Reviews/postcal-artifact365-02'
PREP = D/'Reviews/native-extension361-build-01'
CLAIM = C/'postcal-cold366-first-native-claim.json'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''),
                  GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0')
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import record, read, save, git
from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record, build_flags, runtime_content_identity, digest_json
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import OutputBudgetGuard


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
            and job['all_processes_closed'] and not job['descendants_terminated'])


def declaration():
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    for row in own['packs']:
        path = OWN/row['name']
        assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE/row['repository_path']), 'index-pack', '--stdin'],
                                  stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0
    assert git(GIT, CACHE, 'show', own['root_commit']+':'+own['workspace_path']) == Path(__file__).read_bytes()
    for row in own['files']:
        assert record(OWN/row['name']) == {key: row[key] for key in ('bytes', 'sha256')}
        assert git(GIT, CACHE, 'show', own['root_commit']+':'+row['workspace_path']) == (OWN/row['name']).read_bytes()
    raw = (OWN/'protocol.json').read_bytes()
    assert git(GIT, CACHE/'Bin', 'show', own['bin_commit']+':'+own['policy_workspace_path']) == raw
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    policy = json.loads(raw)
    assert policy['kind'] == 'axone_retained_postcal_first_cold_native_protocol' and policy['schema_version'] == 1
    assert policy['model_calculate_calls'] == 0 and not policy['training_performed'] and not policy['calibration_performed']
    assert not policy['full_P7_accepted'] and not policy['automatic_native_retry_allowed']
    assert policy['compiled_base_root'] == '686dbaf1267f2844f9eab939038617f0e9f7ae5c'
    assert policy['compiled_test_root'] == '11f9820cfd236dd2a78c01fe90fdc6590a239f69'
    assert policy['native_limits'] == dict(maximum_wall_seconds=3600, memory_bytes=2*1024**3, maximum_processes=8)
    return own, policy


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_retained_postcal_actual_cold_native_preflight' if PREFLIGHT else 'axone_server15_native_gate',
                 schema_version=1, complete=False, finished=False,
                 native_checks_passed=False, models_executed=False if PREFLIGHT else None, training_performed=False,
                 calibration_performed=False, model_calculate_calls=0, full_P7_accepted=False,
                 original_p6_native_execution_verified=False, original_p6_complete_test_attested=False,
                 scientific_verdict=None, expected_cases=10, selected_test_id=None, partition='all')
    guard = None
    try:
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        kernel.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        assert kernel.SetPriorityClass(kernel.GetCurrentProcess(), 0x4000)
        own, policy = declaration()
        for key in ('artifact_owner', 'artifact_proof'):
            ref = policy[key]
            assert record(ref['path']) == ref['record']
        owner = read(policy['artifact_owner']['path'])
        artifact = read(policy['artifact_proof']['path'])
        assert owner['finished'] and owner['complete'] and natural(owner['owned_job'])
        assert artifact['complete'] and artifact['linked_cold_import_cases'] == 10
        assert not artifact['compiler_executed'] and not artifact['test_bodies_executed']
        assert artifact['compiled_test_root'] == policy['compiled_test_root']
        assert artifact['compiled_base_root'] == policy['compiled_base_root']
        exe = Path(artifact['executable']['path'])
        assert record(exe) == {key: artifact['executable'][key] for key in ('bytes', 'sha256')}
        runtime = exe.parent
        base_runtime = D/'Runtime/686dbaf1-axone-packet-ready-release-01'
        for name, reference in artifact['runtime_assets'].items():
            assert record(name) == reference
            assert record(runtime/Path(name).relative_to(base_runtime)) == reference
        before = source_closure(SDK)
        assert before == read(D/'Reviews/native-extension361-build-04/base-source-before.json')
        assert record(PREP/'extension-source-files.json') == policy['extension_source_index_record']
        for name, reference in read(PREP/'extension-source-files.json')['Bin'].items():
            assert record(PREP/'source/Bin'/name) == reference
        plan = read(PREP/'source'/policy['cold_plan_workspace_path'])
        assert [row['model_id'] for row in plan['cases']] == policy['case_ids']
        assert plan['model_calculate_calls'] == 0 and not plan['training_performed'] and not plan['calibration_performed']
        assert len(policy['expected_test_ids']) == len(set(policy['expected_test_ids'])) == 10
        assert policy['expected_test_ids'] == [
            'P7PostcalCold/AxoneRetainedPostCalColdImport.RestoresExactPersistentGraphIntoResetDynamics/'+case
            for case in policy['case_ids']]
        inputs = read(D/'Reviews/native-extension361-build-04/build-inputs.json')
        compiler = inputs['compiler']
        assert record(compiler['path']) == {key: compiler[key] for key in ('bytes', 'sha256')}
        flags = build_flags(Path(policy['build_cache']))
        flags.update(role='axon_retained_postcal_cold_import_engineering',
                     compiled_test_root=policy['compiled_test_root'],
                     compiled_test_bin=policy['compiled_test_bin'],
                     closed_artifact_proof_sha256=policy['artifact_proof']['record']['sha256'],
                     cold_plan_sha256=record(PREP/'source'/policy['cold_plan_workspace_path'])['sha256'],
                     axon_supervisor_sha256=record(__file__)['sha256'],
                     windows_backend_sha256=file_record(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py')['sha256'])
        manifest = dict(schema_version=2, source_closure=before, windows_source_root=str(SDK),
                        executable=file_record(exe), app_ini=file_record(runtime/'NeuroModelerConsole.ini'),
                        compiler=file_record(Path(compiler['path'])), build_flags=flags,
                        resolved_libraries=[file_record(p) for p in sorted(runtime.rglob('*.dll'))],
                        loaded_process_files=None, windows_backend=file_record(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py'),
                        loader_environment=dict(PATH=str(runtime)+';'+str(GIT.parent)+r';C:\Windows\System32',
                                                QT_PLUGIN_PATH=None, QT_QPA_PLATFORM='offscreen'))
        manifest['runtime_identity'] = runtime_content_identity(manifest)
        manifest['runtime_fingerprint'] = digest_json(manifest['runtime_identity'])
        verify_runtime(manifest)
        for key, value in manifest['loader_environment'].items():
            if value is None: os.environ.pop(key, None)
            else: os.environ[key] = value
        save(OUT/'runtime.json', manifest)
        save(OUT/'source-protocol.json', policy)
        specification = dict(kind='timelearner_native_test_gate', schema_version=7,
                             runtime_manifest=str(OUT/'runtime.json'), source_root=str(SDK),
                             expected_test_ids=policy['expected_test_ids'], maximum_wall_seconds=3600,
                             asan_options='', cooperative_runtime_capture=True,
                             process_limits=dict(memory_bytes=2*1024**3, maximum_processes=8),
                             worker_lock=str(C/'postcal-cold366-native-worker.lock'), artifact_directories={})
        save(OUT/'gate-specification.json', specification)
        guard = OutputBudgetGuard(OUT, OUT/'resource-cancel.json', dict(
            maximum_wall_seconds=3600, maximum_memory_bytes=2*1024**3,
            maximum_primary_bytes=policy['maximum_primary_bytes'], maximum_log_bytes=16*1024**2,
            minimum_free_bytes=64*1024**3, guard_poll_seconds=1.))
        save(OUT/'resource-preflight.json', guard.preflight())
        state.update(producer_root=own['root_commit'], policy_record=record(OWN/'protocol.json'),
                     controller_record=record(__file__), runtime_fingerprint=manifest['runtime_fingerprint'])
        if PREFLIGHT:
            assert not CLAIM.exists()
            state.update(complete=True, models_executed=False, native_launch_consumed=False)
            return 0
        preflight_owner = read(C/'postcal-cold366-preflight-owner-02/result.json')
        preflight = read(PREFLIGHT_OUT/'result.json')
        assert preflight_owner['finished'] and preflight_owner['complete'] and natural(preflight_owner['owned_job'])
        assert preflight_owner['native_result'] == dict(path=str(PREFLIGHT_OUT/'result.json'), **record(PREFLIGHT_OUT/'result.json'))
        assert preflight['complete'] and preflight['models_executed'] is False
        for key in ('producer_root', 'policy_record', 'controller_record', 'runtime_fingerprint'):
            assert preflight[key] == state[key]
        assert not CLAIM.exists()
        pool = DiskCapacity(policy['capacity_registry'])
        ticket_path = pool.reserve(ATTEMPT, 'retained_postcal_cold10', policy['compiled_base_root'],
                                   policy['maximum_primary_bytes'], uuid.uuid4().hex)
        admitted = pool.admit(ticket_path, case_id='retained_postcal_cold10', root_commit=policy['compiled_base_root'],
                              storage_id=policy['archive_id'], minimum_bytes=policy['maximum_primary_bytes'])
        claim = dict(kind='axone_retained_postcal_first_cold_native_claim', schema_version=1,
                     compiled_test_root=policy['compiled_test_root'], compiled_base_root=policy['compiled_base_root'],
                     expected_test_ids=policy['expected_test_ids'], native_limits=policy['native_limits'],
                     producer_root=own['root_commit'], policy_record=record(OWN/'protocol.json'),
                     artifact_proof=policy['artifact_proof'], capacity_admission=admitted,
                     automatic_native_retry_allowed=False, model_calculate_calls=0, training_performed=False)
        save(CLAIM, claim)
        save(OUT/'first-native-claim.json', claim)
        state.update(source_commit=policy['compiled_base_root'], compiled_test_root=policy['compiled_test_root'],
                     producer_root=own['root_commit'], first_native_claim_record=record(CLAIM), native_launch_consumed=True)
        save(OUT/'launch-state.json', state)
        gate = run_native_gate(OUT/'gate-specification.json', OUT/'native-gate', monitor=guard, cancel_file=guard.cancel)
        state['gate'] = gate
        assert source_closure(SDK) == before
        assert record(CLAIM) == record(OUT/'first-native-claim.json')
        for row in policy['case_ids']:
            path = OUT/'native-gate/native/AxoneRetainedPostCalColdImport'/row/'study.json'
            if path.exists():
                observation = read(path)
                assert observation['model_calculate_calls'] == 0 and not observation['training_performed']
                assert not observation['calibration_performed'] and not observation['full_P7_accepted']
        state.update(complete=True, native_checks_passed=gate['validity'] == 'valid' and gate['assertion_status'] == 'passed',
                     original_uncertainty_preserved=True, base_sdk_unchanged=True)
        if state['native_checks_passed']: state['models_executed'] = True
    except Exception:
        state['error'] = traceback.format_exc()
    finally:
        if guard is not None: save(OUT/'resource-report.json', guard.report())
        state['finished'] = True
        save(OUT/'result.json', state)
    return 0 if state['complete'] and state['native_checks_passed'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_retained_postcal_first_cold_native_owner', complete=False,
                 model_calculate_calls=0, training_performed=False, full_P7_accepted=False, preflight_only=PREFLIGHT)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=D/('Reviews/postcal-cold366-preflight-job-02' if PREFLIGHT else 'Reviews/postcal-cold366-job-01'), memory_bytes=4*1024**3,
                         maximum_processes=32, maximum_wall_seconds=4500) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'result.json').exists():
            state['native_result'] = dict(path=str(OUT/'result.json'), **record(OUT/'result.json'))
            result = read(OUT/'result.json')
            state['complete'] = natural(job) and result['complete'] and (PREFLIGHT or result['native_checks_passed'])
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__': raise SystemExit(main())
