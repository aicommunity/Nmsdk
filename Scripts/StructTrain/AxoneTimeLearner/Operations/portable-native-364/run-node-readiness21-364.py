"""Run the first unsplit 686 readiness21 on .14, retaining every failure."""
import ast
from contextlib import ExitStack
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time
import traceback

assert socket.gethostname().upper()=='RYZEN7-5825U'
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1')
RUNTIME=Path(r'C:\Projects\nmsdk-axone-runtimes\686dbaf1-readiness21-n14-01')
PACKAGE=Path(r'C:\Projects\nmsdk-axone-readiness21-326-01')
PREFLIGHT=Path(__file__).name=='preflight-node-readiness21-364.py'
OWN=C/('portable-native364-preflight-source-01' if PREFLIGHT else 'portable-native364-source-01')
OWNER=C/('portable-native364-preflight-owner-01' if PREFLIGHT else 'portable-native364-owner-01')
NATIVE_OUT=Path(r'C:\Projects\nmsdk-axone-staging\readiness21-686-n14-01')
OUT=C/'portable-native364-preflight-01' if PREFLIGHT else NATIVE_OUT
CENTRAL=Path(r'Y:\Nmsdk-AxoneTimeLearner-Data\NativeChecks\readiness21-686-n14-01')
EXCHANGE=Path(r'Y:\Nmsdk-AxoneTimeLearner-Exchange\Readiness21\326-03')
GIT=Path(r'C:\Program Files\Git\cmd\git.exe')
META=C/('portable-native364-preflight-git-01' if PREFLIGHT else 'portable-native364-git-01')
os.environ.update(GIT_NO_LAZY_FETCH='1',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0]=[str(OWN),str(SDK)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import OutputBudgetGuard
from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory


def read(path,maximum=1024**2):
    path=Path(path);assert 0<path.stat().st_size<=maximum
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as stream:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw)<=1024**2
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def source():
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    assert own['compiled_root']=='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
    assert re.fullmatch('[0-9a-f]{40}',own['root_commit'])
    prefix='Scripts/StructTrain/AxoneTimeLearner/'
    assert [(r['name'],r['workspace_path']) for r in own['files']]==[
        ('run-node-readiness21-364.py',prefix+'Operations/portable-native-364/run-node-readiness21-364.py'),
        ('portable_readiness21.py',prefix+'portable_readiness21.py'),
        ('portable_readiness21_native.py',prefix+'portable_readiness21_native.py'),
        ('readiness21_stage_admission.py',prefix+'readiness21_stage_admission.py'),
        ('portable_recovered_bundle_admission.py',prefix+'portable_recovered_bundle_admission.py'),
        ('Register-AxoneOwnedPipeline.ps1',prefix+'Register-AxoneOwnedPipeline.ps1')]
    assert re.fullmatch(r'portable-native364-node-[0-9]{2}\.pack',own['pack']['name'])
    for row in own['files']:
        path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
        if path.suffix=='.py':ast.parse(path.read_bytes())
    return own


def git(*args):
    return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(META),*args],creationflags=0x08000000)


