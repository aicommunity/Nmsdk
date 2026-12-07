"""Read the original closed SDK333 evidence under a bounded Job; never rebuild."""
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
CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\ae208e34')
BASE=SDK.parent/'686dbaf1'
OWN=C/'sdk333-closure340-source-01'
OWNER=C/'sdk333-closure340-owner-01'
OUT=D/'Reviews/sdk333-closure340-01'
JOBDIR=D/'Reviews/sdk333-closure340-job-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
PREFIX='Scripts/StructTrain/AxoneTimeLearner/Operations/sdk333-closure-340/'
POLICY='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-sdk333-closed-build-audit-v1.json'
os.environ.update(GIT_NO_LAZY_FETCH='1',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0]=[str(OWN),str(BASE)]
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
import closed_build_records as checks

PINS={
 'owner':(C/'feedback-sdk333-owner-01/result.json',242432,'fd79a7c2a5b041a2008502af433378a8a5ea2be198e572e3f81d97a3cb8af1ad'),
 'controller':(C/'feedback-sdk333-owner-01/build-controller/result.json',2767,'a62a14b558b04375161fa068bf14a5589813bad359d684cc604cd8f7ffe9a9c6'),
 'observer':(C/'feedback-sdk333-owner-01/auxiliary-observer.json',176880,'cadce794104cb3c4a0df24231736cc8b47dd93917e4b4086884552c94d6f2cba'),
 'job':(D/'Reviews/feedback-sdk333-build-01/result.json',811,'f48f8b07ddb3618ccbed7273bc01b6a45f1a67a6edb241945a78b6354dbbb215'),
 'identity':(D/'Reviews/feedback-sdk333-build-01/owned-process.json',271,'717aa44834b4e1bdde1822e0384d79ce00e32cda86699ebc7e9b9b2b13078d8b'),
 'request':(D/'Reviews/feedback-sdk333-build-01/request.json',727,'85606f46e4bfd5492fd643ba2fd5fda8c4e88e15dd3f0008dfc4552f9f0b84c6'),
 'built':(D/'Builds/build-axone-feedback-reference-ae208e34-01/build-result.json',584,'17bdd70c071065302ea4c86f8480014810a400ac432e0e00eb052a38f58b95b0'),
}
INVENTORY=C/'feedback-sdk333-owner-01/build-controller/native-inventory.stdout.log'


def record(path):
    path=Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def save(path,value):
    raw=(json.dumps(value,indent=2,allow_nan=False)+'\n').encode()
    assert len(raw)<=1024**2
    temp=path.with_suffix('.writing');temp.write_bytes(raw);os.replace(temp,path)


def git(repo,*args):
    return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def evidence():
    result={}
    for key,(path,size,digest) in PINS.items():
        assert record(path)==dict(bytes=size,sha256=digest)
        result[key]=dict(path=str(path),bytes=size,sha256=digest)
    assert record(INVENTORY)==dict(bytes=579432,sha256='2969043432959587fc6feeda0c50c6bafcd3b37b4899cb92613980cecbe5a6f0')
    result['inventory']=dict(path=str(INVENTORY),**record(INVENTORY))
    return result


