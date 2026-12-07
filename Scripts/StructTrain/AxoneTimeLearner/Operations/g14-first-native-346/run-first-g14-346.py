"""First Native for g14 after a closed preflight; original models are never replayed."""
import ast
import ctypes
from contextlib import contextmanager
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
import unittest
import uuid

assert socket.gethostname().upper()=='RYZEN7-5825U'
assert sys.version_info[:3]==(3,13,17) and Path(sys.base_prefix).resolve()==Path(r'C:\Projects\nmsdk-axone-tools\python313-3.13.17').resolve()
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
SCIENCE=C/'qualified-science234-source-01'
OWN=C/'g14-first-native346-source-01'
OUT=C/'g14-first-native346-owner-01'
QUAL=C/'g14-first-native346-qualify-01'
CACHE=C/'g14-first-native346-git-01'
GIT=Path(r'C:\Program Files\Git\cmd\git.exe')
NAME='peer-main-b80d969b-g14-n14-01'
LOCAL=Path(r'C:\Projects\nmsdk-axone-staging')/NAME
REGISTRY=C/(NAME+'-first346-01')
ORIGINAL_REGISTRY=C/NAME
CLAIM=C/'peer-main-g14-first-native-continuation-v1.json'
POLICY='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P6-g14-first-native-continuation-v1.json'
PREFIX='Scripts/StructTrain/AxoneTimeLearner/Operations/g14-first-native-346/'
GIB=1024**3;MIB=1024**2
os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never',
    PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0]=[str(OWN),str(SCIENCE),str(SDK),str(SDK/'Scripts/StructTrain/AxoneTimeLearner')]
