"""Author all joint-Cal inputs and compile changed units /Zs on .15 only."""
import ast
import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import traceback
import unittest

assert socket.gethostname().upper()=='AQUA3060'
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1')
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
BUILD=Path(r'C:\Projects\nmsdk-axone-builds\686dbaf1-axone-packet-ready-release-01')
OWN=C/'joint-calibration376-source-01';OUT=D/'Reviews/joint-calibration376-01'
OWNER=C/'joint-calibration376-owner-01';SOURCE=OUT/'source'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''),GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',AXONE_READER_SOURCE_ROOT=str(SOURCE))
sys.path[:0]=[str(OWN),str(SDK)]
from native_test_extension import argv,saved_compiler_environment
from owned_compiler_auxiliaries import compiler_auxiliary_scope
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure

AX='Scripts/StructTrain/AxoneTimeLearner/'
UNIT='Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp'
INC='Tests/Integration/Support/AxoneArborThresholdCalibrationChecks.inc'
CORE='Libraries/Nmsdk-PulseLib/Core/'
NEW=('TimeLearner/AxoneArborThresholdCalibration.h','TimeLearner/AxoneArborThresholdCalibration.cpp')


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as stream:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw)<=1024**2
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())


def git(repo,*args):
    return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)


def blob(repo,root,path):return git(repo,'show',root+':'+path)


def materialize(path,raw):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as stream:stream.write(raw)
    return record(path)


