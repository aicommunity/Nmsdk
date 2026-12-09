"""Admit actual closed442 and execute ONLY its first new pure6 once.

No compiler, old Native bodies, Train, Cal or model Calculate. Whole source,
consumed headers, carried objects and assets are checked before Native. The
artifact and execution outcomes remain separately recorded and then sealed.
"""
import ast
from contextlib import redirect_stdout
import hashlib
import importlib.util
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
OWN = C/'decoder-native444-source-01'
OWNER = C/'decoder-native444-owner-01'
BUILD = D/'Reviews/evaluation-decoder442-build-01'
BUILD_SOURCE = C/'evaluation-decoder442-source-01'
ATTEMPT = 'decoder-pure6-297733-e9d93b-n15-01'
CASE = 'first_evaluation_decoder6'
OUT = D/'NativeChecks'/ATTEMPT
CLAIM = C/'decoder-native444-first-claims-v1'/ATTEMPT/'claim.json'
GIB, MIB = 1024**3, 1024**2
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path[:0] = [str(OWN),str(SDK)]
from native_test_extension import git, read, record, save
import archive_sealer
from runtime_backend_binding import check_windows_backend
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import OutputBudgetGuard
from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate, supported_specification, _filter_argument
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.runtime import build_flags, digest_json, file_record, runtime_content_identity, source_closure

UNITS = dict(decoder='Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborEvaluationDecoder.cpp',
    native='Tests/Integration/Libraries/Test_PulseLib_AxoneArborEvaluationDecoder.cpp')


def load(name,path):
    spec = importlib.util.spec_from_file_location(name,path)
    module = importlib.util.module_from_spec(spec);sys.modules[name] = module;spec.loader.exec_module(module)
    return module


def exact_functions(path,names,namespace):
    tree = ast.parse(path.read_bytes(),filename=str(path))
    bodies = []
    for name in names:
        rows = [node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name == name]
        assert len(rows) == 1;bodies.append(rows[0])
    exec(compile(ast.Module(body=bodies,type_ignores=[]),str(path),'exec'),namespace)


# These original eight bodies are executed unchanged with this operation's
# immutable paths/policy. No old controller main or worker is imported/run.
LIFECYCLE = ('natural','bound','progress','copy_new','persist_claim','specification','guard','host_slot')
exact_functions(OWN/'qualified_native_lifecycle417.py',LIFECYCLE,globals())


