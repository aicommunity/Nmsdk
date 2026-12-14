"""Qualify outer-envelope faults and live preflight; never run neural models."""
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
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'frozen-control298-source-01'
OWNER=C/'frozen-control298-source-owner-01'
REVIEW=D/'Reviews/frozen-control298-source-01'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','')
sys.path[:0]=[str(SDK),str(SDK/SCRIPTS)]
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


def git(*args):return subprocess.check_output([str(GIT),'-C',str(CACHE),*args],creationflags=0x08000000)


def worker():
    REVIEW.mkdir(exist_ok=False)
    state=dict(kind='axone_frozen_control_pipeline_source_qualification',finished=False,complete=False,models_executed=False,
        old_boundary_tests_repeated=False,old_execution_tests_repeated=False,compiler_repeated=False,
        physical_1plus10_qualified=False,metadata_handoff_performed=False,full_P8_accepted=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
        package=own['pack'];path=C/package['name'];assert record(path)=={k:package[k] for k in ('bytes','sha256')}
        with path.open('rb') as f:
            loaded=subprocess.run([str(GIT),'-C',str(CACHE),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
        assert loaded.returncode==0
        before={n:source_closure(SDK.parent/n) for n in ('2d04abb4','4429c5d8','3fad7436','732244a2','ce7def2e')}
        assert git('ls-tree','-r','-z',own['root_commit'],'--','Tests/Integration')==git('ls-tree','-r','-z','4429c5d86a709e7a4d0b319f7756944dc9347958','--','Tests/Integration')
        for name in ('Libraries/Nmsdk-PulseLib','Rdk'):
            assert git('rev-parse',own['root_commit']+':'+name)==git('rev-parse',before['2d04abb4']['root']['head']+':'+name)
        source=REVIEW/'source';rows=[]
        for name in own['files']:
            raw=git('show',own['root_commit']+':'+name);ast.parse(raw,filename=name)
            target=source/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
            rows.append(dict(workspace_path=name,**record(target)))
        assert (source/own['workspace_path']).read_bytes()==Path(__file__).read_bytes()
        old=git('show','c19555d3cf07641a85362e4309175b44b24dff97:'+SCRIPTS+'shared_m4_control_pipeline.py')
        actual=(source/SCRIPTS/'frozen_m4_control_pipeline.py').read_bytes()
        def boundary(raw):return ast.dump(next(n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=='boundary'),include_attributes=False)
        assert boundary(old)==boundary(actual)
        prior=read(D/'Reviews/shared-m4-controls292-source-01/verification.json')
        assert prior['source_tests']==dict(tests_run=12,failures=0,errors=0,skipped=0) and not prior['complete']
        state['retained_boundary_tests']=dict(**prior['source_tests'],origin=dict(path=str(D/'Reviews/shared-m4-controls292-source-01/verification.json'),**record(D/'Reviews/shared-m4-controls292-source-01/verification.json')))
        sys.path.insert(0,str(source/SCRIPTS));p=importlib.import_module('frozen_m4_control_pipeline')
        assert Path(p.__file__).resolve()==(source/SCRIPTS/'frozen_m4_control_pipeline.py').resolve()
        log=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromName('test_frozen_m4_control_pipeline')
        checked=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
        (REVIEW/'source-tests.log').write_text(log.getvalue(),encoding='utf-8')
        state['source_tests']=dict(tests_run=checked.testsRun,failures=len(checked.failures),errors=len(checked.errors),skipped=len(checked.skipped))
        assert checked.testsRun==11 and checked.wasSuccessful() and not checked.skipped
        preflight,_,_,_=p.preflight();state['preflight']=preflight
        save(REVIEW/'launch.json',p.configuration(own['root_commit']))
        actual_limits=read(D/'Reviews/frozen-control298-source-job-01/limits-before-exec.json')
        assert set(actual_limits)=={'flags','memory_bytes','maximum_processes','peak_job_memory_bytes'}
        state['actual_sdk_kernel_limits_abi']=actual_limits
        assert not p.OUT.exists()
        with OwnedWorker(python=sys.executable,entry=source/SCRIPTS/'frozen_m4_control_pipeline.py',
            arguments=['--sequence-owner',str(C/'native-sequence288-owner-01/result.json'),'--expected-sequence-root','35ee1a4c2909782d3baa9004df34222483933b04'],
            output=REVIEW/'unqualified-cli-job',memory_bytes=512*1024**2,maximum_processes=8,maximum_wall_seconds=120) as owned:job=owned.wait()
        error=(REVIEW/'unqualified-cli-job/stderr.log').read_bytes();expected=str(REVIEW/'verification.json')
        assert job['execution']=='process_error' and job['validity']=='valid' and job['returncode']==1 and job['all_processes_closed'] and not job['descendants_terminated']
        assert b'FileNotFoundError' in error and (expected.encode('ascii') in error or repr(expected)[1:-1].encode('ascii') in error)
        assert not p.OUT.exists()
        assert before=={n:source_closure(SDK.parent/n) for n in before}
        assert all(record(source/r['workspace_path'])=={k:r[k] for k in ('bytes','sha256')} for r in rows)
        state.update(complete=True,producer_root=own['root_commit'],source_records=rows,ast_files=len(rows),all_five_sdks_unchanged=True,
            inherited_boundary_function_unchanged=True,launch=record(REVIEW/'launch.json'),
            unqualified_cli_owned_job=job,unqualified_cli_rejected_before_outputs=True,
            pipeline_source_accepted=True,runtime_requires_publication_and_direct_parent_owned_job=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(REVIEW/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_frozen_control_pipeline_source_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/frozen-control298-source-job-01',
            memory_bytes=3*1024**3,maximum_processes=64,maximum_wall_seconds=1800) as owned:job=owned.wait()
        state['owned_job']=job;proof=read(REVIEW/'verification.json');state['verification']=dict(path=str(REVIEW/'verification.json'),**record(REVIEW/'verification.json'))
        assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']
        assert proof['finished'] and proof['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
