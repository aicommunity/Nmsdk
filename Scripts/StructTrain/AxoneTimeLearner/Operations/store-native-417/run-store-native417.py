"""First actual durable Store5, after closed accounting of the original Native23.

Source only until real closed artifact records are published in Bin and the
non-model preflight is qualified. A disabled/null-record template cannot run.
An assertion failure is retained data, never a reason to repeat the whole5.
"""
from contextlib import redirect_stdout
import ast
import io
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace
import uuid

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'store-native417-source-01'
ATTEMPT = 'durable-store5-d497-112ae76f-n15-01'
CASE = 'durable_store5_first_actual'
NATIVE = D/'NativeChecks'/ATTEMPT
PREFLIGHT_OUT = D/'Reviews/store-native417-preflight-01'
PREFLIGHT_OWNER = C/'store-native417-preflight-owner-01'
OWNER = C/'store-native417-owner-01'
CLAIM = C/'store-native417-first-native-claims-v1'/ATTEMPT/'claim.json'
PREFLIGHT = '--preflight' in sys.argv[1:]
OUT = PREFLIGHT_OUT if PREFLIGHT else NATIVE
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
GIB, MIB = 1024**3, 1024**2
COMPILED = dict(compiled_base_root='686dbaf1267f2844f9eab939038617f0e9f7ae5c',
                compiled_test_root='112ae76f7060d37495817857adb3788f85b68e6f',
                compiled_test_pulse='d49712ed16573205f2a53e7b7af88312f5d8dd46',
                compiled_test_bin='d7d12a1a74c652fad040ebfeba642381ce338b38')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0',
                  PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import git, read, record, save
import archive_sealer
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate, supported_specification, _filter_argument
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record
from runtime_backend_binding import check_windows_backend
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import OutputBudgetGuard
from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
            and job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref):
    assert type(ref) is dict and record(ref['path']) == {key: ref[key] for key in ('bytes', 'sha256')}
    return read(ref['path'])


def progress(phase, **values):
    raw = (json.dumps(dict(phase=phase, **values), sort_keys=True, allow_nan=False)+'\n').encode()
    assert len(raw) <= 16384
    temp = OUT/'progress.tmp'
    temp.write_bytes(raw)
    os.replace(temp, OUT/'progress.json')


def copy_new(source, destination):
    with Path(source).open('rb') as src, Path(destination).open('xb') as dst:
        shutil.copyfileobj(src, dst)
        dst.flush()
        os.fsync(dst.fileno())


def persist_claim(value):
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()
    assert len(raw) <= MIB
    with CLAIM.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def declaration():
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    for package in own['packs']:
        path = OWN/package['name']
        assert record(path) == {key: package[key] for key in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']),
                                   'index-pack', '--stdin'], stdin=stream,
                                  capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0, done.stderr.decode(errors='replace')
    assert Path(__file__).read_bytes() == git(GIT, CACHE, 'show', own['root_commit']+':'+own['workspace_path'])
    for row in own['files']:
        assert record(OWN/row['name']) == {key: row[key] for key in ('bytes', 'sha256')}
        assert (OWN/row['name']).read_bytes() == git(GIT, CACHE, 'show',
            own['root_commit']+':'+row['workspace_path'])
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT, CACHE/'Bin', 'show',
        own['bin_commit']+':'+own['policy_workspace_path'])
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_durable_store_first_actual_native_protocol' and policy['schema_version'] == 1
    assert policy['source_only'] is False and policy['runtime_execution_allowed'] is True, 'publish_actual_closed_runtime_recipe_first'
    assert policy['automatic_native_retry_allowed'] is False and policy['full_P8_accepted'] is False
    assert policy['first_actual_store5'] is True
    assert policy['attempt_id'] == ATTEMPT and policy['case_id'] == CASE
    assert policy['potential_units'] == 'arbitrary_model_units'
    assert all(policy[key] == value for key, value in COMPILED.items())
    assert policy['native_limits'] == dict(memory_bytes=6*GIB, maximum_processes=16, maximum_wall_seconds=28800)
    assert policy['primary_limits'] == dict(maximum_primary_bytes=8*GIB, maximum_log_bytes=64*MIB,
                                          minimum_free_bytes=64*GIB, guard_poll_seconds=1.)
    assert policy['reserved_bytes'] == policy['maximum_archive_bytes'] == 10*GIB
    assert policy['maximum_archive_files'] == 50000 and policy['maximum_host_wait_seconds'] == 172800
    assert policy['minimum_available_memory_bytes'] == 12*GIB
    assert record(OWN/'native_test_extension.py') == policy['qualified_helper']
    assert policy['archive_id'] == '7d37d9df-beda-4bdd-9cc2-7068e364f154'
    assert policy['volume_serial'] == 'CC129017'
    old=ast.parse(git(GIT,CACHE,'show','4bb03dcdf36b257132849efe243b4d8bed7d0dc0:Scripts/StructTrain/AxoneTimeLearner/Operations/arbor-native-396/run-arbor-native396.py'))
    current=ast.parse(Path(__file__).read_bytes())
    for name in ('natural','bound','progress','copy_new','persist_claim','specification','guard','host_slot'):
        first=next(node for node in old.body if isinstance(node,ast.FunctionDef) and node.name==name)
        actual=next(node for node in current.body if isinstance(node,ast.FunctionDef) and node.name==name)
        assert ast.dump(first)==ast.dump(actual),'qualified_native_lifecycle_function_changed:'+name
    archive_sealer.root_identity(D, policy['archive_id'])
    return own, policy


