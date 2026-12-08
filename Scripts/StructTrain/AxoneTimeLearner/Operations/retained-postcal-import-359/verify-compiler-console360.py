"""Real Windows contained-console fixture; no compiler or neural model."""
import ast
import hashlib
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
OWN=C/'compiler-console360-source-01';OWNER=C/'compiler-console360-owner-01';OUT=D/'Reviews/compiler-console360-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''),GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')
sys.path[:0]=[str(OWN),str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as f:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,allow_nan=False)+'\n').encode();assert len(raw)<=1024**2
    with Path(path).open('xb') as f:f.write(raw)


def git(repo,*args):
    return subprocess.check_output([str(GIT),'--no-optional-locks','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)


def worker():
    OUT.mkdir(exist_ok=False)
    result=dict(kind='axone_owned_console_actual_windows_fixture',finished=False,complete=False,models_executed=False,compiler_executed=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
        for row in own['packs']:
            path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
            with path.open('rb') as f:done=subprocess.run([str(GIT),'-C',str(CACHE/row['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        assert git(CACHE,'show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
        for row in own['files']:
            path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
            assert git(CACHE,'show',own['root_commit']+':'+row['workspace_path'])==path.read_bytes()
            if path.suffix=='.py':ast.parse(path.read_bytes())
        assert git(CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
        policy=read(OWN/'protocol.json')
        assert json.loads(git(CACHE/'Bin','show',own['bin_commit']+':'+own['protocol_path']))==policy
        assert policy['kind']=='axone_owned_compiler_console_fixture_protocol'
        assert policy['limits']==dict(memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=600)
        assert policy['models_executed'] is False and policy['compiler_executed'] is False
        before=source_closure(SDK)
        from owned_compiler_auxiliaries import wait_nonconsole_auxiliaries
        child=subprocess.Popen([sys.executable,'-I','-S','-B','-c','import time;time.sleep(.5)'],creationflags=0x08000000)
        first=wait_nonconsole_auxiliaries(timeout_seconds=30)
        assert child.wait(timeout=5)==0
        assert first['all_nonconsole_auxiliaries_closed_naturally'] is True
        assert first['processes_terminated_by_this_helper'] is False
        assert first['entire_job_closure_still_required'] is True
        assert first['console_hosts_deferred_to_enclosing_owned_worker'],'actual_current_console_required'
        second=wait_nonconsole_auxiliaries(timeout_seconds=30)
        assert second['all_nonconsole_auxiliaries_closed_naturally'] is True
        assert source_closure(SDK)==before
        result.update(complete=True,producer_root=own['root_commit'],fixture_child_natural_exit_code=0,
            first_wait=first,second_wait=second,compiled_sdk_unchanged=True)
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;save(OUT/'verification.json',result)
    return 0 if result['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_owned_console_fixture_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],
                output=D/'Reviews/compiler-console360-job-01',memory_bytes=2*1024**3,
                maximum_processes=16,maximum_wall_seconds=600) as child:job=child.wait()
        state['owned_job']=job
        if (OUT/'verification.json').exists():
            state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
            state['complete']=(job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0
                and job['all_processes_closed'] and not job['descendants_terminated'] and read(OUT/'verification.json')['complete'] is True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