def declaration():
    own = read(OWN/'source.json');assert record(__file__) == own['entry_record']
    packet = own['packet_verification'];assert record(OWN/packet['name']) == {k:packet[k] for k in ('bytes','sha256')}
    checked = read(OWN/packet['name'])
    assert checked['complete'] and not checked['project_code_or_tests_executed'] and not checked['builds_or_models_executed']
    assert all(r['all_selected_objects_present'] and not r['alternates_or_remotes_used'] for r in checked['checks'])
    for package in own['packs']:
        path = OWN/package['name'];assert record(path) == {k:package[k] for k in ('bytes','sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],
                stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode == 0,done.stderr.decode(errors='replace')
    for row in own['files']:
        path = OWN/row['name'];assert record(path) == {k:row[k] for k in ('bytes','sha256')}
        assert path.read_bytes() == git(GIT,CACHE,'show',row.get('source_commit',own['root_commit'])+':'+row['workspace_path'])
        if path.suffix == '.py':ast.parse(path.read_bytes(),filename=str(path))
    assert Path(__file__).read_bytes() == git(GIT,CACHE,'show',own['root_commit']+':'+own['workspace_path'])
    assert git(GIT,CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path'])
    p = read(OWN/'protocol.json')
    assert p['kind'] == 'axone_closed_decoder442_first_pure6_native' and p['schema_version'] == 1
    assert p['compiler_allowed'] is p['models_allowed'] is p['automatic_native_retry_allowed'] is False
    assert p['pure_cpp_tests_allowed'] is True and p['full_P8_accepted'] is False
    assert p['attempt_id'] == ATTEMPT and p['case_id'] == CASE and len(p['expected_test_ids']) == 6
    assert p['native_limits'] == dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=300)
    assert p['primary_limits'] == dict(maximum_primary_bytes=64*MIB,maximum_log_bytes=16*MIB,
        minimum_free_bytes=64*GIB,guard_poll_seconds=1.)
    assert p['reserved_bytes'] == p['maximum_archive_bytes'] == 128*MIB
    assert p['maximum_host_wait_seconds'] == 7200 and p['minimum_available_memory_bytes'] == 12*GIB
    assert p['runtime_manifest']['path'] == str(OUT/'runtime.json')
    assert p['archive_id'] == '7d37d9df-beda-4bdd-9cc2-7068e364f154' and p['volume_serial'] == 'CC129017'
    archive_sealer.root_identity(D,p['archive_id'])
    return own,p


def artifact(own,p):
    before = source_closure(SDK)
    owner = bound(p['build_owner']);proof = bound(p['build_proof']);source = bound(p['build_descriptor'])
    assert owner['complete'] and owner['finished'] and natural(owner['owned_job']) and owner['verification'] == p['build_proof']
    job = owner['owned_job']
    assert job['process_times']['creation_filetime'] == '134412998566885432'
    assert job['job_name'] == 'Local\\AxoneWorker-0dfed512-abfc-4e95-83db-dd9d2183e41d'
    assert proof['kind'] == 'axone_P8_evaluation_decoder_first_codegen_result' and proof['complete'] and proof['finished']
    assert all(proof[k] is True for k in ('compiler_executed','new_executable_linked','base_sdk_unchanged','carried_inputs_unchanged','consumed_headers_rechecked'))
    assert all(proof[k] is False for k in ('models_executed','test_bodies_executed','scientific_P8_accepted','old438_or394_objects_recompiled'))
    assert proof['compiled_units'] == 2 and proof['carried438_objects'] == 92 and proof['linked_required_tests'] == 6
    for key,field in (('root_commit','producer_root'),('pulse_commit','pulse_commit'),('bin_commit','bin_commit')):
        assert source[key] == proof[field] == p['compiled_'+key]
    for row in source['files']:
        path = BUILD_SOURCE/row['name'];assert record(path) == {k:row[k] for k in ('bytes','sha256')}
        assert path.read_bytes() == git(GIT,CACHE,'show',row.get('source_commit',source['root_commit'])+':'+row['workspace_path'])
    original = read(BUILD_SOURCE/'protocol.json');assert record(BUILD_SOURCE/'protocol.json') == source['policy_record']
    assert (BUILD_SOURCE/'protocol.json').read_bytes() == git(GIT,CACHE/'Bin','show',source['bin_commit']+':'+source['policy_workspace_path'])
    assert original['test_ids'] == p['expected_test_ids']
    assert sorted(read(BUILD/'linked-inventory.json')['test_ids']) == sorted(p['expected_test_ids'])
    assert read(BUILD/'linked-inventory.json')['test_bodies_executed'] is False
    assert read(BUILD/'linked-tests-result.json')['returncode'] == read(BUILD/'link-result.json')['returncode'] == 0
    plan = read(BUILD/'build-plan.json')
    assert len(plan['object_inputs']) == 94 and len(plan['carried_object_records']) == 92
    assert plan['old438_or394_objects_recompiled'] is False and plan['models_allowed'] is False
    for path,value in plan['carried_object_records'].items():assert record(path) == value
    for stem,relative in UNITS.items():
        item = read(BUILD/(stem+'-object.json'))
        assert item == proof['compiled_objects'][stem] and item['compile_result']['returncode'] == 0
        assert item['source'] == dict(path=str(BUILD/'source'/relative),**record(BUILD/'source'/relative))
        assert record(item['object']['path']) == {k:item['object'][k] for k in ('bytes','sha256')}
        assert item['object']['path'] in plan['object_inputs']
        result = read(BUILD/('compile-'+stem+'-result.json'));assert result == item['compile_result']
        assert item['compiler'] == original['compiler_record'] and record(BUILD/('compile-'+stem+'.rsp')) == result['response']
        assert (BUILD/('compile-'+stem+'.rsp')).read_text(encoding='utf-8').replace('\r\n','\n') == subprocess.list2cmdline(plan['compile_arguments'][stem][1:])+'\n'
    legacy = load('decoder444_legacy_helper394',OWN/'legacy_helper394.py')
    namespace = dict(GIT=GIT,CACHE=CACHE,BUILD=BUILD,MIB=MIB,UNITS=UNITS,Path=Path,
        hashlib=hashlib,files=legacy.files,read=legacy.read,record=legacy.record)
    exact_functions(OWN/'qualified_artifact439.py',('materialized','consumed_headers'),namespace)
    sources = namespace['materialized'](source,original);headers = namespace['consumed_headers']()
    assert len(sources) == 643
    assert before['root']['head'] == proof['compiled_base_root'] == original['compiled_base_root']
    assert all(before[name]['head'] == commit for name,commit in original['compiled_submodule_heads'].items())
    carried = bound(original['carried394_inputs'])
    for path,value in carried['dependencies'].items():assert record(path) == value
    runtime = BUILD/'runtime';exe = runtime/'Test_PulseLib_StorageComponents.exe'
    assert proof['executable'] == read(BUILD/'linked-executable.json')['executable'] == dict(path=str(exe),**record(exe))
    parent = D/'Reviews/p8-evaluation438-build-02/runtime'
    assets = {path.relative_to(parent).as_posix():record(path) for path in parent.rglob('*') if path.is_file() and path.suffix.lower() == '.dll'}
    assert 1 <= len(assets) <= 128 and any(Path(name).name.lower() == 'qt5core.dll' for name in assets)
    assets.update({name:record(parent/name) for name in ('NeuroModelerConsole.ini','qt.conf')})
    for name,value in assets.items():assert record(runtime/name) == value
    assert {path.relative_to(runtime).as_posix() for path in runtime.rglob('*') if path.is_file()} == set(assets)|{exe.name}
    backend = file_record(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py')
    compiler = Path(original['compiler']);assert record(compiler) == original['compiler_record']
    templates = read(BUILD/'compiler-templates.json')
    assert templates['commands'] == bound(original['carried394_templates'])['commands']
    assert record(Path(original['build'])/'CMakeCache.txt') == templates['cache_record']
    flags = build_flags(Path(original['build'])/'CMakeCache.txt')
    flags.update(role='axon_independent_evaluation_decoder_scoped_extension',compiled_test_root=source['root_commit'],
        compiled_test_pulse=source['pulse_commit'],compiled_test_bin=source['bin_commit'],full_current_sdk_rebuilt='false',
        carried438_object_count='92',new_codegen_units='2',closed_build_owner_sha256=p['build_owner']['sha256'],
        closed_build_proof_sha256=p['build_proof']['sha256'],materialized_source_index_sha256=record(BUILD/'materialized-source.json')['sha256'],
        consumed_header_index_sha256=record(BUILD/'consumed-header-inputs.json')['sha256'],windows_backend_sha256=backend['sha256'],
        qt_conf_sha256=assets['qt.conf']['sha256'],admission_controller_sha256=record(__file__)['sha256'])
    manifest = dict(schema_version=2,source_closure=before,windows_source_root=str(SDK),executable=file_record(exe),
        app_ini=file_record(runtime/'NeuroModelerConsole.ini'),compiler=file_record(compiler),build_flags=flags,
        resolved_libraries=[file_record(runtime/name) for name in sorted(assets) if name.lower().endswith('.dll')],
        loaded_process_files=None,windows_backend=backend,runtime_auxiliary_files={'qt.conf':file_record(runtime/'qt.conf')},
        loader_environment=dict(PATH=str(runtime)+';'+str(GIT.parent)+r';C:\Windows\System32',QT_PLUGIN_PATH=None,QT_QPA_PLATFORM='offscreen'))
    manifest['runtime_identity'] = runtime_content_identity(manifest)
    manifest['runtime_fingerprint'] = digest_json(manifest['runtime_identity'])
    verify_runtime(manifest);check_windows_backend(manifest,backend)
    assert source_closure(SDK) == before
    save(OUT/'runtime.json',manifest)
    audit = dict(complete=True,kind='axone_closed_decoder442_runtime_artifact_admission',
        build_owner=p['build_owner'],build_proof=p['build_proof'],build_descriptor=p['build_descriptor'],
        materialized_git_blobs=len(sources),consumed_headers=len(headers),carried_objects=92,compiled_units=2,
        runtime_manifest=dict(path=str(OUT/'runtime.json'),**record(OUT/'runtime.json')),runtime_fingerprint=manifest['runtime_fingerprint'],
        qt_conf_bound_in_flags=True,backend_contract_checked=True,base_sdk_unchanged=True,compiler_executed=False,
        test_bodies_executed_by_artifact_audit=False,models_executed=False,full_P8_accepted=False)
    save(OUT/'artifact-admission.json',audit)
    protected = {str(BUILD/'source'/name):value for name,value in sources.items()}
    protected.update(headers);protected.update(plan['carried_object_records'])
    protected.update({str(runtime/name):value for name,value in assets.items()})
    protected[str(exe)] = record(exe)
    return manifest,protected


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_server15_native_gate',execution_scope='pure_evaluation_decoder6',expected_cases=6,
        execution_node='AQUA3060',selected_test_id=None,complete=False,finished=False,models_executed=False,
        compiler_executed=False,native_launch_consumed=False,native_checks_passed=False,quantity_settled=False,
        artifact_admission_complete=False,full_P8_accepted=False,training_requested=False,calibration_requested=False,
        classification_requested=False,scientific_verdict=None)
    slot = monitor = None
    try:
        own,p = declaration();manifest,protected = artifact(own,p)
        state.update(producer_root=own['root_commit'],runtime_fingerprint=manifest['runtime_fingerprint'],
            artifact_admission_complete=True,artifact_proof=dict(path=str(OUT/'artifact-admission.json'),**record(OUT/'artifact-admission.json')))
        spec = specification(p);assert not CLAIM.parent.exists()
        save(OUT/'gate-specification.json',spec)
        save(OUT/'source-protocol.json',p)
        save(OUT/'resource-preflight.json',guard(p).preflight())
        pool = DiskCapacity(p['capacity_registry'])
        assert Path(pool.capability['disk_root']).resolve() == D and pool.capability['storage_id'] == p['archive_id']
        assert pool.capability['volume_serial'] == p['volume_serial']
        deadline = time.monotonic()+p['maximum_host_wait_seconds']
        slot = host_slot(p,deadline)
        assert all(record(path) == value for path,value in protected.items())
        verify_runtime(manifest);check_windows_backend(manifest,file_record(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py'))
        assert source_closure(SDK) == manifest['source_closure']
        monitor = guard(p);monitor.preflight()
        ticket = pool.reserve(ATTEMPT,CASE,p['compiled_base_root'],p['reserved_bytes'],uuid.uuid4().hex)
        state['capacity_ticket'] = dict(path=str(ticket),**record(ticket))
        admitted = pool.admit(ticket,case_id=CASE,root_commit=p['compiled_base_root'],storage_id=p['archive_id'],minimum_bytes=p['reserved_bytes'])
        claim = dict(kind='axone_first_decoder6_native_claim',schema_version=1,attempt_id=ATTEMPT,case_id=CASE,
            producer_root=own['root_commit'],expected_test_ids=p['expected_test_ids'],runtime_fingerprint=manifest['runtime_fingerprint'],
            runtime_manifest=dict(path=str(OUT/'runtime.json'),**record(OUT/'runtime.json')),artifact_admission=state['artifact_proof'],
            capacity_admission=admitted,native_limits=p['native_limits'],automatic_native_retry_allowed=False,
            pure_metadata_tests=True,models_allowed=False,potential_units='arbitrary_model_units')
        CLAIM.parent.mkdir(parents=True,exist_ok=False);persist_claim(claim);copy_new(CLAIM,OUT/'first-native-claim.json')
        state.update(native_launch_consumed=True,first_claim_record=record(CLAIM))
        result = run_native_gate(OUT/'gate-specification.json',OUT/'native-gate',monitor=monitor,cancel_file=monitor.cancel)
        process = read(OUT/'native-gate/process/result.json')
        state.update(gate=result,native_process=process)
        assert process['all_processes_closed'] and record(CLAIM) == record(OUT/'first-native-claim.json')
        assert result['validity'] == 'valid' and result['assertion_status'] in ('passed','failed')
        assert all(record(path) == value for path,value in protected.items())
        verify_runtime(manifest);assert source_closure(SDK) == manifest['source_closure']
        state.update(complete=True,native_checks_passed=result['assertion_status'] == 'passed',
            actual_decoder_tests_observed=6,source_runtime_unchanged=True)
    except Exception:state['error'] = traceback.format_exc()
    finally:
        if slot is not None:
            try:slot.__exit__(None,None,None)
            except Exception:state.update(complete=False,slot_release_error=traceback.format_exc())
        if monitor is not None:
            try:state['resource_report'] = monitor.report()
            except Exception:state.update(complete=False,resource_report_error=traceback.format_exc())
        state['finished'] = True;save(OUT/'result.json',state)
    return 0 if state['complete'] else 1


def seal_worker():
    state = dict(complete=False,models_executed=False,full_P8_accepted=False)
    try:
        _,p = declaration();job = read(OWNER/'native-job.json')
        assert job['all_processes_closed'] and read(OUT/'result.json')['finished']
        save(OUT/'whole-worker-job.json',job)
        for name in ('source.json','protocol.json','native_test_extension.py','archive_sealer.py','runtime_backend_binding.py',
                     'legacy_helper394.py','qualified_native_lifecycle417.py','qualified_artifact439.py'):
            copy_new(OWN/name,OUT/('execution-source-'+name))
        copy_new(__file__,OUT/'execution-source-run-decoder-native444.py')
        pointer = D/'Seals'/ATTEMPT/'pointer.archive.json'
        args = dict(data_root=D,archive_id=p['archive_id'],maximum_bytes=p['maximum_archive_bytes'],maximum_files=p['maximum_archive_files'])
        with redirect_stdout(io.StringIO()):
            archive_sealer.seal(SimpleNamespace(**args,attempt=OUT,role='native',seal_id=ATTEMPT))
            archive_sealer.verify(SimpleNamespace(**args,verify_pointer=pointer))
        state.update(complete=True,pointer=dict(path=str(pointer),**record(pointer)),archive_fully_verified=True)
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;save(Path.cwd()/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:return worker()
    if sys.argv[1:] == ['--seal']:return seal_worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json');assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False);state = dict(complete=False,finished=False,models_executed=False,full_P8_accepted=False,quantity_settled=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'decoder-native444-job-01',
                memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=12600) as owned:job = owned.wait()
        state['owned_job'] = job
        if (OUT/'result.json').is_file():
            state['verification'] = dict(path=str(OUT/'result.json'),**record(OUT/'result.json'))
            result = read(OUT/'result.json');state['native_checks_passed'] = result['native_checks_passed']
            if job['all_processes_closed']:
                save(OWNER/'native-job.json',job)
                output = C/'decoder-native444-seal-job-01'
                with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--seal'],output=output,
                        memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) as owned:seal_job = owned.wait()
                state['seal_job'] = seal_job;proof = read(output/'verification.json')
                state['seal_verification'] = dict(path=str(output/'verification.json'),**record(output/'verification.json'))
                assert natural(seal_job) and proof['complete'] and proof['archive_fully_verified']
                pointer = bound(proof['pointer'])
                if 'capacity_ticket' in result:
                    p = read(OWN/'protocol.json');pool = DiskCapacity(p['capacity_registry']);ticket = bound(result['capacity_ticket'])
                    settled = pool.commit_closed(ticket['token'],pointer['total_bytes'],pointer)
                    save(OWNER/'capacity-settlement.json',settled);state.update(quantity_settled=True,capacity_settlement=settled)
                state['complete'] = natural(job) and result['complete'] and state['quantity_settled']
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':raise SystemExit(main())