import first_g14_admission as guard
import peer_main_evaluation as p
import peer_main_group_admission as admission
import qualified_axone_runtime as q
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import GroupReservation
from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import inventory
from Scripts.StructTrain.AxoneTimeLearner.node_group_control import two_memory_samples,enough,copy_closed,memory
from windows_group_coordinator import GroupRun,private_commit_bytes
from node_archive_drive import archive_drive
from shared_archive_reader import SharedArchiveReader


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=MIB
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as stream:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def save(path,value,new=False):
    raw=(json.dumps(value,indent=2,allow_nan=False)+'\n').encode();assert len(raw)<=MIB
    if new:
        with Path(path).open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    else:
        temp=Path(path).with_name(Path(path).name+'.'+uuid.uuid4().hex+'.tmp')
        with temp.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        deadline=time.monotonic()+5
        while True:
            try:os.replace(temp,path);break
            except PermissionError as error:
                if getattr(error,'winerror',None) not in (5,32,33) or time.monotonic()>=deadline:raise
                time.sleep(.025)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def git(*args):
    return subprocess.check_output([str(GIT),'--git-dir='+str(CACHE),*args],creationflags=0x08000000)


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def source(prepare=False):
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    for row in own['files']:assert record(OWN/row['name'])=={k:row[k] for k in ('bytes','sha256')}
    if prepare:
        assert not CACHE.exists()
        subprocess.run([str(GIT),'init','--bare',str(CACHE)],check=True,capture_output=True,creationflags=0x08000000)
        (CACHE/'objects/info/alternates').write_text(str(C/'queue-resume339-git-01/objects')+'\n')
        for row in own['packs']:
            path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
            with path.open('rb') as f:done=subprocess.run([str(GIT),'--git-dir='+str(CACHE),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
    assert git('show',own['root_commit']+':'+PREFIX+Path(__file__).name)==Path(__file__).read_bytes()
    for row in own['files']:
        raw=(OWN/row['name']).read_bytes();assert git('show',own['root_commit']+':'+PREFIX+row['name'])==raw
        if row['name'].endswith('.py'):ast.parse(raw)
    assert git('rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
    policy=json.loads(git('show',own['bin_commit']+':'+POLICY))
    assert policy['kind']=='axone_g14_first_native_continuation_protocol' and policy['compiled_root']==guard.ROOT
    assert policy['worker_count']==10 and policy['qualifier_tests']==18
    assert policy['memory']==dict(aggregate_bytes=13*GIB,coordinator_bytes=512*MIB,minimum_free_bytes=2*GIB,prestart_margin_bytes=128*MIB)
    assert policy['qualification_limits']==dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=3600)
    assert policy['consolidation_limits']==dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=21600)
    assert policy['per_worker_memory_bytes']==1280*MIB and policy['per_native_memory_bytes']==GIB
    assert policy['per_native_wall_seconds']==86400 and policy['per_worker_wall_seconds']==87000
    assert record(SCIENCE/'Run-AxonePeerMainEvaluationGroup.py')==dict(bytes=10914,sha256='8163bde8ca8158f728fbc20190385244aae09896f2c8c95a59d81d7b714cb6a3')
    assert record(LOCAL/'result.json')==dict(bytes=1221,sha256='b4411dff1a0d3f5ce2e60950d8e84a7f9ef1d7f0fe46f0112934242db7165617')
    assert record(ORIGINAL_REGISTRY/'ledger.json')==dict(bytes=115,sha256='85deae0295408dad4f552d3a5ea467613da37145f323bded1431d0a655b630d1')
    assert record(ORIGINAL_REGISTRY/'capability.json')==dict(bytes=748,sha256='ec09642e970f128404b7c0a9504b3641d72bf337978933d7a1ac92c7111c5fb4')
    assert record(C/'peer-main-queue236-node-n14-02'/NAME/'result.json')==dict(bytes=1141,sha256='7f9cc556c7bb9b4674dcf8c221266dd86b0da56d437bda6f76e597ce5d2c0a66')
    assert record(C/'main-peer-queue-executions-v1'/(NAME+'.json'))==dict(bytes=484,sha256='3e780ba305b848d13569d5fbaf67d9f93381fde0a9fa962fb8b13413d12e32d3')
    return own,policy


def volume():
    data=Path(r'Y:\Nmsdk-AxoneTimeLearner-Data').resolve(strict=True)
    verify=load('g14_shared_volume',SDK/'Scripts/StructTrain/AxoneTimeLearner/Run-AxoneMetadataWorker.py').verify_shared_volume
    verify(data);return data,verify


def observation(values,expected,data):
    seen=read(C/'peer-main-queue236-node-n14-02'/NAME/'result.json')
    api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    opening=kernel.OpenProcess;opening.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];opening.restype=api.W.HANDLE
    ctypes.set_last_error(0);handle=opening(0x101000,False,26900);live=False
    if handle:
        try:live=api.identity(handle)['creation_filetime']=='134411425676563182' and api.running(handle)
        finally:api.close(handle)
    else:assert ctypes.get_last_error() in (87,1168),'old_process_query_not_a_confirmed_absence'
    rows=[]
    for path,v in values:
        claim=q.reference(data,v['primary_claim'])
        rows.append(dict(case_id=v['case_id'],attempt_id=v['attempt_id'],
            started_exists=claim.with_suffix('.started.json').exists(),local_native_exists=(LOCAL/'NativeChecks'/v['attempt_id']).exists(),
            central_native_exists=(data/'NativeChecks'/v['attempt_id']).exists(),runtime_verified=True,manifest_verified=True))
    return dict(original=read(LOCAL/'result.json'),old_ledger=read(ORIGINAL_REGISTRY/'ledger.json'),
        old_registry_groups=len(list((ORIGINAL_REGISTRY/'groups').iterdir())),observed_group=seen,
        old_native_directory_exists=(LOCAL/'NativeChecks').exists(),old_group_identity_live=bool(live),
        verified_shared_volume=True,expected_condition_ids=expected,rows=rows)


