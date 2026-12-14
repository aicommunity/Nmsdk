"""Read the original closed Native396 once a Git-bound reading recipe is ready.

No Native launch, claim, reservation, settlement or retry. This entry is only
parsed during source qualification; its actual recipe requires closed records
and a separately captured live-kernel Native identity which do not yet exist.
"""
import ast
import importlib.util
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

assert socket.gethostname().upper()=='AQUA3060'
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE=C.parent/'nmsdk-axone-timelearner'
OWN=C/'native23-read403-source-01'
OWNER=C/'native23-read403-owner-01'
OUT=D/'Reviews/native23-read403-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0]=[str(OWN),str(SDK)]
from native_test_extension import git,read,record,save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def dependencies(directory):
    prefix='Scripts.StructTrain.AxoneTimeLearner.'
    for name in ('joint_calibration_observation','joint_calibration_series','native_threshold_proposal_reading',
                 'native23_calibration_reading','readiness21_closed_reading','scoped_native_process_reading'):
        module=load(prefix+name,directory/(name+'.py'));sys.modules[name]=module
    load('own_feedback_trace_reading',directory/'own_feedback_trace_reading.py')
    module=load(prefix+'native23_own_feedback_case_reading',directory/'native23_own_feedback_case_reading.py')
    sys.modules['native23_own_feedback_case_reading']=module
    load(prefix+'native23_closed_composition',directory/'native23_closed_composition.py')
    return load(prefix+'native23_archive_reading',directory/'native23_archive_reading.py')


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def declaration():
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    for package in own['packs']:
        path=OWN/package['name'];assert record(path)=={k:package[k] for k in ('bytes','sha256')}
        with path.open('rb') as stream:
            done=subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],
                stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    assert Path(__file__).read_bytes()==git(GIT,CACHE,'show',own['root_commit']+':'+own['workspace_path'])
    for row in own['files']:
        path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
        assert path.read_bytes()==git(GIT,CACHE,'show',own['root_commit']+':'+row['workspace_path'])
        if path.suffix=='.py':ast.parse(path.read_bytes(),filename=str(path))
    assert git(GIT,CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
    assert record(OWN/'protocol.json')==own['policy_record']
    assert (OWN/'protocol.json').read_bytes()==git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path'])
    policy=read(OWN/'protocol.json')
    assert policy['kind']=='axone_native23_independent_closed_reading' and policy['schema_version']==1
    assert policy['source_only'] is False and policy['actual_reading_allowed'] is True
    assert policy['models_allowed'] is False and policy['compiler_allowed'] is False
    assert policy['automatic_native_retry_allowed'] is False and policy['full_P8_accepted'] is False
    assert policy['limits']==dict(memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=14400)
    assert policy['native_policy_record']==record(OWN/'native396-protocol.json')
    assert (OWN/'native396-protocol.json').read_bytes()==git(GIT,CACHE/'Bin','show',
        own['bin_commit']+':Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-first-actual-joint-native23-backend395-v1.json')
    return own,policy


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(complete=False,models_executed=False,compiler_executed=False,native_repeated=False,
               independent_reading_complete=False,full_P8_accepted=False)
    try:
        own,policy=declaration();module=dependencies(OWN)
        qowner=module.bound(policy['qualification_owner'],1024**2)
        proof=module.bound(policy['qualification_proof'],1024**2)
        assert qowner['finished'] and qowner['complete'] and natural(qowner['owned_job'])
        assert qowner['verification']==policy['qualification_proof'] and proof['complete']
        assert proof['qualified_test_cases']==16 and proof['retained_passed_test_cases']==15
        assert proof['original_source_tests']==dict(tests_run=16,failures=0,errors=1,skipped=0)
        assert proof['targeted_source_tests']==dict(tests_run=1,failures=0,errors=0,skipped=0)
        assert proof['only_failed_fixture_test_repeated'] is True and proof['production_module_unchanged'] is True
        assert proof['actual_negative391_archive_and_quantity_read'] and proof['actual_artifact_chain_read']
        assert proof['qualified_reader_entry_record']==record(__file__)
        assert proof['qualified_archive_module_record']==record(OWN/'native23_archive_reading.py')
        native_policy=read(OWN/'native396-protocol.json')
        assert native_policy['attempt_id']=='joint-cal-own-feedback23-backend395-9475c9f5-n15-01'
        # Original worker was independently observed live before Native creation.
        owner=module.bound(policy['native_owner'],1024**2)
        assert owner['owned_job']['process_times']['creation_filetime']=='134412325386635700'
        sealer=load('native23_read403_archive_root',OWN/'archive_sealer.py')
        before=source_closure(SDK)
        result=module.read_closed_bundle(D,native_policy,owner_ref=policy['native_owner'],
            pointer_ref=policy['native_pointer'],permanent_claim=policy['permanent_claim_path'],
            witness_ref=policy['kernel_witness'],source_root=SDK,
            git_blob=lambda repo,commit,path:git(GIT,CACHE/repo,'show',commit+':'+path),
            gitlink=lambda commit,path:git(GIT,CACHE,'rev-parse',commit+':'+path).decode().strip(),
            verify_runtime=verify_runtime,source_closure=source_closure,root_identity=sealer.root_identity)
        save(OUT/'independent-reading.json',result)
        assert source_closure(SDK)==before
        state.update(complete=True,producer_root=own['root_commit'],independent_reading_complete=True,
            engineering_gate_accepted=result['engineering_gate_accepted'],
            original_native_checks_passed=result['original_native_checks_passed'],
            original_models_executed=result['original_models_executed'],base_sdk_unchanged=True,
            reading=dict(path=str(OUT/'independent-reading.json'),**record(OUT/'independent-reading.json')))
    except Exception:
        state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    # Refuse templates before allocating any worker or output namespace.
    policy=read(OWN/'protocol.json')
    assert policy['source_only'] is False and policy['actual_reading_allowed'] is True
    OWNER.mkdir(exist_ok=False)
    state=dict(complete=False,models_executed=False,native_repeated=False,full_P8_accepted=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],
                         output=C/'native23-read403-job-01',memory_bytes=1024**3,
                         maximum_processes=16,maximum_wall_seconds=14400) as owned:
            job=owned.wait()
        state['owned_job']=job
        if (OUT/'verification.json').is_file():
            state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
            state['complete']=natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
