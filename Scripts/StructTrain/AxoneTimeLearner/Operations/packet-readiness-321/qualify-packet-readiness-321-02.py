"""Compile the owned dataset-readiness fix and real test unit with MSVC /Zs."""
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import traceback

assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\d23db61e');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
BUILD=Path(r'C:\Projects\nmsdk-axone-builds\d23db61e-axone-startup-release-01')
OWN=C/'packet-readiness321-source-02';OWNER=C/'packet-readiness321-owner-02';OUT=D/'Reviews/packet-readiness321-source-02'
BASE_ROOT='d23db61ea8a51d341b88c1be1fb756560437b141';BASE_PULSE='20ba64b25c398c3c7c57d77d3eebcd8b6073463e'
PULSE='a4ea9b145a6b2c2e69aa45d251c915b26b06f4b4';PREFIX='Scripts/StructTrain/AxoneTimeLearner/'
UNIT='Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp';INC='Tests/Integration/Support/AxoneArborInterleavedTrainingChecks.inc'
CORE='Libraries/Nmsdk-PulseLib/Core/';CHANGED='TimeLearner/AxoneArborInterleavedTraining.cpp'
PROTO='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/packet-readiness-source-v2/diagnostic-contract.json'
H285=PREFIX+'Operations/native175-repair-284/qualify-bank-feedback-285.py'
H309=PREFIX+'Operations/arbor-recognition-309/qualify-arbor-recognition-309.py'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''));sys.path.insert(0,str(SDK))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as stream:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,allow_nan=False)+'\n').encode();assert len(raw)<=1024**2
    Path(path).write_bytes(raw)


def git(repo,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)


