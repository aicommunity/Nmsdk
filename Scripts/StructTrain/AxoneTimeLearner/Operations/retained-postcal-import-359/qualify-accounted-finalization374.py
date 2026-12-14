"""Qualify terminal310 preparation on .15; never publish synthetic catalogue."""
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

assert socket.gethostname().upper()=='AQUA3060'
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1')
OLD=C/'postcal-binding367-source-01';SOURCE=OLD/'source'
OWN=C/'accounted-finalization374-source-01';META=C/'accounted-finalization374-git-01'
OUT=D/'Reviews/accounted-finalization374-01';OWNER=C/'accounted-finalization374-owner-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''),GIT_NO_LAZY_FETCH='1',AXONE_READER_SOURCE_ROOT=str(SOURCE))
sys.path[:0]=[str(OWN),str(SOURCE/'Scripts/StructTrain/AxoneTimeLearner'),str(SOURCE),str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as stream:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw)<=1024**2
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def declaration():
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record'];assert not META.exists()
    done=subprocess.run([str(GIT),'init','--bare','--initial-branch=axone_metadata',str(META)],capture_output=True,creationflags=0x08000000)
    assert done.returncode==0
    pack=OWN/own['pack']['name'];assert record(pack)=={k:own['pack'][k] for k in ('bytes','sha256')}
    with pack.open('rb') as stream:done=subprocess.run([str(GIT),'-C',str(META),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
    assert done.returncode==0;(META/'shallow').write_text(own['root_commit']+'\n',encoding='ascii')
    def blob(root,path):return subprocess.check_output([str(GIT),'-C',str(META),'show',root+':'+path],creationflags=0x08000000)
    for row in own['files']:
        path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
        assert path.read_bytes()==blob(own['root_commit'],row['workspace_path'])
        if path.suffix=='.py':ast.parse(path.read_bytes())
    assert blob(own['bin_commit'],own['policy_workspace_path'])==(OWN/'protocol.json').read_bytes()
    assert record(OWN/'protocol.json')==own['policy_record']
    assert subprocess.check_output([str(GIT),'-C',str(META),'rev-parse',own['root_commit']+':Bin'],creationflags=0x08000000).decode().strip()==own['bin_commit']
    policy=read(OWN/'protocol.json');assert policy['kind']=='axone_accounted_parent_finalization_qualification_protocol'
    assert policy['expected_source_tests']==34 and policy['model_execution_allowed'] is False
    proof=D/'Reviews/postcal-binding367-closed-review-01/verification.json'
    assert record(proof)==policy['closed_projection_review'] and read(proof)['complete']
    old=read(OLD/'source.json');assert old['root_commit']=='0876b31443b08f9822a10947f12544d60a5326d1'
    for row in old['files']+old['bin_files']:
        if row['name'].startswith('source/'):assert record(OLD/row['name'])=={k:row[k] for k in ('bytes','sha256')}
    return own,policy


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_accounted_parent_finalization_qualification',complete=False,models_executed=False,
        compiler_executed=False,training_repeated=False,real310_catalogue_generated=False,global_P7_dispatch_admitted=False)
    try:
        own,policy=declaration();before=source_closure(SDK)
        suite=unittest.TestSuite()
        for name in ('test_accounted_parent_catalog','test_accounted_parent_finalization'):
            module=importlib.import_module(name);assert Path(module.__file__).parent==OWN
            suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(module))
        stream=io.StringIO();tested=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        (OUT/'source-tests.log').write_bytes(stream.getvalue().encode())
        state['source_tests']=dict(tests_run=tested.testsRun,failures=len(tested.failures),errors=len(tested.errors),skipped=len(tested.skipped))
        assert tested.testsRun==34 and not tested.failures and not tested.errors and not tested.skipped
        catalogue=importlib.import_module('accounted_parent_catalog')
        final=importlib.import_module('accounted_parent_finalization')
        controls={key:dict(path=str(path),**record(path)) for key,path in catalogue.CONTROL_PATHS.items()}
        queue=read(catalogue.QUEUE_PATH);assert queue['finished'] is False
        class NoParentAccess:
            def __getattribute__(self,name):raise AssertionError('collector_access_before_terminal_controls')
        try:final.collect(NoParentAccess(),controls,{},own['root_commit'],'0'*64)
        except ValueError as error:assert 'exhausted_actual319_required' in str(error)
        else:raise AssertionError('live_actual319_admitted')
        assert source_closure(SDK)==before
        state.update(complete=True,producer_root=own['root_commit'],compiled_sdk_unchanged=True,
            actual_live319_refused_before_any_parent_access=True,synthetic_fixtures_never_published=True,
            actual_terminal310_collection_seal_and_runtime_handoff_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_accounted_parent_finalization_qualification_owner',complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'accounted-finalization374-job-01',
            memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=600) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        state['complete']=natural(job) and read(OUT/'verification.json')['complete']
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