def accounted23(policy):
    owner=bound(policy['prior23_accounting_owner'])
    proof=bound(policy['prior23_accounting_proof'])
    reading=bound(policy['prior23_accounting_reading'])
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job'])
    assert owner['verification']==policy['prior23_accounting_proof']
    assert proof['complete'] and proof['finished'] and proof['independent_reading_complete']
    assert proof['available_evidence_reading_complete'] and proof['physical_binding_complete'] is False
    assert proof['reading']==policy['prior23_accounting_reading'] and proof['models_executed'] is False
    assert proof['original_models_executed'] is None and proof['original_native_checks_passed'] is False
    assert proof['missing_binding_inputs']==['persisted_tree_fingerprint']
    assert reading['two_full_inventories_equal'] and reading['files_read']==154 and reading['bytes_read']==103014695
    cases=reading['cases']
    assert cases['declared_cases']==23 and cases['accounting_complete'] and cases['available_evidence_reading_complete']
    assert cases['physical_reading_complete'] is False and not cases['unassigned_artifacts']
    assert all(row['available_evidence_reading_complete'] and not row.get('physical_reading_error') for row in cases['cases'])
    missing=[row['test_id'] for row in cases['cases'] if not row['physical_reading_complete']]
    assert len(missing)==5 and all(name.startswith('AxoneArborThresholdCalibrationCheck.') for name in missing)
    assert proof['full_P8_accepted'] is False and reading['full_P8_accepted'] is False
    return dict(complete=True,available_cases=23,full_physical_binding=False,missing_tree_binding_cases=missing,
                original23_negative_preserved=True,original_models_executed=None,full_P8_accepted=False,
                owner=policy['prior23_accounting_owner'],proof=policy['prior23_accounting_proof'],
                reading=policy['prior23_accounting_reading'])


