"""Qualify g10 recovery and real owned metadata fences; never touch the live authority."""
import ast
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import traceback
import unittest

assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'closed-reader319-source-01';OWNER=C/'closed-reader319-source-owner-01';OUT=D/'Reviews/closed-reader319-source-01'
LEGACY=C/'technical-queue272-source-qualification-01/source';SCIENCE=C/'qualified-science234-source-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path.insert(0,str(SDK))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    for attempt in range(20):
        try:return json.loads(path.read_bytes())
        except (json.JSONDecodeError,PermissionError):
            if attempt==19:raise
            time.sleep(.025)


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


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_closed_reader319_source_qualification',finished=False,complete=False,models_executed=False,
        metadata_authority_stopped=False,main_queue_modified=False,Native_repeated=False,g10_admitted=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record'];ast.parse(Path(__file__).read_bytes())
        for item in own['packs']:
            path=C/item['name'];assert record(path)=={k:item[k] for k in ('bytes','sha256')}
            with path.open('rb') as stream:done=subprocess.run([str(GIT),'-C',str(CACHE),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        def blob(name):return subprocess.check_output([str(GIT),'-C',str(CACHE),'show',own['root_commit']+':'+name],creationflags=0x08000000)
        assert blob(own['workspace_path'])==Path(__file__).read_bytes()
        before=source_closure(SDK);tools=OUT/'source';tools.mkdir()
        dependencies=read(LEGACY.parent/'source-files.json')
        assert {path.relative_to(LEGACY).as_posix():record(path) for path in LEGACY.rglob('*') if path.is_file()}==dependencies
        for row in own['files']:
            raw=blob(row['workspace_path']);path=tools/row['name'];path.write_bytes(raw)
            assert record(path)=={key:row[key] for key in ('bytes','sha256')}
            if path.suffix=='.py':ast.parse(raw)
        save(OUT/'source-files.json',{path.name:record(path) for path in tools.iterdir()})
        assert record(tools/'windows_metadata_fence.py')==record(LEGACY/'windows_metadata_fence.py')
        coordinator=(tools/'Run-Server15PeerMainClosedReaderQueue.py').read_bytes()
        original=blob('Scripts/StructTrain/AxoneTimeLearner/Run-Server15PeerMainClosedQueue.py')
        marker=b"    rows=state['groups'];readers={}"
        assert coordinator[coordinator.index(marker):]==original[original.index(marker):]
        registrar=tools/'register-closed-reader319.ps1'
        command='$t=$null;$e=$null;$null=[Management.Automation.Language.Parser]::ParseFile($args[0],[ref]$t,[ref]$e);if($e.Count){exit 1}'
        done=subprocess.run(['powershell.exe','-NoProfile','-Command',command,str(registrar)],capture_output=True,creationflags=0x08000000)
        (OUT/'registrar-parser.stdout.log').write_bytes(done.stdout);(OUT/'registrar-parser.stderr.log').write_bytes(done.stderr)
        assert done.returncode==0
        sys.path[:0]=[str(tools),str(LEGACY),str(SCIENCE)]
        policy=load('peer_main_closed_reader_successor',tools/'peer_main_closed_reader_successor.py')
        tests=load('test_peer_main_closed_reader_successor',tools/'test_peer_main_closed_reader_successor.py');stream=io.StringIO()
        earlier=load('test_peer_main_queue_successor',LEGACY/'test_peer_main_queue_successor.py')
        suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromModule(tests),unittest.defaultTestLoader.loadTestsFromTestCase(earlier.WindowsFence)])
        fixtures=OUT/'fixtures';fixtures.mkdir();previous_cwd=Path.cwd()
        try:
            os.chdir(fixtures);result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        finally:os.chdir(previous_cwd)
        (OUT/'source-tests.log').write_text(stream.getvalue());state['tests']=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        assert state['tests']==dict(tests_run=18,failures=0,errors=0,skipped=0)
        prior_path=C/'peer-main-queue299-authority-n15-02/result.json';prior=read(prior_path)
        plan=read(Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\peer-main-queue-v1\plan.json'))
        completed={}
        for row in prior['groups']:
            if row['phase']=='complete':
                reference=row['finalizer'];assert record(reference['path'])=={k:reference[k] for k in ('bytes','sha256')}
                completed[row['group_ordinal']]=read(reference['path'])
        recovered_path=D/'Reviews/retained-reader312-reanalysis-01/derived-group-result.json'
        assert record(recovered_path)==dict(bytes=33360,sha256='b40c875d3ac1fc2eff97d58718fc3ba283c1fd5781e3f686f3bd9b24573ce470')
        owner_path=C/'retained-reader312-owner-01/result.json'
        assert record(owner_path)==dict(bytes=1223,sha256='0a552bad623aacf17dd813153213c7a50ada7b9441d5ee65d46059c292fd19bb')
        owner=read(owner_path);assert owner['finished'] and owner['complete'] and natural(owner['owned_job'])
        assert policy.ready(plan,prior,completed,read(recovered_path),owner['owned_job'])
        save(OUT/'retained-queue-snapshot.json',prior)
        assert source_closure(SDK)==before
        state.update(complete=True,producer_root=own['root_commit'],original_g10_recovery_eligible_when_idle=True,
            retained_queue_snapshot_record=record(OUT/'retained-queue-snapshot.json'),recovered_record=record(recovered_path),
            original_technical_g06_preserved=True,original_g11_preserved=True,compiled_sdk_unchanged=True,
            actual_metadata_fence_still_required=True,successor_runtime_implemented_not_executed=True,
            source_files_record=dict(path=str(OUT/'source-files.json'),**record(OUT/'source-files.json')),
            unchanged_queue_loop_verified=True,unchanged_metadata_fence_verified=True,actual_owned_windows_fence_fixtures=2)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_closed_reader319_source_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/closed-reader319-source-job-01',
            memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=600) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        assert natural(job) and read(OUT/'verification.json')['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
