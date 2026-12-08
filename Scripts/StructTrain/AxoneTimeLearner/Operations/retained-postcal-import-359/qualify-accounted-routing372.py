"""Qualify accounted310 authoring and QtCore contracts on .15; no model calls."""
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
OLD=C/'postcal-binding367-source-01';OWN=C/'accounted-routing372-source-02'
SOURCE=OWN/'source';AX=SOURCE/'Scripts/StructTrain/AxoneTimeLearner'
META=C/'accounted-routing372-git-02';OUT=D/'Reviews/accounted-routing372-02'
OWNER=C/'accounted-routing372-owner-02'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''),GIT_NO_LAZY_FETCH='1',AXONE_READER_SOURCE_ROOT=str(SOURCE))
sys.path.insert(0,str(SDK))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def read(path,maximum=16*1024**2):
    path=Path(path);assert 0<path.stat().st_size<=maximum
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as stream:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw)<=16*1024**2
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def declaration():
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record'];assert not META.exists()
    done=subprocess.run([str(GIT),'init','--bare','--initial-branch=axone_metadata',str(META)],capture_output=True,creationflags=0x08000000)
    assert done.returncode==0
    pack=OWN/own['pack']['name'];assert record(pack)=={key:own['pack'][key] for key in ('bytes','sha256')}
    with pack.open('rb') as stream:done=subprocess.run([str(GIT),'-C',str(META),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
    assert done.returncode==0;(META/'shallow').write_text(own['root_commit']+'\n',encoding='ascii')
    def blob(root,path):return subprocess.check_output([str(GIT),'-C',str(META),'show',root+':'+path],creationflags=0x08000000)
    for row in own['files']:
        path=OWN/row['name'];assert record(path)=={key:row[key] for key in ('bytes','sha256')}
        assert path.read_bytes()==blob(own['root_commit'],row['workspace_path'])
        if path.suffix=='.py':ast.parse(path.read_bytes())
    assert blob(own['bin_commit'],own['policy_workspace_path'])==(OWN/'protocol.json').read_bytes()
    assert record(OWN/'protocol.json')==own['policy_record']
    assert subprocess.check_output([str(GIT),'-C',str(META),'rev-parse',own['root_commit']+':Bin'],creationflags=0x08000000).decode().strip()==own['bin_commit']
    policy=read(OWN/'protocol.json');assert policy['kind']=='axone_accounted_parent_routing_qualification_protocol'
    assert policy['schema_version']==1 and policy['model_execution_allowed'] is False
    previous=policy['previous_python_observation']
    for key in ('proof','owner','log'):
        ref=previous[key];assert record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')}
    prior=read(previous['proof']['path']);prior_owner=read(previous['owner']['path']);job=prior_owner['owned_job']
    assert prior['finished'] and not prior['complete'] and prior_owner['finished'] and not prior_owner['complete']
    assert job['execution']=='process_error' and job['validity']=='valid' and job['returncode']==1
    assert job['all_processes_closed'] and not job['descendants_terminated']
    assert prior['source_tests']==dict(tests_run=141,failures=0,errors=0,skipped=0,suites={
        'test_accounted_parent_catalog':20,'test_accounted_parent_routing':34,'test_retained_p7_parent':14,
        'test_retained_postcal_p7_parent':16,'test_robustness_native_contract':24,'test_robustness_batch_reader':33})
    assert 'tested.testsRun' in prior['error'] and 'cpp_probe' not in prior
    proof=D/'Reviews/postcal-binding367-closed-review-01/verification.json'
    assert record(proof)==policy['closed_projection_review'];assert read(proof)['complete']
    old=read(OLD/'source.json');assert old['root_commit']=='0876b31443b08f9822a10947f12544d60a5326d1'
    for row in old['files']+old['bin_files']:
        if not row['name'].startswith('source/'):continue
        source=OLD/row['name'];assert record(source)=={key:row[key] for key in ('bytes','sha256')}
        destination=OWN/row['name'];destination.parent.mkdir(parents=True,exist_ok=True)
        with destination.open('xb') as stream:stream.write(source.read_bytes())
    for row in own['files']:
        if row['workspace_path']==own['workspace_path'] or row['name']=='Register-AxoneOwnedPipeline.ps1':continue
        destination=SOURCE/row['workspace_path'];destination.parent.mkdir(parents=True,exist_ok=True)
        destination.write_bytes((OWN/row['name']).read_bytes())
    sys.path[:0]=[str(AX),str(SOURCE)]
    import Scripts.StructTrain.AxoneTimeLearner as package
    package.__path__.insert(0,str(AX))
    return own,policy


def compile_probe():
    path=D/'Reviews/native-extension361-build-04/compiler-environment.json'
    assert record(path)==dict(bytes=5491,sha256='42102501fd126c2dd46b8b41c1aa526a87047c94f9621ec77bfa4dc82a8a6f14')
    profile=read(path);assert profile['kind']=='axone_compiler_environment_paths'
    allowed={'PATH','INCLUDE','LIB','LIBPATH','VCINSTALLDIR','VSINSTALLDIR','VCTOOLSINSTALLDIR','VCTOOLSVERSION',
             'WINDOWSSDKDIR','WINDOWSSDKVERSION','UNIVERSALCRTSDKDIR','UCRTVERSION','VSCMD_ARG_TGT_ARCH'}
    variables=profile['variables'];assert set(variables)<=allowed and variables['VCTOOLSVERSION'].startswith('14.40.33807')
    assert variables['VSCMD_ARG_TGT_ARCH']=='x64'
    compiler_record=read(D/'Reviews/native-extension361-build-04/build-inputs.json')['compiler']
    compiler=Path(compiler_record['path']);assert record(compiler)=={key:compiler_record[key] for key in ('bytes','sha256')}
    environment=dict(os.environ,**variables,VSCMD_SKIP_SENDTELEMETRY='1')
    for key in ('CL','_CL_','LINK'):environment.pop(key,None)
    qt=Path(r'C:\Qt\5.15.2\msvc2019_64');environment['PATH']=str(qt/'bin')+';'+environment['PATH']
    build=OUT/'cpp';build.mkdir();exe=build/'accounted-catalogue-probe.exe'
    arguments=[str(compiler),'/nologo','/std:c++20','/EHsc','/O2','/MD','/DNDEBUG','/DQT_CORE_LIB','/DQT_NO_DEBUG',
        '/I'+str(qt/'include'),'/I'+str(qt/'include/QtCore'),'/I'+str(SOURCE/'Tests/Integration/Support'),
        str(SOURCE/'Tests/Integration/Support/AxoneAccountedParentCatalogProbe.cpp'),'/Fo'+str(build/'probe.obj'),'/Fe'+str(exe),
        '/link','/LIBPATH:'+str(qt/'lib'),'Qt5Core.lib']
    with (build/'compile.stdout.log').open('xb') as stdout,(build/'compile.stderr.log').open('xb') as stderr:
        done=subprocess.run(arguments,stdout=stdout,stderr=stderr,cwd=build,env=environment,timeout=300,creationflags=0x08000000)
    assert done.returncode==0,'accounted_header_probe_compile_failed'
    save(build/'compiler-profile.json',dict(saved_environment=dict(path=str(path),**record(path)),compiler=compiler_record,
        environment_bootstrap_executed=False,vcvars_executed=False,vcpkg_executed=False))
    return exe,qt,environment


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_accounted_parent_routing_qualification',complete=False,models_executed=False,
        training_repeated=False,calibration_performed=False,production_Native_executed=False,full_P7_accepted=False,
        actual310_catalogue_generated=False,original_unknown_auxiliary_preserved=True)
    try:
        own,policy=declaration();before=source_closure(SDK)
        suite=unittest.TestSuite();counts={}
        for name in policy['python_suites']:
            module=importlib.import_module(name);assert Path(module.__file__).resolve().is_relative_to(AX)
            tests=unittest.defaultTestLoader.loadTestsFromModule(module);counts[name]=tests.countTestCases()
            assert counts[name]>0;suite.addTests(tests)
        stream=io.StringIO();tested=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        (OUT/'source-tests.log').write_bytes(stream.getvalue().encode())
        state['source_tests']=dict(tests_run=tested.testsRun,failures=len(tested.failures),errors=len(tested.errors),skipped=len(tested.skipped),suites=counts)
        assert tested.testsRun==policy['expected_source_tests']==sum(counts.values()) and not tested.failures and not tested.errors and not tested.skipped
        fixture=importlib.import_module('test_accounted_parent_catalog');routing=importlib.import_module('test_accounted_parent_routing')
        queue,owner,plan=fixture.terminal()
        original=read(SOURCE/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/main-matrix-26x10-v1/plan.json')
        synthetic=OUT/'synthetic-contract-only.json'
        save(synthetic,dict(catalogue=fixture.AccountedCatalogue.fixture,reference=routing.reference(),original_plan=original,queue=queue,owner=owner,queue_plan=plan))
        actual=D/'Reviews/accounted-collection371-01/ready-parents.json'
        assert record(actual)==policy['actual210_progress_inventory']
        exe,qt,environment=compile_probe()
        with (OUT/'cpp-probe.stdout.log').open('xb') as stdout,(OUT/'cpp-probe.stderr.log').open('xb') as stderr:
            done=subprocess.run([str(exe),str(synthetic),str(actual)],stdout=stdout,stderr=stderr,cwd=exe.parent,env=environment,timeout=300,creationflags=0x08000000)
        assert done.returncode==0,'accounted_header_probe_refused'
        cpp=read(OUT/'cpp-probe.stdout.log');assert cpp['complete'] and cpp['actual_metadata_rows']==210 and cpp['refusals']==policy['expected_cpp_refusals']
        assert cpp['synthetic_catalogue_selected_types']==4 and not cpp['models_executed'] and not cpp['full_P7_accepted']
        assert Path(cpp['loaded_qt_core'])==qt/'bin/Qt5Core.dll';state['cpp_probe']=cpp
        from owned_compiler_auxiliaries import wait_nonconsole_auxiliaries
        state['compiler_auxiliaries']=wait_nonconsole_auxiliaries(timeout_seconds=900,observation_path=OUT/'compiler-auxiliary-timeout.json')
        assert source_closure(SDK)==before and record(actual)==policy['actual210_progress_inventory']
        assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=policy['maximum_output_bytes']
        state.update(complete=True,producer_root=own['root_commit'],compiled_sdk_unchanged=True,source_tests_only=True,
            previous_141_passed_with_20_duplicate_imported_fixture_tests=True,previous_whole_qualification_accepted=False,
            full_production_TU_actual310_catalogue_and_scientific_P7_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_accounted_parent_routing_owner',complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'accounted-routing372-job-02',
            memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=1800) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        state['complete']=natural(job) and read(OUT/'verification.json')['complete']
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