def closures():
    return {name:source_closure(SDK.parent/name) for name in
        ('2d04abb4','4429c5d8','3fad7436','732244a2','ce7def2e','b80d969b','d23db61e','686dbaf1','ae208e34')}


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_sdk333_postclosure_compilation_audit340',finished=False,complete=False,
        models_executed=False,compiler_repeated=False,inventory_command_repeated=False,
        original_owner_promoted=False,runtime_artifact_admission_complete=False)
    save(OUT/'verification.json',state)
    try:
        own=checks.read(OWN/'source.json')
        assert record(__file__)==own['entry_record']
        for item in own['packs']:
            path=OWN/item['name'];assert record(path)=={key:item[key] for key in ('bytes','sha256')}
            with path.open('rb') as stream:
                result=subprocess.run([str(GIT),'-C',str(CACHE/item['repository_path']),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
            assert result.returncode==0
        for item in own['files']:
            path=OWN/item['name'];assert record(path)=={key:item[key] for key in ('bytes','sha256')}
            assert git(CACHE,'show',own['producer_root_commit']+':'+PREFIX+item['name'])==path.read_bytes()
            ast.parse(path.read_bytes())
        assert git(CACHE,'show',own['producer_root_commit']+':'+PREFIX+Path(__file__).name)==Path(__file__).read_bytes()
        assert git(CACHE,'rev-parse',own['producer_root_commit']+':Bin').decode().strip()==own['config_bin_commit']
        policy=json.loads(git(CACHE/'Bin','show',own['config_bin_commit']+':'+POLICY))
        assert policy['kind']=='axone_sdk333_postclosure_compilation_audit' and not policy['runtime_execution_allowed']
        assert policy['source_tests_expected']==16 and policy['limits']==dict(memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=3600)
        before_records=evidence();before=closures()
        records={key:checks.read(row[0]) for key,row in PINS.items()}
        entry=C/'prepare-build-feedback-sdk-333.py'
        assert record(entry)==dict(bytes=29227,sha256='63347336b370fbfaf7255938119010891f5f231d49c8e5f337a82727b1954ca9')
        assert records['request']['entry']==file_record(entry)
        assert git(CACHE,'show',checks.ROOT+':Scripts/StructTrain/AxoneTimeLearner/Operations/feedback-sdk-333/'+entry.name)==entry.read_bytes()
        tools=D/'Reviews/first-reference335-source-01/tools'
        helper_path=tools/'feedback_first_reference_runtime_contract.py'
        assert record(helper_path)==dict(bytes=16693,sha256='2b62218e71f261875fa05238681016ad19d20060a9c11ad742886fe3fdf9f9e7')
        assert git(CACHE,'show','6086d958d7f1b5aa7befb9620b21f4feecccad64:Scripts/StructTrain/AxoneTimeLearner/'+helper_path.name)==helper_path.read_bytes()
        sys.path.insert(0,str(tools))
        helper=importlib.import_module('feedback_first_reference_runtime_contract')
        assert Path(helper.__file__).resolve()==helper_path.resolve()
        required,selected=helper.required_inventory(SDK)
        ids=checks.linked_ids(INVENTORY.read_bytes())
        state['actual_closed_build']=checks.validate(records,required,selected,ids,before['ae208e34'])
        save(OUT/'fault-inputs.json',dict(paths={key:str(row[0]) for key,row in PINS.items()},
             required=sorted(required),selected=selected,inventory=str(INVENTORY),actual_source=before['ae208e34']))
        os.environ['AXONE_SDK340_INPUTS']=str(OUT/'fault-inputs.json')
        tests=importlib.import_module('test_closed_build_records')
        log=io.StringIO();result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        (OUT/'source-tests.log').write_text(log.getvalue(),encoding='utf-8')
        state['source_tests']=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        assert result.testsRun==16 and result.wasSuccessful() and not result.skipped
        assert evidence()==before_records and closures()==before
        assert record(entry)==dict(bytes=29227,sha256='63347336b370fbfaf7255938119010891f5f231d49c8e5f337a82727b1954ca9')
        state.update(complete=True,producer_root=own['producer_root_commit'],config_bin_commit=own['config_bin_commit'],
            original_evidence=before_records,compiled_source_closure=before['ae208e34'],
            all_nine_source_closures_unchanged=True,cache=dict(path=str(Path(r'C:\Projects\nmsdk-axone-builds')/helper.BUILD_NAME/'CMakeCache.txt'),
                **record(Path(r'C:\Projects\nmsdk-axone-builds')/helper.BUILD_NAME/'CMakeCache.txt')),
            old_strict_artifact335_not_launched=True,first_native7_started=False,
            next_action='separate_versioned_artifact_and_runtime_admission_preserving_auxiliary_unknowns')
    except Exception:
        state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:
        return worker()
    assert not sys.argv[1:]
    own=checks.read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state=dict(kind='axone_sdk333_postclosure_audit340_owner',finished=False,complete=False,models_executed=False)
    save(OWNER/'initial.json',state)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOBDIR,
                memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=3600) as owned:
            job=owned.wait()
        state['owned_job']=job
        state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        assert natural(job) and checks.read(OUT/'verification.json')['complete']
        state['complete']=True
    except Exception:
        state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':
    raise SystemExit(main())