def qualify():
    QUAL.mkdir(exist_ok=False);state=dict(kind='axone_g14_first_native346_qualification',finished=False,complete=False,models_executed=False)
    try:
        own,policy=source(True);data,verify=volume();exchange=data.parent/'Nmsdk-AxoneTimeLearner-Exchange'
        bundle=exchange/'Control'/NAME;index=read(bundle/'index.json');publication=read(bundle/'publication.json')
        p.publication_valid(publication,index,q.record(bundle/'index.json'))
        plan=read(SDK/(p.BASE+'P6/main-matrix-26x10-v1/plan.json'));expected=plan['groups'][14]['condition_ids']
        assert index['group_ordinal']==14 and index['execution_node']=='RYZEN7-5825U' and index['compiled_root_commit']==p.ROOT==guard.ROOT
        assert len(index['contracts'])==10 and [r['case_id'] for r in index['contracts']]==expected
        before=source_closure(SDK);values=[];context=None;manifests={};inputs={}
        for row in index['contracts']:
            path=bundle/row['filename'];assert record(path)=={k:row[k] for k in ('bytes','sha256')};v=read(path)
            if context is None:context=q.load('main_peers','RYZEN7-5825U',data,v['metadata_pointer'])
            original=read(SDK/v['condition_record']['workspace_path']);decl=read(q.reference(data,v['execution_declaration']));review=read(q.reference(data,v['technical_review']))
            p.contract_valid(v,original,decl,review,plan['groups'][0]['condition_ids'])
            assert v['execution_limits']['maximum_memory_bytes']==GIB and v['execution_limits']['maximum_wall_seconds']==86400
            assert v['case_id']==row['case_id'] and v['execution_node']=='RYZEN7-5825U' and v['runtime_fingerprint']==context['runtime']['runtime_fingerprint']
            for item in v['producer_records']:
                raw=(SCIENCE/Path(item['workspace_path']).name).read_bytes().replace(b'\r\n',b'\n')
                assert p.reference_record(raw,item['workspace_path'])==item
            manifest_path=LOCAL/(v['case_id']+'-runtime.json');manifest=read(manifest_path)
            assert manifest['source_closure']==before==context['runtime']['source_closure'] and manifest['runtime_fingerprint']==v['runtime_fingerprint']
            assert Path(manifest['executable']['path']).parent==LOCAL/'Runtime'/v['case_id'] and inventory(LOCAL/'Runtime'/v['case_id'])==context['files']
            manifests[v['case_id']]=str(manifest_path);inputs[str(manifest_path)]=record(manifest_path)
            values.append((path,v));inputs[str(path)]=record(path)
        seal=load('g14_science_archive',SCIENCE/'Seal-Server15Attempt.py');reader=SharedArchiveReader(data,verify,seal)
        with archive_drive(data,verify):q.numerical_admission(context,data,values[0][1]['numerical_admission_pointer'],reader)
        observed=observation(values,expected,data);admitted=guard.admit(observed);save(QUAL/'guard-inputs.json',observed,True)
        os.environ['AXONE_G14_346_INPUTS']=str(QUAL/'guard-inputs.json')
        tests=load('test_first_g14_admission',OWN/'test_first_g14_admission.py');log=io.StringIO()
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        (QUAL/'source-tests.log').write_text(log.getvalue(),encoding='utf-8')
        state['tests']=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        assert state['tests']==dict(tests_run=18,failures=0,errors=0,skipped=0)
        assert before==source_closure(SDK) and all(record(path)==row for path,row in inputs.items())
        assert guard.admit(observation(values,expected,data))==admitted
        primary=sum(v['execution_limits']['maximum_primary_bytes'] for _,v in values)
        runtime_bytes=sum(row['bytes'] for row in context['files'].values())
        minimum_local=max(32*GIB,max(v['execution_limits']['minimum_free_bytes'] for _,v in values))
        minimum_c=minimum_local+primary+10*runtime_bytes+128*MIB;minimum_archive=64*GIB+primary
        assert shutil.disk_usage('C:/').free>=minimum_c and shutil.disk_usage(data).free>=minimum_archive
        prepared=dict(bundle=str(bundle),values=[dict(path=str(path),value=v) for path,v in values],expected=expected,
            manifests=manifests,source_before=before,files=context['files'],base=str(context['base']),inputs=inputs,
            minimum_local=minimum_local,minimum_c=minimum_c,minimum_archive=minimum_archive)
        save(QUAL/'prepared.json',prepared,True)
        state.update(complete=True,producer_root=own['root_commit'],admission=admitted,prepared=record(QUAL/'prepared.json'),
            original_runtime_copies_reused=True,numerical_admission_verified=True,source_unchanged=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(QUAL/'verification.json',state,True)
    return 0 if state['complete'] else 1


def consolidate():
    own,policy=source();data,_=volume();state=read(OUT/'result.json');prepared=read(QUAL/'prepared.json')
    assert state['all_owned_worker_jobs_closed'] is True and state['archive_drive']['released'] is True
    central=data/'Experiments'/NAME;assert not central.exists()
    assert source_closure(SDK)==prepared['source_before'] and inventory(Path(prepared['base']))==prepared['files']
    for row in prepared['values']:copy_closed(LOCAL/'NativeChecks'/row['value']['attempt_id'],data/'NativeChecks'/row['value']['attempt_id'])
    central.mkdir();copy_closed(REGISTRY,central/'registry')
    shutil.copyfile(LOCAL/'result.json',central/'original-preflight-result.json')
    shutil.copyfile(ORIGINAL_REGISTRY/'capability.json',central/'original-preflight-capability.json')
    shutil.copyfile(ORIGINAL_REGISTRY/'ledger.json',central/'original-preflight-ledger.json')
    for row in prepared['values']:
        path=LOCAL/(row['value']['case_id']+'-runtime.json');shutil.copyfile(path,central/path.name)
    shutil.copyfile(OUT/'memory-before.json',central/'memory-before.json')
    derived=dict(state,kind='axone_peer_main_group_execution',finished=True,group_ordinal=14,
        compiled_root_commit=guard.ROOT,execution_node='RYZEN7-5825U',local_staging_root=str(LOCAL),
        local_staging_is_archive_authority=False,training_repeated=False,original_g00_repeated=False,
        original_preflight_error=read(LOCAL/'result.json')['error'],preflight_continuation_only=True)
    assert source_closure(SDK)==prepared['source_before'] and record(LOCAL/'result.json')==dict(bytes=1221,sha256='b4411dff1a0d3f5ce2e60950d8e84a7f9ef1d7f0fe46f0112934242db7165617')
    save(central/'result.json',derived,True)
    save(Path.cwd()/'verification.json',dict(complete=True,models_executed=False,central_result=dict(path=str(central/'result.json'),**record(central/'result.json'))),True)
    return 0


def main():
    if sys.argv[1:]==['--qualify']:return qualify()
    if sys.argv[1:]==['--consolidate']:return consolidate()
    assert not sys.argv[1:]
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record'];OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_g14_first_native346_owner',finished=False,complete=False,models_executed=False,
        compiled_root_commit=guard.ROOT,producer_root=own['root_commit'],phase='bounded_preflight',
        all_owned_worker_jobs_closed=False,original_negative_result_preserved=True,new_native_retry_allowed=False)
    api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True);current=kernel.GetCurrentProcess
    current.argtypes=[];current.restype=api.W.HANDLE
    state['pid']=os.getpid();state['process_identity']=api.identity(current())
    def update():save(OUT/'result.json',state)
    update();reservation=None;group=None
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--qualify'],output=C/'g14-first-native346-qualify-job-01',
                memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=3600) as worker:
            job=worker.wait()
        proof=read(QUAL/'verification.json');state['qualification_job']=job;update()
        assert natural(job) and proof['complete'] and proof['producer_root']==own['root_commit']
        prepared=read(QUAL/'prepared.json');assert record(QUAL/'prepared.json')==proof['prepared']
        values=[(Path(row['path']),row['value']) for row in prepared['values']];data,verify=volume()
        assert not CLAIM.exists() and not REGISTRY.exists() and not(data/'Experiments'/NAME).exists()
        state.update(phase='waiting_for_memory_and_host_slot',qualification=dict(path=str(QUAL/'verification.json'),**record(QUAL/'verification.json')));update()
        reservation=GroupReservation.create(REGISTRY,C/'local-evaluation-admission-worker.lock',disk_capacity_bytes=128*MIB,
            memory_capacity_bytes=13*GIB,coordinator_memory_bytes=512*MIB,minimum_free_memory_bytes=2*GIB,
            minimum_free_disk_bytes=prepared['minimum_local'],maximum_workers=10,local_control_root=C)
        deadline=time.monotonic()+86400
        while True:
            assert time.monotonic()<deadline,'prestart_wait_limit_no_native_started'
            sample=memory();state['last_memory']=sample
            if sample['available_physical_bytes']>=15*GIB+128*MIB:
                try:reservation.__enter__();break
                except OSError:pass
            update();time.sleep(5)
        assert all(record(path)==row for path,row in prepared['inputs'].items())
        assert shutil.disk_usage('C:/').free>=prepared['minimum_c'] and shutil.disk_usage(data).free>=prepared['minimum_archive']
        assert guard.admit(observation(values,prepared['expected'],data))==proof['admission']
        samples=two_memory_samples();assert all(enough(s) for s in samples)
        save(OUT/'memory-before.json',samples,True);workers=[];specifications={}
        for i,(path,v) in enumerate(values):
            case=v['case_id'];limits=v['execution_limits']
            workers.append(dict(case_id=case,python=sys.executable,entry=str(SCIENCE/'Run-AxonePeerMainEvaluationWorker.py'),
                arguments=['--contract',str(path),'--local-data',str(LOCAL),'--runtime-manifest',prepared['manifests'][case],
                    '--native-group-ticket','../native-'+str(i)+'.json'],memory_bytes=1280*MIB,maximum_processes=8,maximum_wall_seconds=limits['maximum_wall_seconds']+600))
            specifications[case]=dict(source_root=str(SDK),source_root_commit=p.ROOT,data_root=str(LOCAL),
                archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',runtime=str(LOCAL/'Runtime'/case),protocol=str(SDK/admission.INDEX),
                test_id=v['expected_test_ids'][0],output=str(LOCAL/'NativeChecks'/v['attempt_id']),memory_bytes=limits['maximum_memory_bytes'],wall_seconds=limits['maximum_wall_seconds'])
        def before_workers(r,m):
            for _,v in values:assert inventory(LOCAL/'Runtime'/v['case_id'])==prepared['files']
            admission.prepare_tickets(r,m,specifications)
            assert guard.admit(observation(values,prepared['expected'],data))==proof['admission']
            assert all(enough(s) for s in two_memory_samples()) and private_commit_bytes(r.api)<=512*MIB
            claim=dict(proof['admission'],producer_root=own['root_commit'],created_utc_unix_ns=time.time_ns(),
                qualification=dict(path=str(QUAL/'verification.json'),**record(QUAL/'verification.json')),fresh_registry=str(REGISTRY),group_id=m['group_id'])
            save(CLAIM,claim,True);shutil.copyfile(CLAIM,REGISTRY/'continuation-claim.json')
            shutil.copyfile(QUAL/'verification.json',REGISTRY/'continuation-admission.json')
            shutil.copyfile(QUAL/'guard-inputs.json',REGISTRY/'original-no-start-observations.json')
            state.update(phase='first_ten_native_dispatch',models_executed=None,continuation_claim=dict(path=str(CLAIM),**record(CLAIM)));update()
        with archive_drive(data,verify) as mapping:
            with GroupRun(reservation,workers,128*MIB,before_workers=before_workers) as group:
                state['group_result']=group.wait()
        state.update(all_owned_worker_jobs_closed=state['group_result']['all_owned_worker_jobs_closed'],archive_drive=mapping)
        assert state['all_owned_worker_jobs_closed'] is True and mapping['released'] is True
        outcomes=[read(LOCAL/'NativeChecks'/v['attempt_id']/'result.json') for _,v in values]
        state['complete']=all(row['native_checks_passed'] is True for row in outcomes) and state['group_result']['all_workers_completed'] is True
        state.update(phase='closed_native_consolidation_pending',registry_directory=str(REGISTRY));update()
        reservation.__exit__();reservation=None
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--consolidate'],output=C/'g14-first-native346-consolidate-job-01',
                memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=21600) as worker:
            job=worker.wait()
        state['consolidation_job']=job;assert natural(job)
        state.update(consolidated=True,phase='first_native_closed_consolidated_poller_resume_required')
    except Exception:
        state['error']=traceback.format_exc();state['complete']=False
        if group is not None and group.finished:state.update(group_result=group.result,all_owned_worker_jobs_closed=group.result['all_owned_worker_jobs_closed'])
    finally:
        if reservation is not None:reservation.__exit__()
        state['finished']=True;update()
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
