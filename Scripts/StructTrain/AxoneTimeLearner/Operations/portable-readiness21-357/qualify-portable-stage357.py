"""Qualify portable staging helpers on .15, without unpacking a model SDK."""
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
BASE=Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'portable-stage357-source-01';OWNER=C/'portable-stage357-owner-01';OUT=D/'Reviews/portable-stage357-source-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''),GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',AXONE_STAGE_GIT=str(GIT))
sys.path[:0]=[str(OWN),str(BASE)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2;return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as stream:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def save(path,value):
    with Path(path).open('xb') as stream:stream.write((json.dumps(value,indent=2,allow_nan=False)+'\n').encode())


def git(repo,*args):
    return subprocess.check_output([str(GIT),'--no-optional-locks','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def worker():
    OUT.mkdir(exist_ok=False);state=dict(kind='axone_portable_stage357_source_qualification',finished=False,complete=False,
        models_executed=False,node_stage_executed=False,compiler_executed=False,native21_started=False,full_P8_accepted=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
        for row in own['packs']:
            path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
            with path.open('rb') as stream:
                done=subprocess.run([str(GIT),'-C',str(CACHE/row['repository_path']),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        assert git(CACHE,'show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
        assert git(CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
        rows=[]
        for row in own['files']:
            path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
            assert git(CACHE,'show',own['root_commit']+':'+row['workspace_path'])==path.read_bytes()
            if path.suffix=='.py':ast.parse(path.read_bytes())
            rows.append(dict(name=row['name'],**record(path)))
        policy=json.loads(git(CACHE/'Bin','show',own['bin_commit']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-readiness21-node-stage-v3.json'))
        assert policy['expected_source_tests']==47 and policy['runtime_execution_allowed'] is False
        before=source_closure(BASE);fixtures=OUT/'fixtures';fixtures.mkdir();os.environ['AXONE_PORTABLE_FIXTURE_ROOT']=str(fixtures)
        suite=unittest.TestSuite();stream=io.StringIO()
        for name in ('test_portable_index_cache','test_portable_parallel_inventory','test_portable_readiness21','test_portable_recovered_bundle_admission'):
            spec=importlib.util.spec_from_file_location(name,OWN/(name+'.py'));module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(module))
        result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);(OUT/'source-tests.log').write_text(stream.getvalue(),encoding='utf-8')
        state['source_tests']=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        assert state['source_tests']==dict(tests_run=47,failures=0,errors=0,skipped=0)
        # Exercise the new adapter on real closed356 documents before node I/O.
        expected=own['actual_bundle_records']
        assert expected==policy['actual_bundle_records']
        for row in expected.values():assert record(row['path'])=={k:row[k] for k in ('bytes','sha256')}
        index=read(expected['index']['path'])
        contents_path=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Readiness21\326-03\contents.json')
        assert record(contents_path)=={k:index['contents'][k] for k in ('bytes','sha256')}
        assert contents_path.stat().st_size<=64*1024**2
        contents=json.loads(contents_path.read_bytes())
        import portable_recovered_bundle_admission as recovered
        assert Path(recovered.__file__).resolve().parent==OWN
        actual=recovered.admit(index,contents,read(expected['owner']['path']),read(expected['proof']['path']),
            read(expected['original']['path']),index_record={k:expected['index'][k] for k in ('bytes','sha256')},
            proof_record={k:expected['proof'][k] for k in ('bytes','sha256')},
            original_record={k:expected['original'][k] for k in ('bytes','sha256')})
        save(OUT/'actual-bundle-admission.json',actual)
        assert source_closure(BASE)==before
        state.update(complete=True,producer_root=own['root_commit'],base_sdk_unchanged=True,source_records=rows,
            actual_git_index_refresh_tested=True,extra_or_changed_working_bytes_rejected=True,actual_schema2_publisher_admitted=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_portable_stage357_source_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/portable-stage357-source-job-01',
                memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=1800) as child:job=child.wait()
        state['owned_job']=job
        if (OUT/'verification.json').exists():
            state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
            state['complete']=natural(job) and read(OUT/'verification.json')['complete'] is True
        else:state['worker_verification_missing']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
