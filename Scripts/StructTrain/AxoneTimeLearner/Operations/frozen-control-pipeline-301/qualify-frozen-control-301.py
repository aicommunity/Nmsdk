"""Readmit the SDK file_record interface with a real bounded Windows Job request."""
import ast
import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'frozen-control301-source-01';REVIEW=D/'Reviews/frozen-control301-source-01';OWNER=C/'frozen-control301-source-owner-01'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(SDK),str(SDK/SCRIPTS)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as f:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,allow_nan=False)+'\n').encode();assert len(raw)<=1024**2
    with Path(path).open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def natural(job):return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def probe():
    assert len(sys.argv)==5 and sys.argv[1]=='--sequence-owner' and sys.argv[3]=='--expected-sequence-root'
    request=read(Path.cwd()/'request.json');identity=read(Path.cwd()/'owned-process.json')
    module=load('probe301_pipeline',REVIEW/'source'/SCRIPTS/'frozen_m4_control_pipeline.py')
    api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    opening=kernel.OpenProcess;opening.argtypes=[api.W.DWORD,api.W.BOOL,api.W.DWORD];opening.restype=api.W.HANDLE
    process=opening(0x101000,False,os.getpid());api.check(process)
    open_job=kernel.OpenJobObjectW;open_job.argtypes=[api.W.DWORD,api.W.BOOL,api.W.LPCWSTR];open_job.restype=api.W.HANDLE
    job=None
    try:
        job=open_job(4,False,identity['job_name']);api.check(job);actual=api.identity(process);limits=api.limits(job)
        belongs=api.W.BOOL();api.check(api.in_job(process,job,ctypes.byref(belongs)));assert bool(belongs.value)
        expected=file_record(Path(__file__))
        assert request['entry']==expected and set(expected)=={'path','sha256','size'}
        module.validate_outer_envelope(request,identity,actual,limits,os.getpid(),os.getppid(),Path(sys.argv[2]),sys.argv[4],expected)
        bad=dict(request);bad['entry']=dict(path=expected['path'],sha256=expected['sha256'],bytes=expected['size'])
        try:module.validate_outer_envelope(bad,identity,actual,limits,os.getpid(),os.getppid(),Path(sys.argv[2]),sys.argv[4],expected);raise RuntimeError('old bytes schema accepted')
        except ValueError:pass
        save(Path.cwd()/'verification.json',dict(complete=True,models_executed=False,actual_kernel_job_membership_verified=True,
            actual_limits=limits,actual_process=actual,pid=os.getpid(),parent_pid=os.getppid(),sdk_entry_record=expected,
            actual_sdk_request_accepted=True,old_bytes_descriptor_rejected=True))
    finally:
        if job:api.close(job)
        api.close(process)
    return 0


