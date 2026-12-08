"""Qualify and declare ten real retained states; no model, compiler or trace audit."""
import ast
import ctypes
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

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C/'postcal-state358-source-01'
OWNER = C/'postcal-state358-owner-01'
OUT = D/'Reviews/postcal-state358-source-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''),
                  GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0')
sys.path[:0] = [str(OWN), str(SDK/'Scripts/StructTrain/AxoneTimeLearner'), str(SDK)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path):
    path=Path(path); assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    assert len(raw)<=1024**2
    with Path(path).open('xb') as stream:stream.write(raw)
    return record(path)


def git(repo,*args):
    return subprocess.check_output([str(GIT),'--no-optional-locks','-c','gc.auto=0',
        '-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0
            and job['all_processes_closed'] and not job['descendants_terminated'])


def worker():
    OUT.mkdir(exist_ok=False)
    result=dict(kind='axone_retained_postcal_state_source_qualification',finished=False,complete=False,
        models_executed=False,compiler_executed=False,numeric_trace_audit_repeated=False,
        actual_cold_import_verified=False,p7_parent_admitted=False,full_P7_accepted=False)
    try:
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.GetCurrentProcess.restype=ctypes.c_void_p
        kernel.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_uint32]
        assert kernel.SetPriorityClass(kernel.GetCurrentProcess(),0x4000)
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
        for row in own['packs']:
            path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
            with path.open('rb') as stream:
                done=subprocess.run([str(GIT),'-C',str(CACHE/row['repository_path']),'index-pack','--stdin'],
                    stdin=stream,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        assert git(CACHE,'show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
        assert git(CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
        for row in own['files']:
            path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
            assert git(CACHE,'show',own['root_commit']+':'+row['workspace_path'])==path.read_bytes()
            if path.suffix=='.py':ast.parse(path.read_bytes())
        policy=read(OWN/'protocol.json')
        assert json.loads(git(CACHE/'Bin','show',own['bin_commit']+':'+own['protocol_path']))==policy
        assert policy['expected_source_tests']==20 and policy['model_execution_allowed'] is False
        assert policy['limits']==dict(memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=1800)
        ref=policy['audit_reference']
        for row in (ref['owner'],ref['proof']):
            assert record(row['path'])=={k:row[k] for k in ('bytes','sha256')}
        before=source_closure(SDK);assert before['root']['head']=='b80d969ba8fdd93227673bb6a48047aa28b70c42'
        os.environ['AXONE_POSTCAL_STATE_PROTOCOL']=str(OWN/'protocol.json')
        spec=importlib.util.spec_from_file_location('test_retained_postcal_state',OWN/'test_retained_postcal_state.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        stream=io.StringIO()
        tests=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(module))
        (OUT/'source-tests.log').write_bytes(stream.getvalue().encode())
        result['tests']=dict(tests_run=tests.testsRun,failures=len(tests.failures),errors=len(tests.errors),skipped=len(tests.skipped))
        assert result['tests']==dict(tests_run=20,failures=0,errors=0,skipped=0)
        import retained_postcal_state as parent
        assert Path(parent.__file__).resolve().parent==OWN
        rows=parent.audit(read(ref['owner']['path']),read(ref['proof']['path']),ref)
        states=OUT/'states';states.mkdir();declared=[]
        prefix='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/retained-postcal-parent-states-v1/'
        for row in rows:
            name=row['case_id']+'.json';value=parent.state(ref,row)
            declared.append(dict(model_id=row['case_id'],workspace_path=prefix+name,**save(states/name,value)))
        index=dict(kind='axone_retained_postcal_parent_state_index',schema_version=1,
            scope='all-ten-g06-parent-states',states=declared,audit_reference=ref,
            model_count=10,full_p7_scope_parents=310,full_p7_scope_batches=16740,
            runtime_execution_allowed=False,p7_parent_admitted=False,
            actual_cold_import_verified=False,scientific_matrix_complete=False)
        index_record=save(OUT/'states-index.json',index)
        for row in (ref['owner'],ref['proof']):
            assert record(row['path'])=={k:row[k] for k in ('bytes','sha256')}
        assert source_closure(SDK)==before
        assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<8*1024**2
        result.update(complete=True,producer_root=own['root_commit'],compiled_sdk_unchanged=True,
            actual_audit_reference=ref,actual_states_declared=10,states=declared,index_record=index_record,
            full_global_catalog_still_required=True,python_cpp_binding_and_actual_cold_import_still_required=True)
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;save(OUT/'verification.json',result)
    return 0 if result['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state=dict(kind='axone_retained_postcal_state_source_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],
                output=D/'Reviews/postcal-state358-source-job-01',
                memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=1800) as child:
            job=child.wait()
        state['owned_job']=job
        if (OUT/'verification.json').exists():
            state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
            state['complete']=natural(job) and read(OUT/'verification.json')['complete'] is True
        else:state['worker_verification_missing']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
