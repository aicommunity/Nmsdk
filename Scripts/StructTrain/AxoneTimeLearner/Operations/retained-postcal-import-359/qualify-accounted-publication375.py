"""Qualify publication ordering and read-only original319 identity; no models."""
import ast
import ctypes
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
OWN=C/'accounted-publication375-qualification-source-01';META=C/'accounted-publication375-qualification-git-01'
OUT=D/'Reviews/accounted-publication375-qualification-01';OWNER=C/'accounted-publication375-qualification-owner-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''),GIT_NO_LAZY_FETCH='1')
sys.path[:0]=[str(OWN),str(SOURCE/'Scripts/StructTrain/AxoneTimeLearner'),str(SOURCE),str(SDK)]
from native_test_extension import record
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.windows_process import _Windows


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())


def save(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw)<=1024**2
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())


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
    policy=read(OWN/'protocol.json');assert policy['kind']=='axone_accounted_parent_publication_qualification_protocol'
    assert policy['expected_source_tests']==12 and policy['model_execution_allowed'] is False
    review=D/'Reviews/postcal-binding367-closed-review-01/verification.json'
    assert record(review)==policy['closed_projection_review'] and read(review)['complete']
    old=read(OLD/'source.json');assert old['root_commit']=='0876b31443b08f9822a10947f12544d60a5326d1'
    for row in old['files']+old['bin_files']:
        if row['name'].startswith('source/'):assert record(OLD/row['name'])=={k:row[k] for k in ('bytes','sha256')}
    return own,policy


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_accounted_parent_publication_qualification',complete=False,models_executed=False,
        compiler_executed=False,training_repeated=False,real310_catalogue_generated=False,publication_generated=False)
    try:
        own,policy=declaration();before=source_closure(SDK)
        module=importlib.import_module('test_accounted_parent_publication');p=importlib.import_module('accounted_parent_publication')
        assert Path(module.__file__).parent==Path(p.__file__).parent==OWN
        suite=unittest.defaultTestLoader.loadTestsFromModule(module);stream=io.StringIO()
        tested=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        (OUT/'source-tests.log').write_bytes(stream.getvalue().encode())
        state['source_tests']=dict(tests_run=tested.testsRun,failures=len(tested.failures),errors=len(tested.errors),skipped=len(tested.skipped))
        assert tested.testsRun==12 and not tested.failures and not tested.errors and not tested.skipped
        windows=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        handle,identity=p.open_original(windows,kernel,10720,'134411169634910052')
        try:assert windows.wait(handle,0)==258
        finally:windows.close(handle)
        assert source_closure(SDK)==before
        state.update(complete=True,producer_root=own['root_commit'],compiled_sdk_unchanged=True,
            actual_original_authority_observed_read_only=True,original_identity=identity,
            original_process_not_adopted_or_terminated=True,actual_collection_and_publication_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state=dict(kind='axone_accounted_parent_publication_qualification_owner',complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'accounted-publication375-qualification-job-01',
            memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=600) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        from accounted_parent_publication import natural
        state['complete']=natural(job) and read(OUT/'verification.json')['complete']
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