def declaration():
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    for package in own['packs']:
        path=OWN/package['name'];assert record(path)=={k:package[k] for k in ('bytes','sha256')}
        with path.open('rb') as stream:
            done=subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    assert git(CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
    assert git(CACHE,'rev-parse',own['root_commit']+':Libraries/Nmsdk-PulseLib').decode().strip()==own['pulse_commit']
    for row in own['files']:
        path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
        assert path.read_bytes()==blob(CACHE,own['root_commit'],row['workspace_path'])
        if path.suffix=='.py':ast.parse(path.read_bytes())
    raw=blob(CACHE/'Bin',own['bin_commit'],own['policy_workspace_path'])
    assert raw==(OWN/'protocol.json').read_bytes() and record(OWN/'protocol.json')==own['policy_record']
    policy=json.loads(raw);assert policy['kind']=='axone_p8_joint_calibration_source_protocol'
    assert policy['runtime_execution_allowed'] is False and policy['models_allowed'] is False
    gate=policy['compiler_lifecycle_qualification']
    for key in ('proof','owner'):
        ref=gate[key];assert record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')}
    proof=read(gate['proof']['path']);owner=read(gate['owner']['path']);job=owner['owned_job']
    assert proof['complete'] and owner['complete'] and proof['source_tests']==dict(tests_run=11,failures=0,errors=0,skipped=0)
    assert job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']
    return own,policy


def prepare(own,policy):
    records={}
    names=git(CACHE,'ls-tree','-r','--name-only',own['root_commit'],'--','Tests/Integration').decode().splitlines()
    assert len(names)>=218 and UNIT in names and INC in names
    for name in names:records[name]=materialize(SOURCE/name,blob(CACHE,own['root_commit'],name))
    for row in own['files']:
        name=row['workspace_path']
        if name.startswith(AX) and name.endswith('.py'):records[name]=materialize(SOURCE/name,(OWN/row['name']).read_bytes())
    for name in NEW:records[CORE+name]=materialize(SOURCE/(CORE+name),blob(CACHE/'Libraries/Nmsdk-PulseLib',own['pulse_commit'],'Core/'+name))
    baseline=git(CACHE,'diff-tree','--no-commit-id','--name-only','-r',policy['previous_root'],own['root_commit'],'--','Tests/Integration').decode().splitlines()
    assert set(baseline)=={UNIT,INC},baseline
    changes=git(CACHE/'Libraries/Nmsdk-PulseLib','diff-tree','--no-commit-id','--name-only','-r',policy['previous_pulse'],own['pulse_commit'],'--','Core').decode().splitlines()
    assert set(changes)=={'Core/'+n for n in NEW},changes
    for name in ('p8_common_input_panels.py','p8_joint_calibration.py','test_p8_joint_calibration.py'):
        ast.parse((SOURCE/AX/name).read_bytes())
    sys.path.insert(0,str(SOURCE/AX))
    panels=importlib.import_module('p8_common_input_panels')
    paths=[panels.corpus_path(s) for s in panels.SPANS]
    paths.append(panels.PANEL_BASE+'index.json')
    paths.extend(panels.PANEL_BASE+panels.identifier(s,n,p,o)+'.json' for s in panels.SPANS for n in panels.RECIPIENTS for p in panels.POLICIES for o in range(8))
    for name in paths:records['Bin/'+name]=materialize(SOURCE/'Bin'/name,blob(CACHE/'Bin',own['bin_commit'],name))
    save(OUT/'source-records.json',dict(records=records,root=own['root_commit'],pulse=own['pulse_commit'],bin=own['bin_commit']))
    return records


def syntax(own,policy,environment):
    cache=BUILD/'CMakeCache.txt';ninja_file=BUILD/'build.ninja';before={str(p):record(p) for p in (cache,ninja_file)}
    programs=[line.split('=',1)[1] for line in cache.read_text().splitlines() if line.startswith('CMAKE_MAKE_PROGRAM:')]
    assert len(programs)==1 and os.path.samefile(programs[0],r'C:\Qt\Tools\Ninja\ninja.exe')
    done=subprocess.run([programs[0],'-C',str(BUILD),'-t','commands','Test_PulseLib_StorageComponents'],capture_output=True,creationflags=0x08000000)
    assert done.returncode==0 and 0<len(done.stdout)<=32*1024**2
    commands=done.stdout.decode('utf-8-sig').splitlines();compiler=Path(policy['compiler']);results=[]
    for target,template in ((CORE+NEW[1],CORE+'TimeLearner/AxoneThresholdCalibration.cpp'),(UNIT,UNIT)):
        selected=[]
        for line in commands:
            if Path(template).name not in line:continue
            args=argv(line);matches=[i for i,a in enumerate(args) if a.replace('\\','/').endswith('/'+template)]
            if not matches:continue
            assert len(matches)==1;args[matches[0]]=str(SOURCE/target);selected.append(args)
        assert len(selected)==1,(target,len(selected));args=selected[0];assert os.path.samefile(args[0],compiler)
        adapted=[];skip=False
        for arg in args[1:]:
            if skip:skip=False;continue
            low=arg.lower();assert not arg.startswith('@') and not low.startswith(('/yc','/yu','/fa','/fr'))
            if low in ('/fo','/fd','/fp'):skip=True;continue
            if low.startswith(('/fo','/fd','/fp')) or low in ('/c','-c','/fs','/showincludes'):continue
            assert low not in ('/link','/ld','/e','/ep','/p')
            arg=arg.replace(str(SDK/'Tests/Integration'),str(SOURCE/'Tests/Integration')).replace((SDK/'Tests/Integration').as_posix(),(SOURCE/'Tests/Integration').as_posix())
            adapted.append(arg)
        assert not skip
        adapted+=['/I'+str(SOURCE/'Libraries/Nmsdk-PulseLib/Core'),'/I'+str(SDK/'Libraries/Nmsdk-PulseLib/Core/TimeLearner'),
            '/I'+str(SOURCE/'Tests/Integration/Libraries'),'/Zs']
        folder=OUT/Path(target).stem;folder.mkdir();response=folder/'syntax.rsp'
        response.write_text(subprocess.list2cmdline(adapted)+'\n',encoding='utf-8')
        with (folder/'stdout.log').open('xb') as stdout,(folder/'stderr.log').open('xb') as stderr:
            run=subprocess.run([str(compiler),'@'+str(response)],cwd=folder,env=environment,stdout=stdout,stderr=stderr,creationflags=0x08000000,timeout=900)
        result=dict(workspace_path=target,returncode=run.returncode,source=record(SOURCE/target),response=record(response),
            stdout=record(folder/'stdout.log'),stderr=record(folder/'stderr.log'),compiler=dict(path=str(compiler),**record(compiler)))
        save(folder/'syntax.json',result);results.append(result);assert run.returncode==0,'actual_cpp_syntax_refused:'+target
        assert not any(p.suffix.lower() in ('.obj','.pdb','.exe','.dll') for p in folder.iterdir())
    assert {str(p):record(p) for p in (cache,ninja_file)}==before
    return results


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_p8_joint_calibration_source_qualification',complete=False,models_executed=False,
        native_fixture_bodies_executed=False,full_runtime_linked=False,training_repeated=False,
        independent_Cal_Test_performed=False,full_P8_accepted=False)
    try:
        own,policy=declaration();before=source_closure(SDK)
        assert before['root']['head']=='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
        assert shutil.disk_usage(D).free>=32*1024**3
        records=prepare(own,policy)
        module=importlib.import_module('test_p8_joint_calibration');suite=unittest.defaultTestLoader.loadTestsFromModule(module)
        stream=io.StringIO();tested=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        (OUT/'source-tests.log').write_bytes(stream.getvalue().encode())
        state['source_tests']=dict(tests_run=tested.testsRun,failures=len(tested.failures),errors=len(tested.errors),skipped=len(tested.skipped))
        assert tested.testsRun==policy['expected_source_tests']==14 and not tested.failures and not tested.errors and not tested.skipped
        design=importlib.import_module('p8_joint_calibration');panels=importlib.import_module('p8_common_input_panels')
        loader=lambda path:(SOURCE/'Bin'/path).read_bytes()
        generated=design.configuration_set(loader);assert len(generated)==400
        assert generated==design.configuration_set(loader),'nondeterministic_joint_calibration_inputs'
        rows=[]
        for name,raw in sorted(generated.items()):rows.append(dict(workspace_path=name,**materialize(OUT/'generated'/name,raw)))
        index=dict(kind='axone_p8_joint_calibration_source_index',schema_version=1,runtime_execution_allowed=False,
            producer_root=own['root_commit'],pulse_source=own['pulse_commit'],bin_source=own['bin_commit'],condition_count=400,
            files=rows,models_executed=False,full_P8_accepted=False)
        save(OUT/'generated'/design.BASE/'index.json',index)
        text=(SOURCE/INC).read_text();import re
        count=len(re.findall(r'TEST(?:_F)?\(AxoneArbor(?:CalibrationProjection|ThresholdCalibrationCheck),',text))
        assert count==policy['declared_cpp_fixtures']==20
        state.update(producer_root=own['root_commit'],pulse_source=own['pulse_commit'],bin_source=own['bin_commit'],
            generated_conditions=400,generated_index=record(OUT/'generated'/design.BASE/'index.json'),declared_cpp_fixtures=count)
        save(OUT/'progress.json',state)
        profile=policy['compiler_environment_record'];compiler=Path(policy['compiler'])
        with compiler_auxiliary_scope(OUT,timeout_seconds=900):
            environment=saved_compiler_environment(profile,compiler,OUT);state['syntax']=syntax(own,policy,environment)
        assert source_closure(SDK)==before
        assert all(record(SOURCE/name)==ref for name,ref in records.items())
        assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=policy['maximum_output_bytes']
        state.update(complete=True,actual_Msvc_Zs_units=2,sdk_unchanged=True,source_only=True,
            actual_joint_Cal_Test_and_full_P8_scientific_matrix_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_p8_joint_calibration_source_owner',complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'joint-calibration376-job-01',
            memory_bytes=4*1024**3,maximum_processes=16,maximum_wall_seconds=3600) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        state['complete']=job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated'] and read(OUT/'verification.json')['complete']
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
