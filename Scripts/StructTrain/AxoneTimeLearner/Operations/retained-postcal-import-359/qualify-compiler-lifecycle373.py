"""Exercise compiler failure cleanup in a contained .15 worker; no compiler."""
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
OWN=C/'compiler-lifecycle373-source-02';META=C/'compiler-lifecycle373-git-02'
OUT=D/'Reviews/compiler-lifecycle373-02';OWNER=C/'compiler-lifecycle373-owner-02'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''),GIT_NO_LAZY_FETCH='1')
sys.path[:0]=[str(OWN),str(SDK)]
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
    policy=read(OWN/'protocol.json');assert policy['kind']=='axone_compiler_lifecycle_qualification_protocol'
    assert policy['expected_source_tests']==11 and policy['compiler_execution_allowed'] is False
    for ref in policy['previous_refusal'].values():assert record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')}
    prior=read(policy['previous_refusal']['owner']['path']);job=prior['owned_job']
    assert prior['finished'] and not prior['complete'] and job['returncode']==1 and job['all_processes_closed'] and not job['descendants_terminated']
    return own,policy


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_compiler_lifecycle_qualification',complete=False,models_executed=False,compiler_executed=False,
        linker_executed=False,training_repeated=False,full_production_TU_compiled=False,original_unknown_auxiliaries_preserved=True)
    try:
        own,policy=declaration();before=source_closure(SDK)
        extension=importlib.import_module('native_test_extension');auxiliary=importlib.import_module('owned_compiler_auxiliaries')
        tests=importlib.import_module('test_compiler_lifecycle')
        assert all(Path(m.__file__).parent==OWN for m in (extension,auxiliary,tests))
        suite=unittest.defaultTestLoader.loadTestsFromModule(tests);stream=io.StringIO()
        tested=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        (OUT/'source-tests.log').write_bytes(stream.getvalue().encode())
        state['source_tests']=dict(tests_run=tested.testsRun,failures=len(tested.failures),errors=len(tested.errors),skipped=len(tested.skipped))
        assert tested.testsRun==11 and not tested.failures and not tested.errors and not tested.skipped
        profile=policy['compiler_environment_record'];compiler=Path(policy['compiler']['path'])
        assert record(compiler)=={k:policy['compiler'][k] for k in ('bytes','sha256')}
        environment=extension.saved_compiler_environment(profile,compiler,OUT)
        assert environment['VCTOOLSVERSION'].startswith('14.40.33807') and environment['VSCMD_ARG_TGT_ARCH']=='x64'
        fault=OUT/'controlled-error';fault.mkdir();caught=False
        try:
            with auxiliary.compiler_auxiliary_scope(fault,timeout_seconds=30) as observed:
                child=subprocess.Popen([sys.executable,'-I','-S','-B','-c','import time;time.sleep(2)'],
                    stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=0x08000000)
                raise ValueError('declared controlled compiler-region failure; no compiler executed')
        except ValueError as error:caught=str(error).startswith('declared controlled compiler-region failure;')
        assert caught and child.wait(timeout=5)==0
        matches=[r for r in observed['observation']['observed_nonconsole_auxiliary_identities'] if r['pid']==child.pid]
        assert len(matches)==1 and Path(matches[0]['executable'])==Path(sys.executable)
        assert matches[0]['creation_filetime'] and observed['operation_completed'] is False
        assert observed['observation']['all_nonconsole_auxiliaries_closed_naturally']
        assert not observed['processes_terminated_by_this_scope'] and observed['entire_job_closure_still_required']
        assert source_closure(SDK)==before
        state.update(complete=True,producer_root=own['root_commit'],compiled_sdk_unchanged=True,
            real_controlled_fault_closed_naturally=True,observed_child_identity=matches[0],
            original_fault_preserved_after_auxiliary_drain=True,saved_real_compiler_profile_reused_without_shell=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_compiler_lifecycle_qualification_owner',complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'compiler-lifecycle373-job-02',
            memory_bytes=512*1024**2,maximum_processes=8,maximum_wall_seconds=600) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        state['complete']=natural(job) and read(OUT/'verification.json')['complete']
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