def tree(repo,commit,prefix):
    result={}
    for row in git(repo,'ls-tree','-r','-z',commit,'--',prefix).split(b'\0'):
        if not row:continue
        meta,name=row.split(b'\t',1);mode,kind,oid=meta.decode().split();assert mode in ('100644','100755') and kind=='blob';result[name.decode()]=oid
    return result


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);sys.modules[name]=value;spec.loader.exec_module(value);return value


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def worker():
    OUT.mkdir(exist_ok=False);state=dict(kind='axone_packet_readiness321_source_and_syntax',finished=False,complete=False,syntax=[],
        models_executed=False,native_tests_executed=False,runtime_linked=False,object_files_emitted=False,
        physical_hypothesis_verified=False,old_native_repeated=False,full_P8_accepted=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record'];ast.parse(Path(__file__).read_bytes())
        for item in own['packs']:
            path=C/item['name'];assert record(path)=={key:item[key] for key in ('bytes','sha256')}
            with path.open('rb') as stream:done=subprocess.run([str(GIT),'-C',str(CACHE/item['repository_path']),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        root=own['root_commit'];assert git(CACHE,'show',root+':'+own['workspace_path'])==Path(__file__).read_bytes()
        assert git(CACHE,'rev-parse',root+':Libraries/Nmsdk-PulseLib').decode().strip()==PULSE
        assert git(CACHE,'rev-parse',root+':Bin').decode().strip()==own['bin_commit']
        before={name:source_closure(SDK.parent/name) for name in ('2d04abb4','4429c5d8','3fad7436','732244a2','ce7def2e','b80d969b','d23db61e')}
        tests=tree(CACHE,root,'Tests/Integration');previous=tree(CACHE,'3fd997ae342e319dd2a561d78f64756a02aa429c','Tests/Integration')
        assert {name for name in set(tests)|set(previous) if tests.get(name)!=previous.get(name)}=={INC}
        pulse_repo=CACHE/'Libraries/Nmsdk-PulseLib';core=tree(pulse_repo,PULSE,'Core');previous_core=tree(pulse_repo,'7b6f3e48f74b2a31f08a3163866ec966764ced57','Core')
        assert {name for name in set(core)|set(previous_core) if core.get(name)!=previous_core.get(name)}=={'Core/'+CHANGED}
        assert len(tests)+len(core)==618
        original_core=tree(pulse_repo,BASE_PULSE,'Core')
        changes={name for name in set(core)|set(original_core) if core.get(name)!=original_core.get(name)}
        assert changes=={'Core/'+CHANGED,'Core/TimeLearner/AxoneArborRecognitionCapture.h','Core/TimeLearner/AxoneArborRecognitionCapture.cpp'}
        source=OUT/'source';records=[]
        contents=[(name,git(CACHE,'cat-file','blob',oid)) for name,oid in tests.items()]
        contents += [(CORE+name[len('Core/'):],git(pulse_repo,'cat-file','blob',core[name])) for name in sorted(changes)]
        contents += [(name,git(CACHE,'show',root+':'+name)) for name in (H285,H309)]
        for name,raw in contents:
            path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);records.append(dict(workspace_path=name,**record(path)))
        raw=git(CACHE/'Bin','show',own['bin_commit']+':'+PROTO);protocol=json.loads(raw)
        assert protocol['new_pulse_source']==PULSE and not protocol['runtime_execution_allowed'] and not protocol['physical_hypothesis_verified']
        assert protocol['CPP_namespace_files']==618 and protocol['interleaved_fixture_count']==30 and protocol['future_targeted_count']==21
        names=re.findall(r'TEST_F\(AxoneArborInterleavedTrainingCheck,\s*(\w+)\)',(source/INC).read_text())
        old_names=re.findall(r'TEST_F\(AxoneArborInterleavedTrainingCheck,\s*(\w+)\)',git(CACHE,'show',BASE_ROOT+':'+INC).decode())
        assert len(names)==len(set(names))==30 and len(old_names)==26
        assert set(names)-set(old_names)==set(protocol['new_fixture_names']) and set(old_names)<=set(names)
        assert len(protocol['future_targeted_test_ids'])==len(set(protocol['future_targeted_test_ids']))==21
        assert set(protocol['future_targeted_test_ids'])<= {'AxoneArborInterleavedTrainingCheck.'+name for name in names}
        save(source/'protocol.json',protocol);records.append(dict(workspace_path='protocol.json',**record(source/'protocol.json')))
        assert memory()['available_physical_bytes']>=8*1024**3 and shutil.disk_usage(D).free>=64*1024**3
        cache,ninja=BUILD/'CMakeCache.txt',BUILD/'build.ninja';cache_before,ninja_before=record(cache),record(ninja)
        done=subprocess.run([r'C:\Qt\Tools\Ninja\ninja.exe','-C',str(BUILD),'-t','commands','Test_PulseLib_StorageComponents'],capture_output=True,creationflags=0x08000000)
        assert done.returncode==0 and 0<len(done.stdout)<=32*1024**2
        parser=module('packet321_parser',SDK/(PREFIX+'Run-Server15ArborSyntaxPreflight.py'))
        syntax=module('packet321_syntax',source/H285);syntax.SDK=SDK;syntax.REVIEW=OUT
        auxiliaries=module('packet321_auxiliaries',source/H309);auxiliaries.OUT=OUT
        state.update(producer_root=root,pulse_source=PULSE,bin_commit=own['bin_commit'],CPP_namespace_files=618,
            new_fixture_names=protocol['new_fixture_names'],future_targeted_test_ids=protocol['future_targeted_test_ids'],source_records=records,
            phase='actual_two_unit_syntax')
        save(OUT/'verification.json',state)
        try:
            for target in (CORE+CHANGED,UNIT):
                commands=[]
                for line in done.stdout.decode('utf-8-sig').splitlines():
                    if Path(target).name not in line:continue
                    args=parser.argv(line);indices=[i for i,arg in enumerate(args) if arg.replace('\\','/').endswith('/'+target)]
                    if not indices:continue
                    assert len(indices)==1;args[indices[0]]=str(source/target)
                    args.extend(['/I'+str(source/'Libraries/Nmsdk-PulseLib/Core'),'/I'+str(SDK/'Libraries/Nmsdk-PulseLib/Core/TimeLearner')])
                    commands.append(dict(workspace_path=target,command=subprocess.list2cmdline(args)))
                assert len(commands)==1
                state['syntax'].append(syntax.syntax(source,target,dict(source_root=str(SDK),commands=commands),parser));save(OUT/'verification.json',state)
        finally:
            auxiliaries.wait_compiler_auxiliaries(state)
        assert record(cache)==cache_before and record(ninja)==ninja_before
        assert all(record(source/row['workspace_path'])=={key:row[key] for key in ('bytes','sha256')} for row in records)
        assert before=={name:source_closure(SDK.parent/name) for name in before}
        state.update(complete=True,actual_zero_return_syntax_units=2,all_seven_sdks_unchanged=True,phase='source_syntax_only_runtime_and_native21_still_required')
    except Exception:state['complete']=False;state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_packet_readiness321_source_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/packet-readiness321-job-02',
            memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=2400) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        assert natural(job) and read(OUT/'verification.json')['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
