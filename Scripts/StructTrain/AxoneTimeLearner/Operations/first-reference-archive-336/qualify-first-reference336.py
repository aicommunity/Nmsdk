"""Qualify the first-reference7 capture parser using synthetic faults and the frozen real recipe."""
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
BASE=Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'first-reference336-source-01';OWNER=C/'first-reference336-owner-01';OUT=D/'Reviews/first-reference336-source-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path.insert(0,str(BASE))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as f:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw)<=1024**2
    with Path(path).open('xb') as f:f.write(raw)


def git(*args):
    return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(CACHE),*args],creationflags=0x08000000)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_first_reference336_archive_source_qualification',finished=False,complete=False,models_executed=False,
        native7_executed=False,old_native13_promoted=False,scientific_gain_series_read=False,full_P8_accepted=False)
    inputs={}
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record'];ast.parse(Path(__file__).read_bytes())
        for item in own['packs']:
            pack=C/item['name'];assert record(pack)=={k:item[k] for k in ('bytes','sha256')}
            with pack.open('rb') as f:done=subprocess.run([str(GIT),'-C',str(CACHE/item['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        assert git('show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
        assert git('rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
        raw=subprocess.check_output([str(GIT),'-C',str(CACHE/'Bin'),'show',own['bin_commit']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-feedback-first-reference-archive-reader-source-v1.json'],creationflags=0x08000000)
        policy=json.loads(raw);assert policy['synthetic_fault_tests']==22 and policy['expected_conditions']==7 and not policy['runtime_execution_allowed']
        before=source_closure(BASE)
        tools=OUT/'tools';tools.mkdir()
        for name in ('feedback_first_reference_reading.py','test_feedback_first_reference_reading.py','feedback_first_reference_archive.py','test_feedback_first_reference_archive.py'):
            raw=git('show',own['root_commit']+':Scripts/StructTrain/AxoneTimeLearner/'+name);ast.parse(raw);(tools/name).write_bytes(raw)
        sys.path.insert(0,str(tools));reader=load('feedback_first_reference_reading',tools/'feedback_first_reference_reading.py')
        assert policy['expected_gains']==list(reader.GAINS) and policy['expected_samples_per_condition']==601 and policy['potential_units']=='arbitrary_model_units'
        os.environ['AXONE_ARCHIVE_RECIPE']=str(D/'Reviews/first-reference335-source-01/candidate-recipe.json')
        recipe_path=Path(os.environ['AXONE_ARCHIVE_RECIPE']);inputs[str(recipe_path)]=record(recipe_path)
        assert inputs[str(recipe_path)]==dict(bytes=6050,sha256='411348ad41c3e6daac662e349ce6189322281bb41eb49cbb3c612a3a6efc4f05')
        tests=load('test_feedback_first_reference_archive',tools/'test_feedback_first_reference_archive.py')
        stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        (OUT/'source-tests.log').write_text(stream.getvalue());state['tests']=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        assert state['tests']==dict(tests_run=22,failures=0,errors=0,skipped=0)
        for name in ('feedback_first_reference_reading.py','test_feedback_first_reference_reading.py'):
            path='Scripts/StructTrain/AxoneTimeLearner/'+name
            assert git('show','750ea3da59fa4cfbd185aaece07ff02cbf237060:'+path)==(tools/name).read_bytes()
        assert all(record(path)==value for path,value in inputs.items()) and source_closure(BASE)==before
        state.update(complete=True,producer_root=own['root_commit'],original_recipe_unchanged=True,inputs=inputs,
            synthetic_fixture_conditions=7,synthetic_fixture_samples=4207,retained_actual_gain_series_read=False,
            full_seal_verified=False,quantity_settlement_verified=False,execution_attested=False,base_sdk_unchanged=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_first_reference336_archive_source_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/first-reference336-source-job-01',
            memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=900) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        assert natural(job) and read(OUT/'verification.json')['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
