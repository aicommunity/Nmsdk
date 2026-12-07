"""Qualify explicit extended-path I/O with real Windows fixtures; no model entry."""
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
import traceback
import unittest

assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'portable-longpaths313-source-01';OWNER=C/'portable-longpaths313-owner-01';OUT=D/'Reviews/portable-longpaths313-source-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');os.environ['GIT_NO_LAZY_FETCH']='1'
sys.path.insert(0,str(SDK))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker

def small(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())

def record(path):
    path=Path(path)
    with path.open('rb') as f:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())

def save(path,value):
    raw=(json.dumps(value,indent=2,allow_nan=False)+'\n').encode();assert len(raw)<=1024**2
    with Path(path).open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())

def natural(job):return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']

def git(repo,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module

def worker():
    OUT.mkdir(exist_ok=False);state=dict(kind='axone_portable_longpaths313_source',finished=False,complete=False,models_executed=False,old_bundle_accepted=False,old_sdk_repaired=False)
    try:
        own=small(OWN/'source.json');assert record(__file__)==own['entry_record'];ast.parse(Path(__file__).read_bytes())
        for item in own['packs']:
            path=C/item['name'];assert record(path)=={k:item[k] for k in ('bytes','sha256')}
            with path.open('rb') as f:done=subprocess.run([str(GIT),'-C',str(CACHE),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        assert git(CACHE,'show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
        before=source_closure(SDK);tools=OUT/'tools';tools.mkdir()
        for name in ('portable_startup17.py','portable_sdk_projection.py','test_portable_startup17.py'):
            raw=git(CACHE,'show',own['root_commit']+':Scripts/StructTrain/AxoneTimeLearner/'+name);ast.parse(raw);(tools/name).write_bytes(raw)
        sys.path.insert(0,str(tools));portable=load('portable_startup17',tools/'portable_startup17.py')
        tests=load('test_portable_startup17',tools/'test_portable_startup17.py');stream=io.StringIO()
        result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        (OUT/'source-tests.log').write_text(stream.getvalue())
        state['source_tests']=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        assert state['source_tests']==dict(tests_run=14,failures=0,errors=0,skipped=0)
        relative='Reports/StructTrain/TimeLearner/s09-probe-diagnostics-elder1-a2/history/s09-probe-diagnostic-refactor-a1/figures/test_actual_cli_all_recorded_somas_common_axes_and_primary_hashes/Branch/report/probe-0000/primary/probe.json'
        path=Path(r'C:\Projects\nmsdk-axone-sdks\d23db61e')/relative
        extended=portable.io_path(path)
        assert len(str(path))==260 and extended.is_file()
        state['actual_previously_omitted_file']=dict(relative_path=relative,ordinary_path_length=len(str(path)),ordinary_is_file=path.is_file(),extended_is_file=True,**portable.record(extended))
        assert source_closure(SDK)==before
        state.update(complete=True,producer_root=own['root_commit'],frozen_b80_unchanged=True,full_corrected_sdk_inventory_still_required=True,portable_bundle_or_native_admission=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1

def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=small(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_portable_longpaths313_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/portable-longpaths313-job-01',memory_bytes=512*1024**2,maximum_processes=8,maximum_wall_seconds=600) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        assert natural(job) and small(OUT/'verification.json')['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state);return 0 if state['complete'] else 1

if __name__=='__main__':raise SystemExit(main())