def worker():
    own=source();OUT.mkdir(parents=True,exist_ok=False)
    portable=load('portable_readiness21',OWN/'portable_readiness21.py')
    contract=load('portable_readiness21_native',OWN/'portable_readiness21_native.py')
    state=dict(kind='axone_portable_readiness364_node_preflight' if PREFLIGHT else contract.KIND,
        schema_version=1,compiled_root_commit=contract.ROOT,source_commit=contract.ROOT,
        execution_node=contract.NODE,execution_scope=contract.SCOPE,models_requested=not PREFLIGHT,models_executed=False,
        scientific_matrix_executed=False,classification_evaluated=False,expected_cases=21,selected_test_id=None,
        partition='all',original_recipe_record=contract.RECIPE,bundle_index_record=contract.INDEX,
        complete=False,native_checks_passed=False,finished=False,native21_launch_consumed=False)
    guard=None
    try:
        assert not META.exists()
        done=subprocess.run([str(GIT),'init','--bare','--initial-branch=axone_metadata',str(META)],capture_output=True,creationflags=0x08000000)
        assert done.returncode==0
        pack=OWN/own['pack']['name'];assert record(pack)=={k:own['pack'][k] for k in ('bytes','sha256')}
        with pack.open('rb') as stream:done=subprocess.run([str(GIT),'-C',str(META),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0;(META/'shallow').write_text(own['root_commit']+'\n',encoding='ascii')
        assert git('show',own['root_commit']+':Scripts/StructTrain/AxoneTimeLearner/Operations/portable-native-364/run-node-readiness21-364.py')==Path(__file__).read_bytes()
        for row in own['files']:
            assert git('show',own['root_commit']+':'+row['workspace_path'])==(OWN/row['name']).read_bytes()
        assert git('rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
        assert git('show',own['bin_commit']+':'+own['policy_workspace_path'])==(OWN/'launch-policy.json').read_bytes()
        policy=read(OWN/'launch-policy.json');assert record(OWN/'launch-policy.json')==own['policy_record']
        assert policy['kind']=='axone_first_portable_readiness21_launch' and policy['schema_version']==1
        assert policy['compiled_root_commit']==contract.ROOT and policy['execution_node']==contract.NODE
        assert policy['controller_record']==record(__file__)
        assert policy['expected_test_ids']==list(contract.TESTS) and policy['original_recipe_record']==contract.RECIPE
        assert policy['bundle_index_record']==contract.INDEX and policy['automatic_native_retry_allowed'] is False
        assert policy['native_limits']==dict(maximum_wall_seconds=86400,maximum_memory_bytes=8*1024**3,maximum_primary_bytes=8*1024**3)
        assert policy['owner_limits']==dict(maximum_wall_seconds=87000,maximum_memory_bytes=10*1024**3,maximum_processes=32)
        assert policy['node_output']==str(NATIVE_OUT) and policy['central_output']==str(CENTRAL)
        marker=read(Path(r'Y:\Nmsdk-AxoneTimeLearner-Data\archive.root.json'))
        assert marker['archive_id']==portable.ARCHIVE and marker['volume_serial']=='CC129017' and marker['computer']=='AQUA3060'
        stage=read(C/'readiness21-node357-stage-01/verification.json');stage_owner=read(C/'readiness21-node357-owner-01/result.json')
        stage_record=record(C/'readiness21-node357-stage-01/verification.json')
        owner_record=record(C/'readiness21-node357-owner-01/result.json')
        assert stage_record==policy['node_stage_records']['proof'] and owner_record==policy['node_stage_records']['owner']
        stage_admission=load('readiness21_stage_admission',OWN/'readiness21_stage_admission.py')
        stage_admission.validate(stage,stage_owner,stage_record)
        assert record(EXCHANGE/'index.json')==contract.INDEX
        index=read(EXCHANGE/'index.json');assert record(EXCHANGE/'contents.json')=={k:index['contents'][k] for k in ('bytes','sha256')}
        assert index['schema_version']==2 and index['producer_root']==contract.BUNDLE_PRODUCER
        value=portable.validate(read(EXCHANGE/'contents.json',64*1024**2))
        assert index['payload_producer_root']==contract.PAYLOAD_PRODUCER==value['producer_root']
        before={name:source_closure(SDK.parent/name) for name in ('0af2f8e0','2afbe214','b80d969b','d23db61e','686dbaf1')}
        actual={}
        for label,base in (('sdk',SDK),('runtime',RUNTIME),('attestation',PACKAGE/'attestation'),('compiler',PACKAGE/'compiler')):
            actual.update({label+'/'+name:row for name,row in portable.functional(portable.inventory(base)).items()})
        assert actual==portable.functional(value['files'])
        template=read(PACKAGE/'attestation/runtime-template.json');assert before['686dbaf1']==template['source_closure']
        recipe_path=PACKAGE/'attestation/diagnostic-contract.json';assert record(recipe_path)==contract.RECIPE
        recipe=read(recipe_path);assert contract.recipe(recipe)==list(contract.TESTS)
        assert memory()['available_physical_bytes']>=12*1024**3
        assert shutil.disk_usage('C:/').free>=64*1024**3+contract.PRIMARY
        assert shutil.disk_usage(Path(r'Y:\Nmsdk-AxoneTimeLearner-Data')).free>=64*1024**3+contract.PRIMARY
        assert not (CENTRAL/'first-native-start.json').exists()
        manifest=contract.remap_runtime(template,sdk=SDK,runtime=RUNTIME,compiler=PACKAGE/'compiler/cl.exe',
            file_record=file_record,producer_record=record(__file__),policy_record=record(OWN/'launch-policy.json'),git_directory=GIT.parent)
        manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
        verify_runtime(manifest)
        for key,value_env in manifest['loader_environment'].items():
            if value_env is None:os.environ.pop(key,None)
            else:os.environ[key]=value_env
        assert Path(sys.modules['Scripts.StructTrain.TimeLearner.windows_process'].__file__).resolve().is_relative_to(SDK)
        assert Path(sys.modules['Scripts.StructTrain.TimeLearner.native_gate'].__file__).resolve().is_relative_to(SDK)
        save(OUT/'runtime.json',manifest);save(OUT/'source-protocol.json',recipe)
        specification=dict(kind='timelearner_native_test_gate',schema_version=7,runtime_manifest=str(OUT/'runtime.json'),
            source_root=str(SDK),expected_test_ids=list(contract.TESTS),maximum_wall_seconds=86400,asan_options='',
            cooperative_runtime_capture=True,process_limits=dict(memory_bytes=8*1024**3,maximum_processes=8),
            worker_lock=str(C/'portable-readiness21-native-worker.lock'),artifact_directories={})
        save(OUT/'gate-specification.json',specification)
        limits=dict(maximum_wall_seconds=86400,maximum_memory_bytes=8*1024**3,maximum_primary_bytes=8*1024**3,
            maximum_log_bytes=16*1024**2,minimum_free_bytes=64*1024**3,guard_poll_seconds=1.)
        guard=OutputBudgetGuard(OUT,OUT/'resource-cancel.json',limits)
        save(OUT/'resource-preflight.json',guard.preflight())
        save(OUT/'preflight.json',dict(kind='axone_portable_readiness364_actual_node_preflight',
            complete=True,producer_root=own['root_commit'],compiled_root=contract.ROOT,
            functional_inventory_verified=True,functional_files=len(actual),functional_inventory_digest=digest_json(actual),
            all_five_axonal_sdks_unchanged=True,source_closure=before['686dbaf1'],all_sdk_modules_from_686=True,
            controller_record=record(__file__),launch_policy_record=record(OWN/'launch-policy.json'),
            runtime_record=record(OUT/'runtime.json'),node_stage_proof_record=stage_record,node_stage_owner_record=owner_record,
            expected_test_ids=list(contract.TESTS),models_executed=False,native21_started=False,full_P8_accepted=False))
        if PREFLIGHT:
            assert not (CENTRAL/'first-native-start.json').exists() and not (CENTRAL/'first-native-claim.json').exists()
            assert before=={name:source_closure(SDK.parent/name) for name in before}
            state.update(complete=True,producer_root=own['root_commit'],controller_record=record(__file__),
                launch_policy_record=record(OWN/'launch-policy.json'),preflight_record=record(OUT/'preflight.json'),
                actual_runtime_verified=True,all_five_axonal_sdks_unchanged=True,models_executed=False)
            return 0
        # A successful real-node preflight is required before the one shared
        # claim is issued. Its raw records remain separate from this Native.
        preflight_owner=read(C/'portable-native364-preflight-owner-01/result.json')
        preflight=read(C/'portable-native364-preflight-01/preflight.json')
        assert preflight_owner['finished'] and preflight_owner['complete'] and natural(preflight_owner['owned_job'])
        assert preflight['controller_record']==record(__file__) and preflight['launch_policy_record']==own['policy_record']
        for name,path in [('owner',C/'portable-native364-preflight-owner-01/result.json'),
                          ('proof',C/'portable-native364-preflight-01/preflight.json')]:
            assert record(path)==own['node_preflight_records'][name]
        claim_path=CENTRAL/'first-native-claim.json';assert record(claim_path)==own['first_claim_record']
        claim=read(claim_path);contract.claim(claim)
        assert claim['producer_root_commit']==own['root_commit'] and claim['launch_policy_record']==own['policy_record']
        assert claim['node_stage_proof_record']==stage_record and claim['node_stage_owner_record']==owner_record
        assert claim['node_preflight_records']==own['node_preflight_records']
        ticket=claim['capacity_admission']['ticket']
        assert ticket['reserved_bytes']==contract.PRIMARY and ticket['attempt_id']=='readiness21-686-n14-01'
        assert ticket['case_id']=='portable_readiness21_full' and ticket['root_commit']==contract.ROOT
        ticket_path=Path(r'Y:\Nmsdk-AxoneTimeLearner-Data\Reservations\MainDisk')/(ticket['attempt_id']+'.json')
        assert record(ticket_path)==claim['capacity_admission']['ticket_record'] and read(ticket_path)==ticket
        save(OUT/'first-native-claim.json',claim);state['first_native_claim_record']=record(OUT/'first-native-claim.json')
        assert state['first_native_claim_record']==record(claim_path)
        launch=dict(kind='axone_first_portable_readiness21_consumed',schema_version=1,execution_node=contract.NODE,
            compiled_root_commit=contract.ROOT,producer_root_commit=own['root_commit'],first_claim_record=record(claim_path),
            node_preflight_record=record(OUT/'preflight.json'),unix_time=time.time(),automatic_native_retry_allowed=False)
        # Exclusive, permanent, shared launch consumption comes before the only backend call.
        # A failed call never permits re-entry, including metadata/postprocessing failures.
        save(CENTRAL/'first-native-start.json',launch);save(OUT/'first-native-start.json',launch)
        state.update(native21_launch_consumed=True,models_executed=None)
        save(OUT/'launch-state.json',state)
        def monitor(sample):
            guard(sample)
            if guard.latest and guard.latest['files']>=1000000:
                guard._stop('primary_file_budget',guard.latest,sample)
        gate=run_native_gate(OUT/'gate-specification.json',OUT/'native-gate',monitor=monitor,cancel_file=guard.cancel)
        state['gate']=gate
        assert record(claim_path)==own['first_claim_record'] and read(CENTRAL/'first-native-start.json')==launch
        assert record(recipe_path)==contract.RECIPE and portable.inventory(RUNTIME)==value['runtime_files']
        assert before=={name:source_closure(SDK.parent/name) for name in before}
        state.update(complete=True,native_checks_passed=gate.get('validity')=='valid' and gate.get('assertion_status')=='passed',
            runtime_fingerprint=manifest['runtime_fingerprint'],all_five_axonal_sdks_unchanged=True)
        if state['native_checks_passed']:state['models_executed']=True
    except Exception:state['error']=traceback.format_exc()
    finally:
        if guard is not None:
            try:save(OUT/'resource-report.json',guard.report())
            except Exception:state['resource_report_error']=traceback.format_exc();state['complete']=False
        state['finished']=True;save(OUT/'result.json',state)
    return 0 if state['complete'] and (PREFLIGHT or state['native_checks_passed']) else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];source();OWNER.mkdir(exist_ok=False)
    state=dict(kind='axone_portable_readiness364_node_preflight_owner' if PREFLIGHT else 'axone_portable_readiness21_owned_node',
        finished=False,complete=False,models_executed=False if PREFLIGHT else None,
        native21_repeated=False,full_P8_accepted=False)
    try:
        with ExitStack() as locks:
            locks.enter_context(exclusive_dispatch(C/'main-peer-queue-node-n14.lock'))
            locks.enter_context(exclusive_dispatch(C/'local-evaluation-admission-worker.lock'))
            assert not OUT.exists() and not (CENTRAL/'first-native-start.json').exists()
            with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],
                output=C/('portable-native364-preflight-job-01' if PREFLIGHT else 'portable-native364-job-01'),
                memory_bytes=(3 if PREFLIGHT else 10)*1024**3,
                maximum_processes=16 if PREFLIGHT else 32,maximum_wall_seconds=1800 if PREFLIGHT else 87000) as owned:job=owned.wait()
            state['owned_job']=job
            if (OUT/'result.json').exists():
                state['native_result_record']=record(OUT/'result.json');actual=read(OUT/'result.json')
                state['models_executed']=actual['models_executed']
                state['complete']=natural(job) and actual['complete'] and (PREFLIGHT or actual['native_checks_passed'])
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
