"""Bounded qualification and read-only admission of the terminal272 recovery."""
import ast
import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import unittest

assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'closed-queue299-source-01';REVIEW=D/'Reviews/closed-queue299-source-01';OWNER=C/'closed-queue299-source-owner-01'
OLD=C/'technical-queue272-source-qualification-01/source';PRIOR=C/'peer-main-queue272-authority-n15-01/result.json'
SHARED=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\peer-main-queue-v1')
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');sys.path[:0]=[str(SDK),str(OLD)]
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


def git(repository,*args):return subprocess.check_output([str(GIT),'-C',str(repository),*args],creationflags=0x08000000)


def worker():
    REVIEW.mkdir(exist_ok=False)
    state=dict(kind='axone_closed_queue299_source_qualification',finished=False,complete=False,models_executed=False,
        Native_repeated=False,authority_started=False,old_source_tests_repeated=False,original_result_modified=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
        for package in own['packs']:
            path=C/package['name'];assert record(path)=={k:package[k] for k in ('bytes','sha256')}
            with path.open('rb') as f:done=subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        before=source_closure(SDK);original=read(OLD.parent/'source-files.json')
        assert {p.relative_to(OLD).as_posix():record(p) for p in OLD.rglob('*') if p.is_file()}==original
        old_proof=read(OLD.parent/'result.json');assert old_proof['finished'] and old_proof['complete'] and old_proof['source_tests_passed']==50 and old_proof['actual_Windows_fence_fixtures']==2
        source=REVIEW/'source';source.mkdir();trees={}
        for row in own['files']:
            raw=git(CACHE,'show',own['root_commit']+':'+row['workspace_path']);path=source/Path(row['workspace_path']).name;path.write_bytes(raw)
            assert record(path)=={k:row[k] for k in ('bytes','sha256')}
            if path.suffix=='.py':trees[path.name]=ast.parse(raw)
            else:
                assert path.suffix=='.ps1'
                code="$e=$null;$t=$null;$null=[Management.Automation.Language.Parser]::ParseFile('"+str(path)+"',[ref]$t,[ref]$e);if($e.Count){exit 1}"
                parsed=subprocess.run(['powershell.exe','-NoProfile','-Command',code],capture_output=True,creationflags=0x08000000,timeout=30);assert parsed.returncode==0
        old_tree=ast.parse((OLD/'Run-Server15PeerMainQueueSuccessor.py').read_bytes())
        new_tree=ast.parse((source/'Run-Server15PeerMainClosedQueue.py').read_text().replace('queue299','queue272'))
        def main(tree):return next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
        def loop(tree):return next(n for n in ast.walk(main(tree)) if isinstance(n,ast.While))
        assert ast.dump(loop(old_tree),include_attributes=False)==ast.dump(loop(new_tree),include_attributes=False)
        for name in ('save','command','accept','observe_release','capacity_available','native_barriers_ready'):
            left=next(n for n in main(old_tree).body if isinstance(n,ast.FunctionDef) and n.name==name)
            right=next(n for n in main(new_tree).body if isinstance(n,ast.FunctionDef) and n.name==name)
            assert ast.dump(left,include_attributes=False)==ast.dump(right,include_attributes=False)
        protocol_path=OWN/'protocol.json';assert record(protocol_path)==own['protocol_record']
        assert protocol_path.read_bytes()==git(CACHE/'Bin','show',own['bin_commit']+':'+own['protocol_workspace_path'])
        protocol=read(protocol_path);assert protocol['source_tests_required']==14 and protocol['original_native_retries_allowed'] is False
        prior=read(PRIOR);prior_record=record(PRIOR);save(REVIEW/'terminal272.json',prior)
        import peer_main_pipeline_queue as queue
        completed={}
        for row in prior['groups']:
            if row['phase']=='complete':
                ref=row['finalizer'];assert record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')};completed[row['group_ordinal']]=read(ref['path'])
        plan=read(SHARED/'plan.json')
        sys.path.insert(0,str(source));import closed_queue_launch299 as launch;import closed_queue_recovery as recovery
        state['actual_old_authority_closure']=launch.probe_closed();recovery.validate_prior(plan,prior,completed)
        assert git(CACHE/'Bin','rev-parse','refs/heads/work/axone_timelearner/236-main-peer-dispatch').decode().strip()==prior['last_bin_commit']
        tickets={}
        for node,tag in queue.NODES.items():
            for path in (SHARED/tag).glob('g[0-9][0-9].json'):
                ticket=read(path);row=next(r for r in prior['groups'] if r['group_ordinal']==ticket['group_ordinal'])
                assert row['execution_node']==node and ticket['condition_ids']==row['condition_ids'] and ticket['compiled_root_commit']==queue.p.ROOT
                tickets[str(path)]=record(path)
        assert len(tickets)==len([r for r in prior['groups'] if r['group_ordinal']>=4])
        tests=importlib.import_module('test_closed_queue_recovery');tests.FIXTURE=(plan,prior,completed)
        output=io.StringIO();result=unittest.TextTestRunner(stream=output,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        (REVIEW/'source-tests.log').write_text(output.getvalue())
        state['tests']=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        assert state['tests']==dict(tests_run=14,failures=0,errors=0,skipped=0)
        with OwnedWorker(python=sys.executable,entry=source/'closed_queue_launch299.py',arguments=[],output=REVIEW/'unqualified-cli-job',
            memory_bytes=512*1024**2,maximum_processes=8,maximum_wall_seconds=120) as owned:job=owned.wait()
        error=(REVIEW/'unqualified-cli-job/stderr.log').read_bytes()
        assert job['execution']=='process_error' and job['returncode']==1 and job['all_processes_closed'] and not job['descendants_terminated']
        assert b'FileNotFoundError' in error and not (C/'closed-queue299-runtime-owner-01').exists() and not (C/'peer-main-queue299-authority-n15-01').exists()
        assert record(PRIOR)==prior_record and source_closure(SDK)==before
        assert {p.relative_to(OLD).as_posix():record(p) for p in OLD.rglob('*') if p.is_file()}==original
        state.update(complete=True,producer_root=own['root_commit'],source_accepted=True,source_files=len(own['files']),
            predecessor=dict(path=str(PRIOR),**prior_record),retained_dispatch_tickets=tickets,
            old_fifty_source_checks_retained=True,old_dispatch_loop_ast_unchanged=True,original_sdk_and_controller_unchanged=True,
            actual_windows_sharing_failure_fixture=True,unqualified_cli_rejected_before_outputs=True,unqualified_cli_owned_job=job,
            completed_numeric_groups=[r['group_ordinal'] for r in prior['groups'] if r['phase']=='complete'],
            all_existing_conditions_retained=True,g06_retry_permitted=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(REVIEW/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_closed_queue299_source_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/closed-queue299-source-job-01',
            memory_bytes=3*1024**3,maximum_processes=32,maximum_wall_seconds=1200) as owned:job=owned.wait()
        state['owned_job']=job;proof=read(REVIEW/'verification.json');state['verification']=dict(path=str(REVIEW/'verification.json'),**record(REVIEW/'verification.json'))
        assert natural(job) and proof['finished'] and proof['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


def natural(job):return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


if __name__=='__main__':raise SystemExit(main())
