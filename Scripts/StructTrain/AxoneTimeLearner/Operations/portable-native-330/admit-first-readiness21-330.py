"""Qualify and reserve the first whole readiness21; never repeat d23/17."""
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
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'portable-native330-admission-source-01';OWNER=C/'portable-native330-admission-owner-01'
OUT=D/'Reviews/portable-native330-admission-01';ATTEMPT=D/'NativeChecks/readiness21-686-n14-01'
PERMANENT=C/'portable-readiness21-first-native-claim.json'
EXCHANGE=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Readiness21\326-02')
PREFIX='Scripts/StructTrain/AxoneTimeLearner/'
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
    with path.open('rb') as f:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw)<=1024**2
    with Path(path).open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module


def git(repo,*args):
    return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def worker():
    OUT.mkdir(exist_ok=False);state=dict(kind='axone_portable_readiness21_first_admission',finished=False,complete=False,models_executed=False,
        native21_started=False,old_native17_repeated=False,full_P8_accepted=False,claim_created=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record'];ast.parse(Path(__file__).read_bytes())
        for item in own['packs']:
            path=C/item['name'];assert record(path)=={k:item[k] for k in ('bytes','sha256')}
            with path.open('rb') as f:done=subprocess.run([str(GIT),'-C',str(CACHE/item['repository']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        assert git(CACHE,'show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
        before=source_closure(SDK);tools=OUT/'tools';tools.mkdir()
        for name in ('portable_readiness21_native.py','portable_readiness21.py','test_portable_readiness21_native.py','Seal-Server15Attempt.py'):
            raw=git(CACHE,'show',own['root_commit']+':'+PREFIX+name);ast.parse(raw);(tools/name).write_bytes(raw)
        controller=PREFIX+'Operations/portable-native-330/run-node-readiness21-330.py'
        raw=git(CACHE,'show',own['root_commit']+':'+controller);ast.parse(raw);(tools/'run-node-readiness21-330.py').write_bytes(raw)
        assert record(tools/'run-node-readiness21-330.py')==own['controller_record']
        sys.path.insert(0,str(tools));contract=load('portable_readiness21_native',tools/'portable_readiness21_native.py')
        assert before['root']['head']==contract.ROOT
        fixtures=OUT/'fixtures';fixtures.mkdir();os.environ['AXONE_PORTABLE_NATIVE_FIXTURES']=str(fixtures)
        tests=load('test_portable_readiness21_native',tools/'test_portable_readiness21_native.py');stream=io.StringIO()
        result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        (OUT/'source-tests.log').write_text(stream.getvalue());assert result.testsRun==14 and not(result.failures or result.errors or result.skipped)
        policy_path=OUT/'launch-policy.json'
        policy_path.write_bytes(git(CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path']))
        assert record(policy_path)==own['policy_record'];policy=read(policy_path)
        assert policy['kind']=='axone_first_portable_readiness21_launch' and policy['schema_version']==1
        assert policy['compiled_root_commit']==contract.ROOT and policy['execution_node']==contract.NODE
        assert policy['controller_record']==own['controller_record'] and policy['expected_test_ids']==list(contract.TESTS)
        assert policy['original_recipe_record']==contract.RECIPE and policy['bundle_index_record']==contract.INDEX
        assert policy['native_limits']==dict(maximum_wall_seconds=86400,maximum_memory_bytes=8*1024**3,maximum_primary_bytes=8*1024**3)
        assert policy['owner_limits']==dict(maximum_wall_seconds=87000,maximum_memory_bytes=10*1024**3,maximum_processes=32)
        assert policy['automatic_native_retry_allowed'] is False
        for name in ('node-stage-verification.json','node-stage-owner.json'):
            path=tools/name
            path.write_bytes(git(CACHE,'show',own['root_commit']+':Docs/StructTrain/AxoneTimeLearner/Attempts/portable-readiness-326/'+name))
            assert record(path)==own['node_stage_records'][name]
        stage_proof,stage_owner=tools/'node-stage-verification.json',tools/'node-stage-owner.json'
        stage,owner=read(stage_proof),read(stage_owner)
        assert stage['finished'] and stage['complete'] and stage['complete_functional_inventory_verified'] and stage['stage_is_not_native_admission']
        assert stage['compiled_root']==contract.ROOT and stage['bundle_producer_root']=='82d3d59d69e0dd59f4b81cc4d45fd2b0c29feb74'
        assert stage['index_record']==contract.INDEX and stage['all_four_previous_axonal_sdks_unchanged'] is True
        assert owner['finished'] and owner['complete'] and natural(owner['owned_job'])
        assert record(EXCHANGE/'index.json')==contract.INDEX
        assert read(EXCHANGE/'index.json')['producer_root']==contract.BUNDLE_PRODUCER
        bundle_proof=D/'Reviews/portable-readiness331-bundle-01/verification.json'
        bundle_owner=C/'portable-readiness331-owner-01/result.json'
        bp,bo=read(bundle_proof),read(bundle_owner)
        assert bp['finished'] and bp['complete'] and bp['all_eight_sdks_unchanged'] and bp['producer_root']=='82d3d59d69e0dd59f4b81cc4d45fd2b0c29feb74'
        assert bo['finished'] and bo['complete'] and natural(bo['owned_job'])
        assert bo['verification']==dict(path=str(bundle_proof),**record(bundle_proof))
        artifact=D/'Reviews/packet-readiness324-artifacts-01/verification.json'
        assert record(artifact)==dict(bytes=11218,sha256='eff6016d7b5b6a739e456f808ed2f4e04fa2426009152e895b9b17cb2279859f')
        assert read(artifact)['complete']
        marker=read(D/'archive.root.json');assert marker['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and marker['volume_serial']=='CC129017'
        registry=Path(policy['capacity_policy']['registry_directory'])
        assert registry==C/'bound-runtime-control-primary-capacity-v1'
        assert record(registry/'capability.json')==policy['capacity_policy']['capability_record']
        pool=DiskCapacity(registry);assert Path(pool.capability['disk_root'])==D and pool.capability['storage_id']==marker['archive_id']
        with pool.transaction() as db:quantity=pool.quantities(db)
        assert quantity['capacity_bytes']-quantity['reserved_bytes']-quantity['committed_bytes']>=contract.PRIMARY
        assert shutil.disk_usage(D).free>=64*1024**3+contract.PRIMARY and before==source_closure(SDK)
        with exclusive_dispatch(C/'portable-readiness21-claim-admission.lock'):
            assert not PERMANENT.exists() and not ATTEMPT.exists() and not (D/'Seals/readiness21-686-n14-01').exists()
            ticket=pool.reserve('readiness21-686-n14-01','portable_readiness21_full',contract.ROOT,contract.PRIMARY,uuid.uuid4().hex)
            admission=pool.admit(ticket,case_id='portable_readiness21_full',root_commit=contract.ROOT,storage_id=marker['archive_id'],minimum_bytes=contract.PRIMARY)
            claim=dict(kind='axone_first_portable_readiness21_claim',schema_version=1,compiled_root_commit=contract.ROOT,
                execution_node=contract.NODE,expected_test_ids=list(contract.TESTS),selected_test_id=None,
                maximum_wall_seconds=86400,maximum_memory_bytes=8*1024**3,maximum_primary_bytes=8*1024**3,
                original_recipe_record=contract.RECIPE,bundle_index_record=contract.INDEX,automatic_native_retry_allowed=False,
                producer_root_commit=own['root_commit'],launch_policy_record=record(policy_path),capacity_admission=admission,
                node_stage_proof_record=record(stage_proof),node_stage_owner_record=record(stage_owner),
                artifact_proof_record=record(artifact),bundle_proof_record=record(bundle_proof),
                permanent_registry_path=str(PERMANENT),central_attempt_path=str(ATTEMPT),node_attempt_path=policy['node_output'])
            contract.claim(claim);save(PERMANENT,claim);ATTEMPT.mkdir(exist_ok=False);save(ATTEMPT/'first-native-claim.json',claim)
            assert record(PERMANENT)==record(ATTEMPT/'first-native-claim.json')
        state.update(complete=True,claim_created=True,claim_path=str(ATTEMPT/'first-native-claim.json'),first_claim_record=record(PERMANENT),
            producer_root=own['root_commit'],quantity_capacity_before=quantity,capacity_admission=admission,
            source_checks=dict(tests_run=14,failures=0,errors=0,skipped=0),node_controller_syntax_verified=True,compiled_sdk_unchanged=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_portable_readiness21_admission_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/portable-native330-admission-job-01',
            memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=900) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        assert natural(job) and read(OUT/'verification.json')['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
