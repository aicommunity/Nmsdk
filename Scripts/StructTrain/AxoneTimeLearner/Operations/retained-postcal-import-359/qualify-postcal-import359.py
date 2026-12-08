"""Qualify Python/C++ metadata binding; never execute the new NModel recorder."""
import ast
import ctypes
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
import traceback
import unittest

assert socket.gethostname().upper()=='AQUA3060'
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'postcal-import359-source-01';OWNER=C/'postcal-import359-owner-01';OUT=D/'Reviews/postcal-import359-source-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''),GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')
sys.path[:0]=[str(OWN),str(SDK/'Scripts/StructTrain/AxoneTimeLearner'),str(SDK)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def read(path,maximum=1024**2):
    path=Path(path);assert 0<path.stat().st_size<=maximum
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as f:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())


def save(path,value,maximum=1024**2):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
    assert len(raw)<=maximum
    with Path(path).open('xb') as f:f.write(raw)
    return record(path)


def git(repo,*args):
    return subprocess.check_output([str(GIT),'--no-optional-locks','-c','gc.auto=0',
        '-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def compile_probe():
    cache=Path(r'C:\Projects\nmsdk-axone-builds\b80d969b-main-peer-host-release-01\CMakeCache.txt')
    cache_record=record(cache);text=cache.read_text()
    compiler=Path(re.search(r'^CMAKE_CXX_COMPILER:STRING=(.+)$',text,re.M)[1])
    qt=Path(re.search(r'^Qt5Core_DIR:PATH=(.+)$',text,re.M)[1]).parents[2]
    assert str(compiler).lower().endswith(r'msvc\14.40.33807\bin\hostx64\x64\cl.exe')
    assert qt==Path(r'C:\Qt\5.15.2\msvc2019_64')
    vcvars=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat')
    build=OUT/'cpp';build.mkdir();exe=build/'postcal_import_probe.exe'
    command='call "'+str(vcvars)+'" -vcvars_ver=14.40 > "'+str(build/'compiler-environment.log')+'" 2>&1 && where cl.exe > "'+str(build/'compiler-path.txt')+'" && '
    command+='"'+str(compiler)+'" /nologo /std:c++20 /EHsc /O2 /MD /DNDEBUG /DQT_CORE_LIB /DQT_NO_DEBUG '
    command+='/I"'+str(qt/'include')+'" /I"'+str(qt/'include/QtCore')+'" "'+str(OWN/'AxoneRetainedPostCalImportProbe.cpp')+'" '
    command+='/Fo"'+str(build/'probe.obj')+'" /Fe"'+str(exe)+'" /link /LIBPATH:"'+str(qt/'lib')+'" Qt5Core.lib'
    cmd=build/'compile.cmd';cmd.write_text('@echo off\n'+command+'\nexit /b %errorlevel%\n',encoding='ascii',newline='\r\n')
    env=dict(os.environ,VSCMD_SKIP_SENDTELEMETRY='1')
    with (build/'compile.stdout.log').open('xb') as out,(build/'compile.stderr.log').open('xb') as err:
        done=subprocess.run(['cmd.exe','/d','/c',str(cmd)],stdout=out,stderr=err,cwd=build,env=env,timeout=300,creationflags=0x08000000)
    assert done.returncode==0
    assert Path((build/'compiler-path.txt').read_text(encoding='utf-8-sig').splitlines()[0])==compiler
    return exe,qt,dict(cache_path=str(cache),cache_record=cache_record,
        compiler=dict(path=str(compiler),**record(compiler)),
        vcvars=dict(path=str(vcvars),**record(vcvars)),
        qt_link_library=dict(path=str(qt/'lib/Qt5Core.lib'),**record(qt/'lib/Qt5Core.lib')),
        qt_core=dict(path=str(qt/'bin/Qt5Core.dll'),**record(qt/'bin/Qt5Core.dll')))


def wait_auxiliaries():
    windows=_Windows();deadline=time.monotonic()+900;last=[]
    while True:
        try:
            pids=windows.pids(None)
            assert os.getpid() in pids
            last=[pid for pid in pids if pid!=os.getpid()]
            if not last:return dict(all_auxiliaries_closed_naturally=True,last_owned_pids=pids)
        except EvidenceError as error:
            if 'incomplete_windows_job_membership' not in str(error):raise
        assert time.monotonic()<deadline,'metadata_auxiliary_natural_exit_wait_expired'
        time.sleep(2)


def worker():
    OUT.mkdir(exist_ok=False)
    result=dict(kind='axone_retained_postcal_import_source_qualification',finished=False,complete=False,
        models_executed=False,actual_cold_import_verified=False,p7_parent_admitted=False,full_P7_accepted=False,
        native_recorder_translation_unit_compiled=False,compiler_scope='QtCore_metadata_probe_only',
        numeric_trace_audit_repeated=False)
    try:
        kernel=ctypes.WinDLL('kernel32',use_last_error=True);kernel.GetCurrentProcess.restype=ctypes.c_void_p
        kernel.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_uint32]
        assert kernel.SetPriorityClass(kernel.GetCurrentProcess(),0x4000)
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
        for row in own['packs']:
            path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
            with path.open('rb') as f:done=subprocess.run([str(GIT),'-C',str(CACHE/row['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        assert git(CACHE,'show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
        assert git(CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
        for row in own['files']:
            path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
            assert git(CACHE,'show',own['root_commit']+':'+row['workspace_path'])==path.read_bytes()
            if path.suffix=='.py':ast.parse(path.read_bytes())
        for row in own['bin_files']:
            path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
            assert git(CACHE/'Bin','show',own['bin_commit']+':'+row['workspace_path'])==path.read_bytes()
        policy=read(OWN/'protocol.json')
        assert policy['expected_python_tests']==18 and policy['expected_cpp_refusals']==18 and policy['actual_parent_count']==10
        assert policy['model_execution_allowed'] is False and policy['maximum_output_bytes']==128*1024**2
        assert policy['limits']==dict(memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=1800)
        before=source_closure(SDK)
        spec=importlib.util.spec_from_file_location('test_retained_postcal_import',OWN/'test_retained_postcal_import.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        stream=io.StringIO();tests=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(module))
        (OUT/'source-tests.log').write_bytes(stream.getvalue().encode())
        result['python_tests']=dict(tests_run=tests.testsRun,failures=len(tests.failures),errors=len(tests.errors),skipped=len(tests.skipped))
        assert result['python_tests']==dict(tests_run=18,failures=0,errors=0,skipped=0)
        import retained_postcal_import as parent
        assert Path(parent.__file__).resolve().parent==OWN
        import retained_postcal_state as states
        state_index=read(OWN/'states-index.json');assert len(state_index['states'])==10
        cold=read(OWN/'cold-plan.json')
        assert cold['kind']=='axone_retained_postcal_cold_import_plan' and cold['engineering_only'] is True
        assert cold['runtime_execution_allowed'] is True and cold['primary_scientific_replicates']==0 and cold['model_calculate_calls']==0
        assert cold['training_performed'] is False and cold['calibration_performed'] is False and cold['full_P7_accepted'] is False
        assert cold['cases']==[dict(model_id=r['model_id'],state_record={k:r[k] for k in ('workspace_path','bytes','sha256')}) for r in state_index['states']]
        original_policy=read(OWN/'audit-policy355.json')
        capsules=OUT/'capsules';capsules.mkdir();rows=[]
        for ordinal,row in enumerate(state_index['states'],60):
            path=OWN/f'state-{ordinal:03d}.json'
            assert record(path)=={k:row[k] for k in ('bytes','sha256')}
            state=read(path);assert state['model_id']==states.CASES[ordinal-60]
            context=parent.read_parent(D,state,original_policy,canonical,full=False)
            assert context['full_original_archive_inventories_verified'] is False
            capsule={k:context[k] for k in ('state','original_job','partial','condition','corpus','study','lock','archive','calibration')}
            capsule.update(native_status=context['native']['status'],
                audit_owner=read(state['audit_reference']['owner']['path']),
                audit_proof=read(state['audit_reference']['proof']['path']))
            name=f'case{ordinal:03d}.json';rows.append(dict(name=name,**save(capsules/name,capsule,64*1024**2)))
            assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<policy['maximum_output_bytes']
        index=capsules/'index.json';save(index,dict(kind='axone_postcal_import_metadata_capsules',cases=rows))
        result['actual_python_parents_verified']=10
        exe,qt,profile=compile_probe();result['compiler_profile']=profile
        env=dict(os.environ,PATH=str(qt/'bin')+';'+os.environ.get('PATH',''))
        done=subprocess.run([str(exe),str(index)],capture_output=True,env=env,cwd=exe.parent,timeout=300,creationflags=0x08000000)
        (OUT/'cpp-probe.stdout.log').write_bytes(done.stdout);(OUT/'cpp-probe.stderr.log').write_bytes(done.stderr)
        assert done.returncode==0
        cpp=json.loads(done.stdout);assert cpp['complete'] is True and cpp['actual_parents']==10 and cpp['refusals']==18
        assert cpp['models_executed'] is False and cpp['cold_import_verified'] is False and cpp['p7_parent_admitted'] is False
        assert Path(cpp['loaded_qt_core'])==qt/'bin/Qt5Core.dll'
        result['cpp_probe']=cpp;result['auxiliary_closure']=wait_auxiliaries()
        assert record(profile['cache_path'])==profile['cache_record']
        assert source_closure(SDK)==before
        assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<policy['maximum_output_bytes']
        result.update(complete=True,producer_root=own['root_commit'],compiled_sdk_unchanged=True,
            actual_metadata_capsules=rows,executable=dict(path=str(exe),**record(exe)),
            global_accounted_catalog_and_actual_native_cold_import_still_required=True)
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;save(OUT/'verification.json',result)
    return 0 if result['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state=dict(kind='axone_retained_postcal_import_source_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],
                output=D/'Reviews/postcal-import359-source-job-01',memory_bytes=3*1024**3,
                maximum_processes=16,maximum_wall_seconds=1800) as child:job=child.wait()
        state['owned_job']=job
        if (OUT/'verification.json').exists():
            state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
            state['complete']=natural(job) and read(OUT/'verification.json')['complete'] is True
        else:state['worker_verification_missing']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
