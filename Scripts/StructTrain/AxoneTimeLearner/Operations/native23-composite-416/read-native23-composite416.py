"""Read available composite Cal evidence while retaining missing physical tree binding.

No Native launch, claim, reservation, settlement or retry. This entry is only
qualified with four targeted tests before reading; its recipe binds closed records
and the independently captured original live-kernel Native identity.
"""
import ast
import importlib.util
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
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE=C.parent/'nmsdk-axone-timelearner'
OWN=C/'native23-composite416-source-01'
OWNER=C/'native23-composite416-owner-01'
OUT=D/'Reviews/native23-composite416-01'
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
    load(prefix+'native23_recorded_layout',directory/'native23_recorded_layout.py')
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
    assert policy['kind']=='axone_native23_composite_evidence_closed_reading' and policy['schema_version']==1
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
        previous_owner=module.bound(policy['previous_owner'],1024**2)
        previous_proof=module.bound(policy['previous_proof'],1024**2)
        previous=module.bound(policy['previous_reading'],1024**2)
        assert previous_owner['finished'] and previous_owner['complete'] and natural(previous_owner['owned_job'])
        assert previous_owner['verification']==policy['previous_proof']
        assert previous_proof['complete'] and previous_proof['independent_reading_complete']
        assert previous_proof['reading']==policy['previous_reading'] and not previous_proof['engineering_gate_accepted']
        assert previous['two_full_inventories_equal'] and previous['files_read']==154
        assert previous['bytes_read']==103014695 and previous['original_models_executed'] is None
        assert previous['lifecycle']['complete'] and previous['lifecycle']['capture']['complete']
        errors=[row.get('physical_reading_error') for row in previous['cases']['cases']]
        assert errors.count('ValueError: joint_cal_observation_native_cal_edit_observation_binding')==5
        assert not previous['cases']['unassigned_artifacts'] and not previous['cases']['physical_reading_complete']
        source=policy['saved_layout_source_ref']
        assert record(source['path'])=={key:source[key] for key in ('bytes','sha256')}
        raw=Path(source['path']).read_bytes()
        assert raw==git(GIT,CACHE,'show',policy['compiled_save_root']+':'+policy['compiled_save_workspace_path'])
        expression=b'filePath("AxoneNativeProbe/"+QString::fromLatin1(::testing::UnitTest::GetInstance()->current_test_info()->name()))'
        assert expression in raw and policy['recorded_directory_layout']=='inherited_axone_native_probe'
        assert previous_proof['source_tests']==dict(tests_run=10,failures=0,errors=0,skipped=0)
        implementation=policy['delay_implementation_git']
        assert git(GIT,CACHE/implementation['repository_path'],'rev-parse',
                   implementation['commit']+':'+implementation['workspace_path']).decode().strip()==implementation['blob_oid']
        raw=git(GIT,CACHE/implementation['repository_path'],'show',
                implementation['commit']+':'+implementation['workspace_path'])
        assert b'next=std::nextafter(double(tick)/state.frequency,std::numeric_limits<double>::infinity())' in raw
        assert b'std::floor(current*state.frequency)!=tick' in raw
        assert policy['native_runtime_profile']==dict(soma_channels=2,delay_rounding='native_nextafter_history')
        composite=policy['composite_implementation_git']
        assert git(GIT,CACHE/composite['repository_path'],'rev-parse',
                   composite['commit']+':'+composite['workspace_path']).decode().strip()==composite['blob_oid']
        raw=git(GIT,CACHE/composite['repository_path'],'show',composite['commit']+':'+composite['workspace_path'])
        assert b'{"tree",tree},{"receiver",receiver}' in raw and b'{"frequency_hz",int(frequency)}' in raw
        assert policy['unbound_cal_tree'] is True and policy['physical_binding_acceptance_allowed'] is False
        prefix='Scripts.StructTrain.AxoneTimeLearner.'
        for name in ('test_joint_calibration_observation','test_joint_calibration_series',
                     'test_native_threshold_proposal_reading','test_native23_calibration_reading'):
            load(prefix+name,OWN/(name+'.py'))
        load('test_native23_own_feedback_case_reading',OWN/'test_native23_own_feedback_case_reading.py')
        tests=load('native23_composite_scope_tests416',OWN/'test_native23_composite_scope.py')
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(tests.Native23CompositeScopeTests)
        with (OUT/'new-source-tests.log').open('x',encoding='utf-8') as stream:
            checked=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        state['source_tests']=dict(tests_run=checked.testsRun,failures=len(checked.failures),
                                  errors=len(checked.errors),skipped=len(checked.skipped))
        assert state['source_tests']==dict(tests_run=4,failures=0,errors=0,skipped=0)
        state.update(previous415_preserved=True,old_source_suites_repeated=False,
                     recorded_layout_compiled_source_bound=True,native_delay_git_rule_bound=True,composite_git_rule_bound=True)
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
            verify_runtime=verify_runtime,source_closure=source_closure,root_identity=sealer.root_identity,case_directory_layout=policy['recorded_directory_layout'],native_runtime_profile=True,unbound_cal_tree=True)
        assert result['cases']['available_evidence_reading_complete']
        assert not result['cases']['physical_reading_complete']
        state.update(available_evidence_reading_complete=True,physical_binding_complete=False,
                     missing_binding_inputs=['persisted_tree_fingerprint'])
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
                         output=C/'native23-composite416-job-01',memory_bytes=1024**3,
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
