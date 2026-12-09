"""Qualify the declared P7 input capacity on .15, without native/model replay."""
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import unittest

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p7-input459-source-01'
VIEW=Path(r'C:\Projects\nmsdk-axone-sdks\4683d09e-p7read-01')
OUT=D/'Reviews/p7-input459-01'
JOB=C/'p7-input459-job-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
PYTHON=Path(r'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe')
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
OLD_FAMILY='p7wc-4683d09e-a12404e3f9ce'


def need(condition,reason):
    if not condition:raise ValueError('P7_input459_'+reason)


def record(path,bound=1024**2):
    path=Path(path)
    need(path.is_file() and not path.is_symlink() and not path.is_junction() and
         0<=path.stat().st_size<=bound,'regular_bounded_file')
    raw=path.read_bytes()
    return dict(path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    record(path);return json.loads(Path(path).read_bytes())


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    need(len(raw)<=1024**2,'output_bound')
    with path.open('xb') as stream:stream.write(raw)


def git_blob(repository,commit,name):
    result=subprocess.run([str(GIT),'-C',str(repository),'show',commit+':'+name],
        capture_output=True,timeout=60,creationflags=0x08000000)
    need(result.returncode==0 and len(result.stdout)<=1024**2,'published_source')
    return result.stdout


def source_binding():
    own=read(OWN/'source.json')
    need(own['kind']=='axone_P7_input_capacity_source' and own['schema_version']==1,'source_descriptor')
    expected={'p7_input_bundle_capacity.py','test_p7_input_bundle_capacity.py','prepare-p7-input459.py'}
    need(len(own['files'])==len(expected) and {r['name'] for r in own['files']}==expected,'source_roster')
    rows=[]
    for row in own['files']:
        path=OWN/row['name'];actual=record(path)
        need(all(actual[key]==row[key] for key in ('bytes','sha256')) and
             path.read_bytes()==git_blob(C.parent/'nmsdk-axone-timelearner',own['root_commit'],row['workspace_path']),
             'source_bytes')
        ast.parse(path.read_bytes());rows.append(actual)
    need(Path(__file__).read_bytes()==(OWN/'prepare-p7-input459.py').read_bytes(),'actual_entry_bytes')
    policy=OWN/'protocol.json'
    need(policy.read_bytes()==git_blob(C.parent/'nmsdk-axone-timelearner/Bin',own['bin_commit'],own['policy_workspace_path']),
         'published_policy')
    value=read(policy)
    need(value['runtime_execution_allowed'] is False and value['new_source_cases']==11 and
         value['maximum_members']==64 and value['maximum_source_bytes']==32*1024**2 and
         value['maximum_bundle_bytes']==64*1024**2,'policy_scope')
    return dict(root_commit=own['root_commit'],bin_commit=own['bin_commit'],source=rows,
                descriptor=record(OWN/'source.json'),policy=record(policy))


def retained_control():
    paths={
        'outer_owner':C/'p7-host-control456-control-owner-05/result.json',
        'outer_identity':C/'p7-host-control456-control-job-05/owned-process.json',
        'outer_request':C/'p7-host-control456-control-job-05/request.json',
        'outer_job_result':C/'p7-host-control456-control-job-05/result.json',
        'outer_verification':D/'Reviews/p7-host-control456-control-05/verification.json',
        'actual_child_identity':D/'Reviews/p7-host-control456-control-05/actual-child/owned-process.json',
        'actual_child_result':D/'Reviews/p7-host-control456-control-05/actual-child/result.json',
        'waiting453_supersession':D/'Reviews/p7-host-control456-control-05/waiting453-supersession.json',
        'waiting453_before_supersession':D/'Reviews/p7-host-control456-control-05/waiting453-before-explicit-supersession.json',
        'waiting453_original_negative_owner':C/'p7-recovered-control453-control-owner-01/result.json',
    }
    execution=D/'Experiments'/(OLD_FAMILY+'-execution-01')
    native=D/'NativeChecks'/(OLD_FAMILY+'-s0-01')
    for key,name in (('controller_owner','controller-owner/result.json'),
                     ('controller_identity','controller-owner/owned-process.json'),
                     ('controller_request','controller-owner/request.json'),
                     ('worker_result','worker-result.json'),('slot_owner','serial-process/result.json'),
                     ('slot_identity','serial-process/owned-process.json'),
                     ('slot_request','serial-process/request.json'),
                     ('slot_result','serial-process/slot-result.json'),
                     ('slot_native_command','serial-process/native-command.json'),
                     ('serial_data_request','request-serial_0.json')):
        paths[key]=execution/name
    for key,name in (('native_result','result.json'),('native_parent_admission','P7-parent-admission-before.json'),
                     ('native_condition','main-condition.json'),('native_protocol','source-protocol.json'),
                     ('native_runtime','runtime.json'),('native_capacity_admission','capacity-admission.json')):
        paths[key]=native/name
    records={key:record(path) for key,path in paths.items()}
    owner=read(paths['outer_owner']);proof=read(paths['outer_verification'])
    job=owner['owned_job'];result=read(paths['native_result'])
    need(owner['complete'] is False and owner['finished'] is True and
         job['returncode']==1 and job['all_processes_closed'] is True and
         job['descendants_terminated'] is False and job['process_times']['creation_filetime']=='134413275123077364' and
         records['outer_verification']['sha256']=='aac490d912a2c49fe659606087bc657d235262b1a3a88d9aec4845143ccbe904' and
         proof['complete'] is False and proof['finished'] is True,'original_negative_outer')
    for key in ('actual_child_result','controller_owner','slot_owner'):
        closed=read(paths[key]);need(closed['returncode']==1 and closed['all_processes_closed'] is True and
                                    closed['descendants_terminated'] is False,'closed_negative_descendant')
    need(result['complete'] is False and result['native_checks_passed'] is False and
         result['error']=='input_bundle_declarations' and
         not (native/'native-gate').exists(),'failure_before_native')
    cancel=read(paths['waiting453_supersession']);old=read(paths['waiting453_original_negative_owner'])
    need(cancel['complete'] is True and cancel['old_native_started'] is False and
         old['complete'] is False and old['finished'] is True and old['owned_job']['all_processes_closed'] is True and
         old['owned_job']['returncode']==3221225786,'separate_original453_external_stop')
    export=OUT/'technical-export';export.mkdir()
    for key,path in paths.items():
        destination=export/(key+'.json')
        with destination.open('xb') as stream:stream.write(path.read_bytes())
        need(record(destination)['sha256']==records[key]['sha256'],'exact_retained_copy')
    save(export/'manifest.json',dict(kind='axone_P7_control05_terminal_negative_records',schema_version=1,
        records=records,models_executed=False,old453_external_termination_separate=True,
        control05_natural_process_error=True,original_negative_promoted=False))
    from Scripts.StructTrain.AxoneTimeLearner.robustness_native_contract import merge_external_inputs
    request=read(execution/'request-serial_0.json');ticket=Path(request['capacity_ticket'])
    condition=read(paths['native_condition']);parent=read(paths['native_parent_admission'])
    outer=[*condition['external_data_inputs'],dict(name='main_capacity_ticket',**record(ticket))]
    rows=merge_external_inputs(outer,parent['external_data_inputs'])
    need(len(parent['external_data_inputs'])==44 and len(rows)==46 and
         len({row['path'].casefold() for row in rows})==46,'real_full_declaration_set')
    save(OUT/'original-serial-declarations.json',dict(kind='axone_P7_control05_actual_serial_input_scope',
        schema_version=1,rows=rows,original_negative_records=records,models_executed=False))
    return rows,records


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,
               original_sdk_files_modified=False,old_source_suites_repeated=False,runtime_execution_authorized=False)
    try:
        need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
        os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','')
        binding=source_binding();state['source_binding']=binding
        sys.path[:0]=[str(OWN),str(VIEW),str(VIEW/SCRIPTS)]
        original=record(VIEW/SCRIPTS/'native_input_bundle.py')
        rows,retained=retained_control();state['retained_control05']=retained
        import p7_input_bundle_capacity as capacity
        spec=importlib.util.spec_from_file_location('P7_input459_actual_tests',OWN/'test_p7_input_bundle_capacity.py')
        tests=importlib.util.module_from_spec(spec);spec.loader.exec_module(tests)
        tests.BASE_RAW=(VIEW/SCRIPTS/'native_input_bundle.py').read_bytes()
        tests.ACTUAL_ROWS=rows;tests.OUTPUT_ROOT=OUT
        suite=unittest.defaultTestLoader.loadTestsFromModule(tests)
        with (OUT/'source-tests.log').open('x',encoding='utf-8') as stream:
            result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        counts=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
        state['source_tests']=counts
        need(counts==dict(tests_run=11,failures=0,errors=0,skipped=0),'new_source_cases')
        adapted=capacity.module(tests.BASE_RAW);bundle=OUT/'actual46-exact-inputs.json'
        declaration=adapted.create(rows,bundle);roundtrip=adapted.verify(bundle,expected_rows=rows)
        need(original==record(VIEW/SCRIPTS/'native_input_bundle.py') and source_binding()==binding,
             'original_source_or_packet_changed')
        for key,row in retained.items():need(record(row['path'])==row,'original_negative_changed')
        state.update(complete=True,capacity_profile=capacity.PROFILE,actual_serial_scope=capacity.declaration_scope(rows),
            exact_bundle=declaration,roundtrip=roundtrip,
            prospective_parallel_members=len(rows)+5,actual_parallel_group_executed=False,
            old32_rejected_real46=True,all_original46_retained=True,
            original_control05_natural_error_preserved=True,old453_external_stop_preserved=True,
            actual_runtime_adapter_and_reader_admission_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'arguments');OUT.mkdir(exist_ok=False)
    sys.path.insert(0,str(VIEW.parent/'686dbaf1'))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    with OwnedWorker(python=PYTHON,entry=Path(__file__),arguments=['--worker'],output=JOB,
                     memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=1800) as owned:
        closed=owned.wait()
    save(OUT/'owner.json',closed)
    return 0 if closed['returncode']==0 and closed['all_processes_closed'] and not closed['descendants_terminated'] else 1


if __name__=='__main__':raise SystemExit(main())
