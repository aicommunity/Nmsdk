"""Retain14 checks; admit only the corrected bounded launch, without re-running them."""
import ast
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
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'closed-queue299-source-02';REVIEW=D/'Reviews/closed-queue299-source-02';OWNER=C/'closed-queue299-source-owner-02'
OLD=D/'Reviews/closed-queue299-source-01';PRIOR=C/'peer-main-queue272-authority-n15-01/result.json'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(SDK),str(C/'technical-queue272-source-qualification-01/source')]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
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


def natural(job):return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def worker():
    REVIEW.mkdir(exist_ok=False)
    state=dict(kind='axone_closed_queue299_launch_readmission',finished=False,complete=False,models_executed=False,
        Native_repeated=False,authority_started=False,old_source_tests_repeated=False,original_result_modified=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
        for package in own['packs']:
            path=C/package['name'];assert record(path)=={k:package[k] for k in ('bytes','sha256')}
            with path.open('rb') as f:done=subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        before=source_closure(SDK);old=read(OLD/'verification.json');owner=read(C/'closed-queue299-source-owner-01/result.json')
        assert old['finished'] and old['complete'] and old['producer_root']=='24fc3a1dd020555039f836d5cb0dfe5037b76956'
        assert old['tests']==dict(tests_run=14,failures=0,errors=0,skipped=0) and owner['finished'] and owner['complete'] and natural(owner['owned_job'])
        assert owner['verification']==dict(path=str(OLD/'verification.json'),**record(OLD/'verification.json'))
        failed=C/'closed-queue299-runtime-owner-01/result.json';failed_record=record(failed);failure=read(failed)
        assert failure['finished'] and not failure['complete'] and 'owned_worker_wall_limit' in failure['error']
        assert not (D/'Reviews/closed-queue299-authority-job-01').exists() and not (C/'peer-main-queue299-authority-n15-01').exists()
        source=REVIEW/'source';source.mkdir()
        for row in own['files']:
            raw=subprocess.check_output([str(GIT),'-C',str(CACHE),'show',own['root_commit']+':'+row['workspace_path']],creationflags=0x08000000)
            path=source/Path(row['workspace_path']).name;path.write_bytes(raw);assert record(path)=={k:row[k] for k in ('bytes','sha256')}
            if path.suffix=='.py':ast.parse(raw)
            else:
                code="$e=$null;$t=$null;$null=[Management.Automation.Language.Parser]::ParseFile('"+str(path)+"',[ref]$t,[ref]$e);if($e.Count){exit 1}"
                done=subprocess.run(['powershell.exe','-NoProfile','-Command',code],capture_output=True,creationflags=0x08000000,timeout=30);assert done.returncode==0
        for name in ('closed_queue_recovery.py','test_closed_queue_recovery.py','Run-Server15PeerMainClosedQueue.py'):
            assert (source/name).read_bytes()==(OLD/'source'/name).read_bytes()
        name='closed_queue_launch299.py';previous=ast.parse((OLD/'source'/name).read_bytes());current=ast.parse((source/name).read_bytes())
        def function(tree,name):return next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
        for name in ('read','record','natural','probe_closed'):
            assert ast.dump(function(previous,name),include_attributes=False)==ast.dump(function(current,name),include_attributes=False)
        old_admit=ast.dump(function(previous,'admit_runtime'),include_attributes=False)
        new_admit=ast.dump(function(current,'admit_runtime'),include_attributes=False).replace('closed-queue299-source-owner-02','closed-queue299-source-owner-01')
        assert old_admit==new_admit
        sys.path.insert(0,str(source));import closed_queue_launch299 as launch
        assert launch.outer_wall_seconds(60)==1860
        assert launch.outer_wall_seconds(14*86400)==7*86400
        try:launch.outer_wall_seconds(0);raise RuntimeError('zero accepted')
        except AssertionError:pass
        state['new_outer_wall_checks']=3
        state['actual_old_authority_closure']=launch.probe_closed()
        assert record(PRIOR)=={k:old['predecessor'][k] for k in ('bytes','sha256')}
        for path,expected in old['retained_dispatch_tickets'].items():assert record(path)==expected
        protocol_path=OWN/'protocol.json';assert record(protocol_path)==own['protocol_record']
        raw=subprocess.check_output([str(GIT),'-C',str(CACHE/'Bin'),'show',own['bin_commit']+':'+own['protocol_workspace_path']],creationflags=0x08000000)
        assert raw==protocol_path.read_bytes() and read(protocol_path)['maximum_outer_wall_seconds']==7*86400
        with OwnedWorker(python=sys.executable,entry=source/'closed_queue_launch299.py',arguments=[],output=REVIEW/'unqualified-cli-job',
            memory_bytes=512*1024**2,maximum_processes=8,maximum_wall_seconds=120) as owned:job=owned.wait()
        assert job['execution']=='process_error' and job['returncode']==1 and job['all_processes_closed'] and not job['descendants_terminated']
        assert b'FileNotFoundError' in (REVIEW/'unqualified-cli-job/stderr.log').read_bytes() and not (C/'closed-queue299-runtime-owner-02').exists()
        assert source_closure(SDK)==before and record(failed)==failed_record
        state.update(complete=True,producer_root=own['root_commit'],source_accepted=True,source_files=len(own['files']),tests=old['tests'],
            retained14_origin=dict(path=str(OLD/'verification.json'),**record(OLD/'verification.json')),
            predecessor=old['predecessor'],retained_dispatch_tickets=old['retained_dispatch_tickets'],
            completed_numeric_groups=old['completed_numeric_groups'],all_existing_conditions_retained=True,g06_retry_permitted=False,
            previous_runtime_failure=dict(path=str(failed),**failed_record),first_failure_before_any_worker_created=True,
            original_sdk_and_controller_unchanged=True,original_fourteen_day_observation_deadline_preserved=True,
            separate_metadata_session_maximum_wall_seconds=7*86400,unqualified_cli_owned_job=job)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(REVIEW/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_closed_queue299_source_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/closed-queue299-source-job-02',
            memory_bytes=3*1024**3,maximum_processes=32,maximum_wall_seconds=1200) as owned:job=owned.wait()
        state['owned_job']=job;proof=read(REVIEW/'verification.json');state['verification']=dict(path=str(REVIEW/'verification.json'),**record(REVIEW/'verification.json'))
        assert natural(job) and proof['finished'] and proof['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
