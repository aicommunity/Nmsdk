"""Qualify portable Native17 roles/runtime paths; execute no model or compiler."""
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
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\d23db61e')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner');OWN=C/'portable-native316-source-01';OWNER=C/'portable-native316-owner-01';OUT=D/'Reviews/portable-native316-source-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');os.environ['GIT_NO_LAZY_FETCH']='1';sys.path.insert(0,str(SDK))
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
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
def git(repo,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)
def natural(job):return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module

def worker():
    OUT.mkdir(exist_ok=False);state=dict(kind='axone_portable_native316_source',finished=False,complete=False,models_executed=False,native_claim_created=False,native17_started=False,full_P8_accepted=False)
    try:
        own=small(OWN/'source.json');assert record(__file__)==own['entry_record'];ast.parse(Path(__file__).read_bytes())
        for item in own['packs']:
            path=C/item['name'];assert record(path)=={k:item[k] for k in ('bytes','sha256')}
            with path.open('rb') as f:done=subprocess.run([str(GIT),'-C',str(CACHE),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        assert git(CACHE,'show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
        before=source_closure(SDK);tools=OUT/'tools';tools.mkdir()
        for name in ('portable_startup17_native.py','test_portable_startup17_native.py','Seal-Server15Attempt.py'):
            raw=git(CACHE,'show',own['root_commit']+':Scripts/StructTrain/AxoneTimeLearner/'+name);ast.parse(raw);(tools/name).write_bytes(raw)
        sys.path.insert(0,str(tools));portable=load('portable_startup17_native',tools/'portable_startup17_native.py')
        fixtures=OUT/'fixtures';fixtures.mkdir();os.environ['AXONE_PORTABLE_NATIVE_FIXTURES']=str(fixtures)
        tests=load('test_portable_startup17_native',tools/'test_portable_startup17_native.py');stream=io.StringIO()
        result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        (OUT/'source-tests.log').write_text(stream.getvalue());state['source_tests']=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        assert state['source_tests']==dict(tests_run=12,failures=0,errors=0,skipped=0)
        original=D/'Reviews/startup17-publication308-01/diagnostic-contract.json';assert record(original)==portable.RECIPE
        assert portable.recipe(small(original))==list(portable.TESTS)
        package=D/'Reviews/portable-startup315-bundle-02/package';template=small(package/'attestation/runtime-template.json')
        producer=dict(path=str(tools/'portable_startup17_native.py'),**record(tools/'portable_startup17_native.py'))
        manifest=portable.remap_runtime(template,sdk=SDK,runtime=D/'Runtime/d23db61e-startup-targeted-projection-01',compiler=package/'compiler/cl.exe',
            file_record=file_record,producer_record=producer,policy_record=portable.RECIPE,git_directory=GIT.parent)
        manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
        verify_runtime(manifest);save(OUT/'verified-runtime-projection.json',manifest)
        assert source_closure(SDK)==before
        state.update(complete=True,producer_root=own['root_commit'],actual_original_recipe_verified=True,actual_compiled_runtime_files_verified=True,
            compiler_provenance_copy_not_executed=True,compiled_sdk_unchanged=True,typed_physical_engineering_scope=True,source_qualification_is_not_native_admission=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1

def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=small(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_portable_native316_source_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/portable-native316-source-job-01',memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=600) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        assert natural(job) and small(OUT/'verification.json')['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state);return 0 if state['complete'] else 1

if __name__=='__main__':raise SystemExit(main())
