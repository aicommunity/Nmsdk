"""Qualify seven first-reference fixtures; no model, linker or old Native rerun."""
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
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
BUILD=Path(r'C:\Projects\nmsdk-axone-builds\686dbaf1-axone-packet-ready-release-01')
OWN=C/'feedback329-source-01';OWNER=C/'feedback329-owner-01';OUT=D/'Reviews/feedback329-source-01'
PREFIX='Scripts/StructTrain/AxoneTimeLearner/'
UNIT='Tests/Integration/Libraries/Test_PulseLib_AxoneManagedTraining.cpp'
INC='Tests/Integration/Support/AxoneFeedbackFeasibilityChecks.inc'
PROTO='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/feedback-first-reference-gain-v1/'
H285=PREFIX+'Operations/native175-repair-284/qualify-bank-feedback-285.py'
H309=PREFIX+'Operations/arbor-recognition-309/qualify-arbor-recognition-309.py'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path.insert(0,str(SDK))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory


def read(path):
    path=Path(path);assert 0<path.stat().st_size<=1024**2
    return json.loads(path.read_bytes())


def record(path):
    path=Path(path)
    with path.open('rb') as f:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,allow_nan=False)+'\n').encode();assert len(raw)<=1024**2
    Path(path).write_bytes(raw)


def git(repo,*args):
    return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);sys.modules[name]=value;spec.loader.exec_module(value);return value


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def worker():
    OUT.mkdir(exist_ok=False);state=dict(kind='axone_feedback329_source_syntax',finished=False,complete=False,models_executed=False,
        native_tests_executed=False,runtime_linked=False,object_files_emitted=False,feedback_feasibility_measured=False,full_P8_accepted=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record'];ast.parse(Path(__file__).read_bytes())
        for item in own['packs']:
            path=C/item['name'];assert record(path)=={k:item[k] for k in ('bytes','sha256')}
            with path.open('rb') as f:done=subprocess.run([str(GIT),'-C',str(CACHE/item['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        root=own['root_commit'];assert git(CACHE,'show',root+':'+own['workspace_path'])==Path(__file__).read_bytes()
        assert git(CACHE,'rev-parse',root+':Bin').decode().strip()==own['bin_commit']
        before={n:source_closure(SDK.parent/n) for n in ('2d04abb4','4429c5d8','3fad7436','732244a2','ce7def2e','b80d969b','d23db61e','686dbaf1')}
        assert before['686dbaf1']['root']['head']=='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
        for name in ('Libraries/Nmsdk-PulseLib','Rdk'):
            assert git(CACHE,'rev-parse',root+':'+name).decode().strip()==before['686dbaf1'][name]['head']
        changed=git(CACHE,'diff-tree','--no-commit-id','--name-only','-r',before['686dbaf1']['root']['head'],root,'--','Tests/Integration').decode().splitlines()
        assert set(changed)=={UNIT,INC,'Tests/Integration/Support/AxoneBankFeedbackControl.h'}
        source=OUT/'source';records=[]
        entries=[r for r in git(CACHE,'ls-tree','-r','-z',root,'--','Tests/Integration').split(b'\0') if r]
        contents=[]
        for row in entries:
            meta,name=row.split(b'\t',1);mode,kind,oid=meta.decode().split();assert kind=='blob' and mode in ('100644','100755')
            contents.append((name.decode(),git(CACHE,'cat-file','blob',oid)))
        contents.extend((name,git(CACHE,'show',root+':'+name)) for name in (H285,H309))
        for name,raw in contents:
            path=source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);records.append(dict(workspace_path=name,**record(path)))
        protocol=json.loads(git(CACHE/'Bin','show',own['bin_commit']+':'+PROTO+'protocol.json'))
        assert protocol['gains']==[0,.005,.02,.05,.1,.2,.5] and protocol['runtime_execution_allowed'] is False
        assert protocol['potential_units']=='arbitrary_model_units' and protocol['baseline']['native_repeated'] is False
        assert protocol['first_presentation']==dict(purpose='CapturingReferences',input_index=0,maximum_actual_presentations=1,full_training=False,bank_writes=False,delay_writes=False)
        text=(source/INC).read_text(encoding='utf-8')
        ids=[a+'.'+b for a,b in re.findall(r'TEST_F\((\w+),\s*(\w+)\)',text)]
        assert ids==protocol['expected_test_ids'] and len(ids)==len(set(ids))==7
        conditions=[]
        for tag,gain,test in zip(('0000','0005','0020','0050','0100','0200','0500'),protocol['gains'],ids):
            value=json.loads(git(CACHE/'Bin','show',own['bin_commit']+':'+PROTO+'conditions/'+tag+'.json'))
            assert value['test_id']==test and value['feedback_gain']==gain and value['maximum_actual_presentations']==1 and value['expected_samples']==601 and not value['runtime_execution_allowed']
            conditions.append(value)
        save(source/'protocol.json',protocol);save(source/'conditions.json',conditions)
        state.update(producer_root=root,bin_commit=own['bin_commit'],fixture_ids=ids,source_records=records,declared_conditions=7,phase='source_syntax_only')
        save(OUT/'verification.json',state)
        assert memory()['available_physical_bytes']>=8*1024**3 and shutil.disk_usage(D).free>=64*1024**3
        cache,ninja=BUILD/'CMakeCache.txt',BUILD/'build.ninja';cache_before,ninja_before=record(cache),record(ninja)
        done=subprocess.run([r'C:\Qt\Tools\Ninja\ninja.exe','-C',str(BUILD),'-t','commands','Test_PulseLib_StorageComponents'],capture_output=True,creationflags=0x08000000)
        assert done.returncode==0 and 0<len(done.stdout)<=32*1024**2
        parser=module('feedback329_parser',SDK/(PREFIX+'Run-Server15ArborSyntaxPreflight.py'))
        syntax=module('feedback329_syntax',source/H285);syntax.SDK=SDK;syntax.REVIEW=OUT
        auxiliary=module('feedback329_auxiliary',source/H309);auxiliary.OUT=OUT
        commands=[]
        for line in done.stdout.decode('utf-8-sig').splitlines():
            if Path(UNIT).name not in line:continue
            args=parser.argv(line);indices=[i for i,a in enumerate(args) if a.replace('\\','/').endswith('/'+UNIT)]
            if not indices:continue
            assert len(indices)==1;args[indices[0]]=str(source/UNIT)
            commands.append(dict(workspace_path=UNIT,command=subprocess.list2cmdline(args)))
        assert len(commands)==1
        try:state['syntax']=syntax.syntax(source,UNIT,dict(source_root=str(SDK),commands=commands),parser)
        finally:auxiliary.wait_compiler_auxiliaries(state)
        assert record(cache)==cache_before and record(ninja)==ninja_before
        assert all(record(source/r['workspace_path'])=={k:r[k] for k in ('bytes','sha256')} for r in records)
        assert before=={n:source_closure(SDK.parent/n) for n in before}
        state.update(complete=True,all_eight_sdks_unchanged=True,actual_zero_return_syntax_units=1)
    except Exception:state['complete']=False;state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_feedback329_source_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/feedback329-source-job-01',
            memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=2400) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        assert natural(job) and read(OUT/'verification.json')['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