def artifacts(policy):
    accounted23(policy)
    owner=bound(policy['artifact_owner'])
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job'])
    assert owner['verification']==policy['artifact_proof']
    proof=bound(policy['artifact_proof'])
    assert proof['kind']=='axone_closed_store_runtime_artifact_admission' and proof['complete']
    assert proof['physical_inputs_rechecked'] and proof['base_sdk_unchanged'] and proof['backend_contract_checked']
    assert proof['store5_requires_first23_closed_accounting'] is True
    assert all(proof[key]==value for key,value in COMPILED.items())
    for key in ('compiler_executed','executable_invoked','models_executed','test_bodies_executed',
                'native_execution_allowed','first_native_claim_created','full_P8_accepted','successful_compiler_repeated'):
        assert proof[key] is False
    build_owner=bound(proof['build_owner']);build=bound(proof['build_proof'])
    assert build_owner['finished'] and build_owner['complete'] and natural(build_owner['owned_job'])
    assert build_owner['verification']==proof['build_proof'] and build['complete']
    assert proof['runtime_manifest']==policy['runtime_manifest']
    manifest=bound(policy['runtime_manifest'])
    assert manifest['runtime_fingerprint']==proof['runtime_fingerprint']==policy['runtime_fingerprint']
    verify_runtime(manifest)
    check_windows_backend(manifest,file_record(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py'))
    assert source_closure(SDK)==manifest['source_closure']
    original=json.loads(git(GIT,CACHE/'Bin','show',COMPILED['compiled_test_bin']+':'+
        'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-durable-arbor-observation-store-source-v1.json'))
    ids=policy['expected_test_ids']
    assert len(ids)==len(set(ids))==5 and ids==original['new_test_ids']
    assert ids==proof['required_linked_ids']
    assert policy['test_groups']==dict(declaration=ids[:3],durable_observation=ids[3:])
    for name in ('verification.json','materialized-source.json','consumed-header-inputs.json','linked-inventory.json'):
        ref=proof['artifacts'][name]
        assert record(ref['path'])=={key:ref[key] for key in ('bytes','sha256')}
    index=read(proof['artifacts']['materialized-source.json']['path'],8*MIB)
    corpus={name:expected for name,expected in index.items() if name.startswith('Bin/')}
    assert corpus and len(corpus)<=32
    root=Path(proof['artifacts']['materialized-source.json']['path']).parent/'source'
    for name,expected in corpus.items():
        assert '..' not in Path(name).parts and not Path(name).is_absolute()
        assert record(root/name)==expected
        relative=name[len('Bin/'):]
        assert (root/name).read_bytes()==git(GIT,CACHE/'Bin','show',COMPILED['compiled_test_bin']+':'+relative)
    pool=DiskCapacity(policy['capacity_registry'])
    assert Path(pool.capability['disk_root']).resolve()==D
    assert pool.capability['storage_id']==policy['archive_id'] and pool.capability['volume_serial']==policy['volume_serial']
    return manifest,{str(root/name):expected for name,expected in corpus.items()},pool


def specification(policy):
    value = dict(kind='timelearner_native_test_gate', schema_version=7,
                 runtime_manifest=policy['runtime_manifest']['path'], source_root=str(SDK),
                 expected_test_ids=policy['expected_test_ids'],
                 maximum_wall_seconds=policy['native_limits']['maximum_wall_seconds'], asan_options='',
                 cooperative_runtime_capture=True,
                 process_limits={key: policy['native_limits'][key] for key in ('memory_bytes', 'maximum_processes')},
                 worker_lock=str(D/'Locks/native-worker.lock'), artifact_directories={})
    assert supported_specification(value)
    _filter_argument(value)  # Pure grammar/Windows command-length check; no EXE.
    return value


def guard(policy):
    return OutputBudgetGuard(OUT, OUT/'resource-cancel.json', dict(
        maximum_wall_seconds=policy['native_limits']['maximum_wall_seconds'],
        maximum_memory_bytes=policy['native_limits']['memory_bytes'], **policy['primary_limits']))


def host_slot(policy, deadline):
    start = deadline-policy['maximum_host_wait_seconds']
    while True:
        assert time.monotonic() < deadline, 'no_native_started_host_wait_expired'
        available = memory()['available_physical_bytes']
        progress('waiting_for_existing_host_slot', available_physical_bytes=available,
                 elapsed_seconds=time.monotonic()-start)
        slot = exclusive_dispatch(C/'local-evaluation-admission-worker.lock')
        try:
            slot.__enter__()
        except OSError:
            time.sleep(2)
            continue
        if ((D/'Locks/native-worker.lock.group-active.json').exists() or
                available < policy['minimum_available_memory_bytes'] or
                shutil.disk_usage(D).free < policy['primary_limits']['minimum_free_bytes']+policy['reserved_bytes']):
            slot.__exit__(None, None, None)
            time.sleep(2)
            continue
        return slot


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_store5_nonmodel_preflight' if PREFLIGHT else 'axone_server15_native_gate',
                 schema_version=1, complete=False, finished=False, models_executed=False if PREFLIGHT else None,
                 native_checks_passed=False, scientific_verdict=None, independent_physical_reading_complete=False,
                 full_P8_accepted=False, native_launch_consumed=False, quantity_settled=False,
                 expected_cases=5, selected_test_id=None, partition='all', execution_node='AQUA3060',
                 training_requested=False, calibration_requested=not PREFLIGHT, classification_requested=False,
                 **COMPILED)
    slot = monitor = None
    try:
        own, policy = declaration()
        manifest, corpus, pool = artifacts(policy)
        spec = specification(policy)
        admission = guard(policy).preflight()
        assert not CLAIM.parent.exists()
        if PREFLIGHT:
            assert not NATIVE.exists()
        state.update(producer_root=own['root_commit'], source_commit=COMPILED['compiled_base_root'],
                     archive_id=policy['archive_id'], policy_record=record(OWN/'protocol.json'),
                     controller_record=record(__file__), runtime_fingerprint=manifest['runtime_fingerprint'],
                     artifact_proof=policy['artifact_proof'], prior23_accounting=accounted23(policy),
                     original_attempt_repeated=False, first_actual_store5=True, reused_native_lifecycle_functions=8)
        if PREFLIGHT:
            save(OUT/'gate-specification.json', spec)
            save(OUT/'resource-preflight.json', admission)
            state.update(complete=True, models_executed=False, no_model_preflight_complete=True)
            return 0
        prior_owner = read(PREFLIGHT_OWNER/'result.json')
        prior = read(PREFLIGHT_OUT/'result.json')
        assert prior_owner['complete'] and prior_owner['finished'] and natural(prior_owner['owned_job'])
        assert prior_owner['verification'] == dict(path=str(PREFLIGHT_OUT/'result.json'), **record(PREFLIGHT_OUT/'result.json'))
        assert prior['complete'] and prior['models_executed'] is False and not prior['native_launch_consumed']
        for key in ('producer_root', 'policy_record', 'controller_record', 'runtime_fingerprint', 'artifact_proof'):
            assert prior[key] == state[key]
        host_deadline = time.monotonic()+policy['maximum_host_wait_seconds']
        while True:
            assert time.monotonic() < host_deadline, 'no_native_started_host_wait_expired'
            slot = host_slot(policy, host_deadline)
            # Recheck bytes and actual resources after waiting; preserve P6.
            checked_manifest, checked_corpus, pool = artifacts(policy)
            assert checked_manifest == manifest and checked_corpus == corpus
            if ((D/'Locks/native-worker.lock.group-active.json').exists() or
                    memory()['available_physical_bytes'] < policy['minimum_available_memory_bytes'] or
                    shutil.disk_usage(D).free < policy['primary_limits']['minimum_free_bytes']+policy['reserved_bytes']):
                slot.__exit__(None, None, None)
                slot = None
                continue
            break
        assert not CLAIM.parent.exists()
        monitor = guard(policy)
        save(OUT/'resource-preflight.json', monitor.preflight())
        ticket = pool.reserve(ATTEMPT, CASE, COMPILED['compiled_base_root'], policy['reserved_bytes'], uuid.uuid4().hex)
        state['capacity_ticket'] = dict(path=str(ticket), **record(ticket))
        admitted = pool.admit(ticket, case_id=CASE, root_commit=COMPILED['compiled_base_root'],
                              storage_id=policy['archive_id'], minimum_bytes=policy['reserved_bytes'])
        claim = dict(kind='axone_durable_store_first_actual_native_claim', schema_version=1,
                     attempt_id=ATTEMPT, case_id=CASE, producer_root=own['root_commit'], **COMPILED,
                     runtime_manifest=policy['runtime_manifest'], runtime_fingerprint=manifest['runtime_fingerprint'],
                     artifact_proof=policy['artifact_proof'], expected_test_ids=policy['expected_test_ids'],
                     test_groups=policy['test_groups'], native_limits=policy['native_limits'],
                     policy_record=record(OWN/'protocol.json'), capacity_admission=admitted,
                     automatic_native_retry_allowed=False, potential_units='arbitrary_model_units')
        CLAIM.parent.mkdir(parents=True, exist_ok=False)
        persist_claim(claim)
        state.update(native_launch_consumed=True, models_executed=False,
                     first_native_claim_record=record(CLAIM), capacity_admission=admitted)
        copy_new(CLAIM, OUT/'first-native-claim.json')
        save(OUT/'source-protocol.json', policy)
        save(OUT/'gate-specification.json', spec)
        progress('first_actual_store5_consumed_no_automatic_retry', claim_record=record(CLAIM))
        state['models_executed'] = None
        result = run_native_gate(OUT/'gate-specification.json', OUT/'native-gate', monitor=monitor, cancel_file=monitor.cancel)
        state['gate'] = result
        process = read(OUT/'native-gate/process/result.json')
        state['native_process'] = process
        state['native_child_resumed'] = process.get('child_resumed')
        if process.get('child_resumed') is False:
            state['models_executed'] = False
        assert process['all_processes_closed'] is True
        assert record(CLAIM) == record(OUT/'first-native-claim.json')
        assert source_closure(SDK) == manifest['source_closure']
        assert all(record(path) == expected for path, expected in corpus.items())
        verify_runtime(manifest)
        assert result['validity'] == 'valid' and result['assertion_status'] in ('passed', 'failed')
        state.update(complete=True, native_checks_passed=result['assertion_status'] == 'passed',
                     base_sdk_unchanged=True, corpus_unchanged=True,
                     execution_accounting_complete=True, independent_physical_reading_complete=False)
        if state['native_checks_passed']:
            # All declared physical Cal fixtures require complete real windows.
            # Resuming EXE alone never proves that any model was calculated.
            state['models_executed'] = True
    except Exception:
        state['error'] = traceback.format_exc()
    finally:
        if slot is not None:
            try:
                slot.__exit__(None, None, None)
            except Exception:
                state.update(complete=False, slot_release_error=traceback.format_exc())
        if monitor is not None:
            try:
                state['resource_report'] = monitor.report()
            except Exception:
                state.update(complete=False, resource_report_error=traceback.format_exc())
        if not state['native_launch_consumed']:
            state['models_executed'] = False
        state['finished'] = True
        save(OUT/'result.json', state)
    # Lifecycle completion is distinct from engineering assertions passing.
    return 0 if state['complete'] else 1


def seal_worker():
    state = dict(complete=False, models_executed=False, quantity_settled=False, full_P8_accepted=False)
    try:
        own, policy = declaration()
        job = read(OWNER/'native-job.json')
        assert job['all_processes_closed'] is True
        terminal = read(NATIVE/'result.json')
        assert terminal['finished'] and terminal['kind'] == 'axone_server15_native_gate'
        save(NATIVE/'whole-worker-job.json', job)
        for name in ('source.json', 'protocol.json', 'native_test_extension.py', 'archive_sealer.py', 'runtime_backend_binding.py'):
            copy_new(OWN/name, NATIVE/('execution-source-'+name))
        copy_new(__file__, NATIVE/'execution-source-run-store-native417.py')
        args = dict(data_root=D, archive_id=policy['archive_id'], maximum_bytes=policy['maximum_archive_bytes'],
                    maximum_files=policy['maximum_archive_files'])
        pointer = D/'Seals'/ATTEMPT/'pointer.archive.json'
        with redirect_stdout(io.StringIO()):
            archive_sealer.seal(SimpleNamespace(**args, attempt=NATIVE, role='native', seal_id=ATTEMPT))
            archive_sealer.verify(SimpleNamespace(**args, verify_pointer=pointer))
        state.update(complete=True, pointer=dict(path=str(pointer), **record(pointer)),
                     native_worker_naturally_complete=natural(job), archive_fully_verified=True,
                     native_checks_passed=terminal['native_checks_passed'])
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(Path.cwd()/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] in (['--worker'], ['--worker', '--preflight']):
        return worker()
    if sys.argv[1:] == ['--seal']:
        return seal_worker()
    assert sys.argv[1:] in ([], ['--preflight'])
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    owner = PREFLIGHT_OWNER if PREFLIGHT else OWNER
    owner.mkdir(exist_ok=False)
    state = dict(kind='axone_store_native417_owner', complete=False, finished=False, preflight_only=PREFLIGHT,
                 independent_physical_reading_complete=False, full_P8_accepted=False, quantity_settled=False)
    try:
        arguments = ['--worker', '--preflight'] if PREFLIGHT else ['--worker']
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=arguments,
                         output=C/('store-native417-preflight-job-01' if PREFLIGHT else 'store-native417-job-01'),
                         memory_bytes=(2 if PREFLIGHT else 8)*GIB, maximum_processes=(16 if PREFLIGHT else 32),
                         maximum_wall_seconds=1800 if PREFLIGHT else 203400) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'result.json').is_file():
            state['verification'] = dict(path=str(OUT/'result.json'), **record(OUT/'result.json'))
            result = read(OUT/'result.json')
            state.update(native_checks_passed=result['native_checks_passed'],
                         models_executed=result['models_executed'])
            if PREFLIGHT:
                state['complete'] = natural(job) and result['complete']
            elif job['all_processes_closed']:
                save(owner/'native-job.json', job)
                seal_output = C/'store-native417-seal-job-01'
                with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--seal'],
                                 output=seal_output, memory_bytes=2*GIB,
                                 maximum_processes=16, maximum_wall_seconds=7200) as owned:
                    seal_job = owned.wait()
                state['seal_job'] = seal_job
                proof = read(seal_output/'verification.json')
                state['seal_verification'] = dict(path=str(seal_output/'verification.json'), **record(seal_output/'verification.json'))
                assert natural(seal_job) and proof['complete'] and proof['archive_fully_verified']
                pointer = bound(proof['pointer'])
                if 'capacity_ticket' in result:
                    policy = read(OWN/'protocol.json')
                    pool = DiskCapacity(policy['capacity_registry'])
                    ticket = bound(result['capacity_ticket'])
                    settled = pool.commit_closed(ticket['token'], pointer['total_bytes'], pointer)
                    save(owner/'capacity-settlement.json', settled)
                    state.update(quantity_settled=True, capacity_settlement=settled)
                state['complete'] = natural(job) and result['complete'] and state['quantity_settled']
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(owner/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