def worker():
    REVIEW.mkdir(exist_ok=False)
    state=dict(kind='axone_frozen_control301_sdk_entry_readmission',finished=False,complete=False,models_executed=False,
        old_boundary_tests_repeated=False,old_outer_tests_repeated=False,compiler_repeated=False,physical_1plus10_qualified=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
        package=own['pack'];path=C/package['name'];assert record(path)=={k:package[k] for k in ('bytes','sha256')}
        with path.open('rb') as f:done=subprocess.run([str(GIT),'-C',str(CACHE),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0
        before={n:source_closure(SDK.parent/n) for n in ('2d04abb4','4429c5d8','3fad7436','732244a2','ce7def2e')}
        old_path=D/'Reviews/frozen-control298-source-01/verification.json';old=read(old_path);owner=read(C/'frozen-control298-source-owner-01/result.json')
        assert old['finished'] and old['complete'] and old['producer_root']=='4262eac2ec9e4948c3b96d2bf908b0d8e8487b10'
        assert old['source_tests']==dict(tests_run=11,failures=0,errors=0,skipped=0) and owner['finished'] and owner['complete'] and natural(owner['owned_job'])
        assert owner['verification']==dict(path=str(old_path),**record(old_path))
        old_driver=D/'Reviews/frozen-control298-source-01/source'/SCRIPTS/'frozen_m4_control_pipeline.py'
        old_raw=subprocess.check_output([str(GIT),'-C',str(CACHE),'show',old['producer_root']+':'+SCRIPTS+'frozen_m4_control_pipeline.py'],creationflags=0x08000000)
        assert old_raw==old_driver.read_bytes()
        source=REVIEW/'source';rows=[]
        for workspace in own['files']:
            raw=subprocess.check_output([str(GIT),'-C',str(CACHE),'show',own['root_commit']+':'+workspace],creationflags=0x08000000)
            path=source/workspace;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);ast.parse(raw)
            rows.append(dict(workspace_path=workspace,**record(path)))
        current=source/SCRIPTS/'frozen_m4_control_pipeline.py';text=current.read_text();tree=ast.parse(text);prior_tree=ast.parse(old_raw)
        def find(tree,name):return next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
        for name in ('boundary','validate_outer_envelope','preflight','execution_context','configuration'):
            assert ast.dump(find(tree,name),include_attributes=False)==ast.dump(find(prior_tree,name),include_attributes=False)
        normalized=ast.parse(text.replace('file_record(Path(__file__))','dict(path=str(Path(__file__).resolve()),**record(__file__))'))
        assert ast.dump(find(normalized,'require_outer_envelope'),include_attributes=False)==ast.dump(find(prior_tree,'require_outer_envelope'),include_attributes=False)
        assert ast.dump(find(ast.parse(text.replace('frozen-control301','frozen-control298')),'execute'),include_attributes=False)==ast.dump(find(prior_tree,'execute'),include_attributes=False)
        module=load('qualified301_pipeline',current)
        preflight,_,_,_=module.preflight();save(REVIEW/'launch.json',module.configuration(own['root_commit']))
        failed=C/'native-sequence300-controller-owner-01/result.json';failed_record=record(failed);failure=read(failed)
        assert failure['finished'] and failure['complete'] is False and failure['owned_job']['all_processes_closed'] and not failure['owned_job']['descendants_terminated']
        failed_request=read(D/'Reviews/native-sequence300-controller-job-01/request.json')
        assert failed_request['entry']==file_record(Path(failed_request['entry']['path'])) and 'size' in failed_request['entry'] and 'bytes' not in failed_request['entry']
        fixture=REVIEW/'fixture-sequence-owner.json';save(fixture,dict(kind='read_only_envelope_fixture_not_a_native_sequence',models_executed=False))
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--sequence-owner',str(fixture),'--expected-sequence-root',own['root_commit']],
            output=REVIEW/'actual-envelope-job',memory_bytes=24*1024**3,maximum_processes=64,maximum_wall_seconds=48000) as owned:job=owned.wait()
        actual=read(REVIEW/'actual-envelope-job/verification.json');assert natural(job) and actual['complete'] and actual['actual_sdk_request_accepted'] and actual['old_bytes_descriptor_rejected']
        assert before=={n:source_closure(SDK.parent/n) for n in before} and record(failed)==failed_record
        state.update(complete=True,producer_root=own['root_commit'],pipeline_source_accepted=True,source_records=rows,
            inherited_boundary_and_eleven_fault_checks_unchanged=True,retained_outer_tests=old['source_tests'],
            retained_tests_origin=dict(path=str(old_path),**record(old_path)),preflight=preflight,launch=record(REVIEW/'launch.json'),
            actual_envelope_owned_job=job,actual_envelope=actual,old_bytes_schema_rejected=True,all_five_sdks_unchanged=True,
            retained_controller_failure=dict(path=str(failed),**failed_record),physical_attempts_unchanged=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(REVIEW/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    if sys.argv[1:]:return probe()
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record'];OWNER.mkdir(exist_ok=False)
    state=dict(kind='axone_frozen_control301_source_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/frozen-control301-source-job-01',
            memory_bytes=3*1024**3,maximum_processes=64,maximum_wall_seconds=1800) as owned:job=owned.wait()
        proof=read(REVIEW/'verification.json');state.update(owned_job=job,verification=dict(path=str(REVIEW/'verification.json'),**record(REVIEW/'verification.json')))
        assert natural(job) and proof['finished'] and proof['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
