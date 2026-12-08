"""Independently observe the first actual396 Native with a read-only handle.

No Native start/retry, Job assignment of observed processes or termination.
Only this Python observer belongs to its own bounded OwnedWorker Job.
"""
import ast
from datetime import datetime,timezone
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import traceback
import unittest

assert socket.gethostname().upper()=='AQUA3060'
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1';CACHE=C.parent/'nmsdk-axone-timelearner'
QUALIFY='--qualify' in sys.argv[1:]
TAG='native396-witness404-qualification' if QUALIFY else 'native396-witness404'
OWN=C/(TAG+'-source-01');OWNER=C/(TAG+'-owner-01');OUT=D/'Reviews'/(TAG+'-01')
ATTEMPT='joint-cal-own-feedback23-backend395-9475c9f5-n15-01'
NATIVE=D/'NativeChecks'/ATTEMPT
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0]=[str(OWN),str(SDK)]
from native_test_extension import git,read,record,save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref):
    assert record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')}
    return read(ref['path'])


def declaration():
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    for package in own['packs']:
        path=OWN/package['name'];assert record(path)=={k:package[k] for k in ('bytes','sha256')}
        with path.open('rb') as stream:
            done=subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],
                stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    assert Path(__file__).read_bytes()==git(GIT,CACHE,'show',own['root_commit']+':'+own['workspace_path'])
    for row in own['files']:
        path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
        assert path.read_bytes()==git(GIT,CACHE,'show',own['root_commit']+':'+row['workspace_path'])
        if path.suffix=='.py':ast.parse(path.read_bytes(),filename=str(path))
    assert git(GIT,CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
    assert record(OWN/'protocol.json')==own['policy_record']
    assert (OWN/'protocol.json').read_bytes()==git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path'])
    policy=read(OWN/'protocol.json')
    assert policy['kind']=='axone_native396_live_kernel_witness_protocol' and policy['schema_version']==1
    assert policy['attempt_id']==ATTEMPT and policy['original_worker_pid']==17860
    assert policy['original_worker_creation_filetime']=='134412325386635700'
    assert policy['models_allowed'] is False and policy['compiler_allowed'] is False
    assert policy['native_retry_allowed'] is False and policy['full_P8_accepted'] is False
    assert policy['access_mask']==0x101000 and policy['poll_milliseconds']==200
    assert policy['maximum_wait_seconds']==172800
    assert policy['qualification_limits']==dict(memory_bytes=256*1024**2,maximum_processes=8,maximum_wall_seconds=900)
    assert policy['observation_limits']==dict(memory_bytes=256*1024**2,maximum_processes=8,maximum_wall_seconds=174600)
    runtime=bound(policy['runtime_manifest'])
    assert runtime['runtime_fingerprint']==policy['runtime_fingerprint']=='72fa63d5c109ebad9565a4d96ca8c5dd8e1ba1d730868fb04e15786bcb449972'
    exe=runtime['executable'];assert record(exe['path'])==dict(bytes=exe['size'],sha256=exe['sha256'])
    if QUALIFY:
        assert policy['source_only'] is True and policy['observation_allowed'] is False
    else:
        assert policy['source_only'] is False and policy['observation_allowed'] is True
        owner=bound(policy['qualification_owner']);proof=bound(policy['qualification_proof'])
        assert owner['finished'] and owner['complete'] and natural(owner['owned_job'])
        assert owner['verification']==policy['qualification_proof'] and proof['complete']
        assert proof['source_tests']==dict(tests_run=8,failures=0,errors=0,skipped=0)
        assert proof['actual_self_kernel_sample_verified'] and proof['actual_original_worker_live_read_only']
        assert proof['entry_record']==record(__file__) and proof['module_record']==record(OWN/'native_kernel_witness.py')
    return own,policy,runtime


def progress(value):
    raw=(json.dumps(value,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw)<=16384
    target=OUT/'progress.next.json'
    with target.open('wb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    target.replace(OUT/'progress.json')


def qualify(module,policy):
    tests=load('native_kernel_witness_tests404',OWN/'test_native_kernel_witness.py')
    with (OUT/'tests.stderr.log').open('x',encoding='utf-8') as stream:
        result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
    counts=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
    assert counts==dict(tests_run=8,failures=0,errors=0,skipped=0)
    with module.ReadOnlyProcess(os.getpid()) as current:
        first=current.sample();second=current.sample()
        assert first==second and module.path(first['executable'])==module.path(str(Path(sys.executable).resolve()))
    with module.ReadOnlyProcess(policy['original_worker_pid']) as original:
        observed=original.sample()
        assert observed['creation_filetime']==policy['original_worker_creation_filetime']
    return dict(source_tests=counts,actual_self_kernel_sample_verified=True,
        actual_original_worker_live_read_only=True,self_kernel_identity=first,original_worker_identity=observed,
        entry_record=record(__file__),module_record=record(OWN/'native_kernel_witness.py'),
        actual_native_identity_observed=False,witness_created=False)


def observe(module,policy,runtime):
    identity_path=NATIVE/'native-gate/process/owned-process.json'
    started=time.monotonic();next_progress=started
    with module.ReadOnlyProcess(policy['original_worker_pid']) as original:
        worker=original.sample();assert worker['creation_filetime']==policy['original_worker_creation_filetime']
        while True:
            if identity_path.is_file():
                before=record(identity_path);identity=read(identity_path)
                with module.ReadOnlyProcess(identity['pid']) as native:
                    observed=native.sample();module.match_observation(observed,identity,runtime)
                    assert record(identity_path)==before
                    value=module.witness(observed,identity,runtime,attempt_id=ATTEMPT,
                        identity_record=dict(path=str(identity_path),**before),
                        observer_record=dict(path=str(Path(__file__)),**record(__file__)))
                    # The immutable record describes this actual live sample, not future execution.
                    save(OUT/'kernel-witness.json',value)
                return dict(actual_native_identity_observed=True,witness_created=True,
                    native_identity=dict(pid=observed['pid'],creation_filetime=observed['creation_filetime'],
                                         executable=observed['executable']),
                    witness=dict(path=str(OUT/'kernel-witness.json'),**record(OUT/'kernel-witness.json')))
            assert time.monotonic()-started<policy['maximum_wait_seconds'],'observer_wait_expired_no_native_retry'
            if time.monotonic()>=next_progress:
                progress(dict(phase='waiting_for_original396_native_identity',original_worker=worker,
                    elapsed_seconds=time.monotonic()-started,observed_utc=datetime.now(timezone.utc).isoformat(),
                    observed_processes_not_adopted=True,models_executed_by_observer=False))
                next_progress=time.monotonic()+10
            if original.wait(policy['poll_milliseconds']):
                # Check once more for an already-created record; never infer execution from absence.
                assert identity_path.is_file(),'original_worker_closed_before_live_native_observation'


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(complete=False,models_executed=False,compiler_executed=False,native_repeated=False,
               qualification_only=QUALIFY,full_P8_accepted=False)
    try:
        own,policy,runtime=declaration();before=source_closure(SDK)
        module=load('native_kernel_witness',OWN/'native_kernel_witness.py')
        state.update(qualify(module,policy) if QUALIFY else observe(module,policy,runtime))
        assert source_closure(SDK)==before
        state.update(complete=True,producer_root=own['root_commit'],base_sdk_unchanged=True)
    except Exception:
        state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] in (['--worker'],['--worker','--qualify']):return worker()
    assert sys.argv[1:] in ([],['--qualify'])
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    policy=read(OWN/'protocol.json')
    if not QUALIFY:assert policy['source_only'] is False and policy['observation_allowed'] is True
    OWNER.mkdir(exist_ok=False)
    state=dict(complete=False,models_executed=False,native_repeated=False,qualification_only=QUALIFY)
    try:
        limits=policy['qualification_limits'] if QUALIFY else policy['observation_limits']
        arguments=['--worker','--qualify'] if QUALIFY else ['--worker']
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=arguments,
                         output=C/(TAG+'-job-01'),**limits) as owned:
            job=owned.wait()
        state['owned_job']=job
        if (OUT/'verification.json').is_file():
            state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
            state['complete']=natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
