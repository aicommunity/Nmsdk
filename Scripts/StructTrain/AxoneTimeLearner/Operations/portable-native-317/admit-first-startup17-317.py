"""Qualify the published controller and reserve one permanent first Native17."""
import ast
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
import traceback
import unittest
import uuid

assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\d23db61e');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'portable-native317-admission-source-01';OWNER=C/'portable-native317-admission-owner-01'
OUT=D/'Reviews/portable-native317-admission-01';ATTEMPT=D/'NativeChecks/startup17-d23-n14-01'
PERMANENT=C/'portable-startup17-first-native-claim.json'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path.insert(0,str(SDK))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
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


def git(repo,*args):
    return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_portable_startup17_first_admission',finished=False,complete=False,models_executed=False,
        native17_started=False,full_P8_accepted=False,claim_created=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record'];ast.parse(Path(__file__).read_bytes())
        for item in own['packs']:
            path=C/item['name'];assert record(path)=={k:item[k] for k in ('bytes','sha256')}
            with path.open('rb') as stream:done=subprocess.run([str(GIT),'-C',str(CACHE/item['repository']),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        assert git(CACHE,'show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
        before=source_closure(SDK);tools=OUT/'tools';tools.mkdir()
        for name in ('portable_startup17_native.py','portable_startup17.py','test_portable_startup17_native.py','Seal-Server15Attempt.py'):
            raw=git(CACHE,'show',own['root_commit']+':Scripts/StructTrain/AxoneTimeLearner/'+name);ast.parse(raw);(tools/name).write_bytes(raw)
        controller_name='Scripts/StructTrain/AxoneTimeLearner/Operations/portable-native-317/run-node-startup17-317.py'
        raw=git(CACHE,'show',own['root_commit']+':'+controller_name);ast.parse(raw);(tools/'run-node-startup17-317.py').write_bytes(raw)
        assert record(tools/'run-node-startup17-317.py')==own['controller_record']
        sys.path.insert(0,str(tools));contract=load('portable_startup17_native',tools/'portable_startup17_native.py')
        fixtures=OUT/'fixtures';fixtures.mkdir();os.environ['AXONE_PORTABLE_NATIVE_FIXTURES']=str(fixtures)
        tests=load('test_portable_startup17_native',tools/'test_portable_startup17_native.py');stream=io.StringIO()
        result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        (OUT/'source-tests.log').write_text(stream.getvalue());assert result.testsRun==12 and not(result.failures or result.errors or result.skipped)
        policy_path=OUT/'launch-policy.json'
        policy_path.write_bytes(git(CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path']))
        assert record(policy_path)==own['policy_record'];policy=read(policy_path)
        assert policy['kind']=='axone_first_portable_startup17_launch' and policy['schema_version']==1
        assert policy['compiled_root_commit']==contract.ROOT and policy['execution_node']==contract.NODE
        assert policy['controller_record']==own['controller_record'] and policy['expected_test_ids']==list(contract.TESTS)
        assert policy['original_recipe_record']==contract.RECIPE and policy['bundle_index_record']==contract.INDEX
        assert policy['native_limits']==dict(maximum_wall_seconds=86400,maximum_memory_bytes=8*1024**3,maximum_primary_bytes=8*1024**3)
        assert policy['owner_limits']==dict(maximum_wall_seconds=87000,maximum_memory_bytes=10*1024**3,maximum_processes=32)
        assert policy['automatic_native_retry_allowed'] is False
        stage_proof=tools/'node-stage-verification.json';stage_owner=tools/'node-stage-owner.json'
        for name,path in (('node-stage-verification.json',stage_proof),('node-stage-owner.json',stage_owner)):
            path.write_bytes(git(CACHE,'show',own['root_commit']+':Docs/StructTrain/AxoneTimeLearner/Attempts/portable-native-316/'+name))
        assert record(stage_proof)==dict(bytes=2426,sha256='41cbce9149e6d02d58b02e2be049009ff3b95e71d700455e7c7df9369090f287')
        assert record(stage_owner)==dict(bytes=1226,sha256='3dc8be5ac48a18cb1a65186ffc2539d634ad4f04bd484a356055bc3e86a9b2e7')
        assert read(stage_proof)['complete'] and read(stage_owner)['complete'] and natural(read(stage_owner)['owned_job'])
        proof=D/'Reviews/portable-native316-source-01/verification.json';proof_owner=C/'portable-native316-owner-01/result.json'
        assert record(proof)==dict(bytes=645,sha256='98eebf23bf419424cc32a2ff1b0c97a4d0406ff0eb9aba264bc35d1b3aacce36')
        assert read(proof)['complete'] and read(proof_owner)['complete'] and natural(read(proof_owner)['owned_job'])
        marker=read(D/'archive.root.json');assert marker['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and marker['volume_serial']=='CC129017'
        registry=Path(policy['capacity_policy']['registry_directory'])
        assert registry==C/'bound-runtime-control-primary-capacity-v1'
        assert record(registry/'capability.json')==policy['capacity_policy']['capability_record']
        pool=DiskCapacity(registry);assert Path(pool.capability['disk_root'])==D and pool.capability['storage_id']==marker['archive_id']
        with pool.transaction() as db:quantity=pool.quantities(db)
        assert quantity['capacity_bytes']-quantity['reserved_bytes']-quantity['committed_bytes']>=contract.PRIMARY
        assert shutil.disk_usage(D).free>=64*1024**3+contract.PRIMARY and before==source_closure(SDK)
        with exclusive_dispatch(C/'portable-startup17-claim-admission.lock'):
            assert not PERMANENT.exists() and not ATTEMPT.exists()
            assert not (D/'Seals/startup17-d23-n14-01').exists()
            ticket=pool.reserve('startup17-d23-n14-01','portable_startup17_full',contract.ROOT,contract.PRIMARY,uuid.uuid4().hex)
            admission=pool.admit(ticket,case_id='portable_startup17_full',root_commit=contract.ROOT,
                storage_id=marker['archive_id'],minimum_bytes=contract.PRIMARY)
            claim=dict(kind='axone_first_portable_startup17_claim',schema_version=1,compiled_root_commit=contract.ROOT,
                execution_node=contract.NODE,expected_test_ids=list(contract.TESTS),selected_test_id=None,
                maximum_wall_seconds=86400,maximum_memory_bytes=8*1024**3,maximum_primary_bytes=8*1024**3,
                original_recipe_record=contract.RECIPE,bundle_index_record=contract.INDEX,automatic_native_retry_allowed=False,
                producer_root_commit=own['root_commit'],launch_policy_record=record(policy_path),capacity_admission=admission,
                node_stage_proof_record=record(stage_proof),node_stage_owner_record=record(stage_owner),source_qualification_record=record(proof),
                permanent_registry_path=str(PERMANENT),central_attempt_path=str(ATTEMPT),node_attempt_path=policy['node_output'])
            contract.claim(claim);save(PERMANENT,claim);ATTEMPT.mkdir(exist_ok=False);save(ATTEMPT/'first-native-claim.json',claim)
            assert record(PERMANENT)==record(ATTEMPT/'first-native-claim.json')
        state.update(complete=True,claim_created=True,claim_path=str(ATTEMPT/'first-native-claim.json'),first_claim_record=record(PERMANENT),
            producer_root=own['root_commit'],quantity_capacity_before=quantity,capacity_admission=admission,
            source_checks=dict(tests_run=12,failures=0,errors=0,skipped=0),node_controller_syntax_verified=True,compiled_sdk_unchanged=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_portable_startup17_admission_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/portable-native317-admission-job-01',
            memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=600) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        assert natural(job) and read(OUT/'verification.json')['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
