"""Read all actual525 frozen Evaluation after closure/seal/accounting.

No Native, models, Train/Cal/Test replay, threshold selection or new claims.
First-window526 acceptance never substitutes for full266-window reading.
"""
import ast
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
sys.path.insert(0,str(SDK))
OWN=C/'p8-reading527-source-01'
OUT=D/'Reviews/p8-whole-Evaluation527-reading-01'
JOB=C/'p8-reading527-job-01'
PRIMARY=D/'NativeChecks/p8-evaluation525-span25-r01-seq-01'
OWNER=C/'p8-evaluation525-owner-01'
WINDOW=PRIMARY/'native-gate/native/P8ScientificEvaluation'
PREFIX=D/'Reviews/p8-Evaluation526-window0-01'
MIB,GIB=1024**2,1024**3
SOURCE525='b81a3f9680be278387da34bae8a3e42479b817a8'
BIN525='d1787f52ee082c5d0b9f7398898a441feeb1dd99'
PHYSICAL='28c5320d1985897af36eae71b76fc38a7233c3627b118cb6ea34f0d00abf6d20'


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_reading527_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_reading527_'+reason)


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=32*MIB,'bounded_audit_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)
    return ref(path)


def declaration():
    helper.declaration();own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_reading527_source' and len(own['files'])==3,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes');ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_whole_Evaluation527_independent_reading',schema_version=1,actual_parent_attempt='p8-evaluation525-span25-r01-seq-01',
        producer525_root=SOURCE525,physical_execution_sha256=PHYSICAL,
        expected_native_pid=11484,expected_native_creation_filetime='134414038362443504',
        expected_native_job='Local\\TimeLearner-e87b0270-0bc5-4166-b51c-5fff80f37403',
        expected_case_pid=15796,expected_case_creation_filetime='134414036739645376',
        expected_case_job='Local\\AxoneWorker-70e4f97f-4797-410e-928b-397d1d482682',
        expected_windows=266,expected_fresh_imports=2,expected_dense_scalars=119703990,
        maximum_wait_seconds=180000,maximum_output_bytes=256*MIB,
        models_allowed=False,compiler_allowed=False,Native_allowed=False,new_claims_allowed=False,
        Train_or_Cal_or_Test_replay_allowed=False,threshold_selection_allowed=False,full_P8_accepted=False,
        limits=dict(memory_bytes=4*GIB,maximum_processes=16,maximum_wall_seconds=190800)),'published_scope')
    path=C/'p8-evaluation525-source-01/run-retained-frozen-evaluation525.py'
    need(path.read_bytes()==blob(SOURCE525,'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-evaluation525/run-retained-frozen-evaluation525.py'),
        'actual525_controller')
    parent=load('P8_reading527_actual525',path);context=parent.declaration()
    need(record(PREFIX/'verification.json')==dict(bytes=735,sha256='2e79068f86c98c84aa4ec08ffc75ab06c8913ad2128f47e225acc5ac442cb8b1') and
        read(PREFIX/'verification.json')['complete'] is True and natural(read(PREFIX/'owner.json')),'accepted526_prefix_only')
    return own,p,parent,context


def wait_finished(seconds):
    deadline=time.monotonic()+seconds
    while True:
        path=OWNER/'result.json'
        if path.is_file() and read(path)['finished'] is True:return
        need(time.monotonic()<deadline,'whole_parent_wait_exhausted_no_replay_authority');time.sleep(5)


def actor(root,pid,created,job):
    result,identity,request=[read(root/name) for name in ('result.json','owned-process.json','request.json')]
    need(natural(result) and identity['pid']==pid and identity['creation_filetime']==result['process_times']['creation_filetime']==created and
        result['process_times']['exit_filetime'].isdigit() and int(result['process_times']['exit_filetime'])>int(created) and
        identity['job_name']==request['job_name']==result['job_name']==job and
        identity['suspended_until_limits_applied'] is True,'actual_exact_closed_actor')
    return result,identity,request


def provenance(p,parent,context):
    _,_,old522,old_context,_=context
    _,_,current,runtime,policy,retained,binding,lifecycle,limits,request_builder=old_context
    _,preparation,original_cal,data,manifest=parent.ready(read(parent.OWN/'protocol.json'),old522,old_context,require_absent_claim=False)
    condition,cal_bound,_,physical,_=old522.frozen_inputs(current,runtime,policy,retained,binding,lifecycle,request_builder)
    need(physical==PHYSICAL and cal_bound==original_cal,'same_actual_accepted_parent')
    owner=read(OWNER/'result.json');case=read(PRIMARY/'result.json')
    need(owner['finished'] is owner['complete'] is owner['acquisition_and_sealing_complete'] is owner['native_checks_passed'] is True and
        owner['quantity_settled'] is True and owner['capacity_settlement']['exceeded_reservation'] is False and
        owner['capacity_settlement']['over_capacity'] is False and
        owner['Train_executed'] is owner['Cal_executed'] is owner['packet_regenerated'] is False and
        case['finished'] is case['complete'] is case['native_launch_consumed'] is case['native_checks_passed'] is True,
        'actual_complete_Evaluation_seal_and_quantity')
    need(natural(owner['preparation_job']) and natural(owner['seal_job']),'actual_preflight_and_seal_closure')
    prepared=read(parent.PREPARE/'verification.json')
    need(prepared['complete'] is True and prepared['Native_started'] is prepared['models_executed'] is
        prepared['reservations_created'] is prepared['Train_executed'] is prepared['Cal_executed'] is
        prepared['packet_regenerated'] is False and prepared['physical_execution_sha256']==PHYSICAL and
        prepared['data_inputs']==data and prepared['accepted_parent']==cal_bound,'actual_preflight_without_scientific_replay')
    case_closed,case_identity,case_request=actor(parent.JOB,p['expected_case_pid'],p['expected_case_creation_filetime'],p['expected_case_job'])
    native,identity,native_request=actor(PRIMARY/'native-gate/process',p['expected_native_pid'],p['expected_native_creation_filetime'],p['expected_native_job'])
    need(case_closed==owner['native_job']==read(PRIMARY/'whole-worker-job.json') and native==case['native_process'] and
        case['gate']==read(PRIMARY/'native-gate/result.json') and case['gate']['assertion_status']=='passed' and
        case['gate']['validity']=='valid' and native['cooperative_capture']=='completed' and
        native['runtime_provenance']=='loaded_files_captured','actual_Native_and_whole_case_closure')
    claim=read(parent.CLAIM);spec=read(PRIMARY/'gate-specification.json')
    need(case['first_claim_record']==ref(parent.CLAIM) and record(parent.CLAIM)==record(PRIMARY/'first-native-claim.json') and
        claim['producer_root']==SOURCE525 and claim['attempt_id']==parent.ATTEMPT and claim['case_id']==parent.CASE and
        claim['physical_execution_sha256']==case['physical_execution_sha256']==PHYSICAL and claim['data_inputs']==spec['data_inputs']==data and
        claim['accepted_parent']==cal_bound and claim['closed_zeroNative522']==prepared['closed522_zeroNative'] and
        claim['Train_allowed'] is claim['Cal_allowed'] is claim['automatic_native_retry_allowed'] is
        claim['packet_regenerated'] is False,'one_unchanged_first_physical_claim')
    need(claim['capacity_admission']['ticket']==lifecycle.bound(case['capacity_ticket']) and
        claim['capacity_admission']['ticket']['reserved_bytes']>=8*GIB,'actual_native_storage_ticket')
    adapter=read(PRIMARY/'guard-adapter.json');guard_report=case['resource_report']
    need(adapter['qualified524']==claim['guard524']==ref(parent.GUARD/'verification.json') and adapter['SDK_modified'] is False and
        adapter['wall_ownership']==guard_report['wall_ownership'] and guard_report['stop_requested'] is False and
        guard_report['limits']['maximum_wall_seconds']==159600 and guard_report['wall_ownership']['actual_Native_wall_seconds']==159600 and
        guard_report['wall_ownership']['legacy_constructor_wall_projection']==86400 and
        guard_report['process_termination_performed_by_this_guard'] is False,'actual_qualified_file_guard_and_true_Native_budget')
    need(spec['schema_version']==8 and spec['expected_test_ids']==[parent.ID] and spec['maximum_wall_seconds']==159600 and
        spec['source_root']==str(SDK) and spec['cooperative_runtime_capture'] is True and
        native_request['runtime']==manifest and native_request['maximum_wall_seconds']==159600 and
        native_request['memory_bytes']==6*GIB and native_request['maximum_processes']==16 and
        native_request['arguments']==['--gtest_filter='+parent.ID,'--gtest_output=xml:'+str(PRIMARY/'native-gate/native.xml'),
            '--timelearner-capture-directory',str(PRIMARY/'native-gate/process')],'actual_exact_immutable_request')
    from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
    from Scripts.StructTrain.TimeLearner.runtime import file_record
    inventory=audit_junit(PRIMARY/'native-gate/native.xml',[parent.ID],full_names=True)
    need(inventory==case['gate']['inventory'] and inventory['assertion_status']=='passed','one_actual_passing_scientific_test_body')
    process_root=PRIMARY/'native-gate/process'
    ready=read(process_root/'capture-ready.json');ack=read(process_root/'capture-ack.json')
    expected=dict(kind='native_runtime_capture_ready',schema_version=2,pid=11484,creation_filetime=identity['creation_filetime'])
    need(ready==expected and ack==dict(expected,kind='native_runtime_capture_ack'),'late_kernel_bound_capture_handshake')
    loaded=read(process_root/'loaded-files.json');boundary=read(process_root/'boundary-loaded-files.json')
    need(type(loaded) is list and type(boundary) is list and len(loaded)==native['observed_module_files'] and
        1<=len(boundary)<=len(loaded)<=128 and read(process_root/'partial-loaded-files.json')==loaded,'actual_terminal_native_mappings')
    declared={Path(v['path']).name.casefold():v for v in [manifest['executable'],*manifest['resolved_libraries']]}
    observed_assets=[];other_modules=[]
    for row in loaded:
        need(file_record(Path(row['path']))==row,'actual_loaded_module_bytes')
        key=Path(row['path']).name.casefold()
        if key in declared:
            need(row['sha256']==declared[key]['sha256'] and row['size']==declared[key]['size'],'loaded_declared_model_code_bytes')
            observed_assets.append(dict(observed=row,declared=declared[key]))
        else:other_modules.append(row)
    for row in boundary:need(row in loaded,'boundary_is_part_of_actual_observed_mappings')
    need(any(os.path.samefile(v['path'],manifest['executable']['path']) for v in boundary),'actual_executable_in_boundary')
    for name in ('limits-before-exec.json','limits-after.json'):
        value=read(process_root/name);need(value['flags']==0x2000|0x200|0x8 and value['memory_bytes']==6*GIB and
            value['maximum_processes']==16 and value['peak_job_memory_bytes']<=6*GIB,'actual_kernel_Native_limits')
    before=read(PRIMARY/'native-gate/data-inputs-before.json');after=read(PRIMARY/'native-gate/data-inputs-after.json')
    need(before==after and before['source_bytes_unchanged'] is before['staged_bytes_unchanged'] is True and
        before['native_execution_attested'] is False,'same_frozen_native_input_descriptor_before_and_after')
    staging=PRIMARY/'native-gate/native-inputs';descriptor=read(staging/'descriptor.json');roles=descriptor['roles']
    need(descriptor==before['descriptor'] and len(roles)==5 and set(roles)=={'input'+str(i) for i in range(5)} and
        {v.name for v in staging.iterdir()}=={'descriptor.json',*[r['name'] for r in data]},'exact_staged_five_input_namespace')
    for i,row in enumerate(data):
        role=roles['input'+str(i)];source=Path(row['path']);staged=staging/row['name']
        need(role['source_path']==row['path'] and role['staged_name']==row['name'] and
            {k:role[k] for k in ('bytes','sha256')}=={k:row[k] for k in ('bytes','sha256')} and
            record(source)==record(staged)=={k:row[k] for k in ('bytes','sha256')} and
            not os.path.samefile(source,staged) and staged.stat().st_nlink==1,'actual_original_and_staged_input_bytes')
    execution=read(PRIMARY/'execution-source.json')
    need(execution==read(parent.OWN/'source.json') and execution['root_commit']==SOURCE525 and execution['bin_commit']==BIN525 and
        (PRIMARY/'execution-protocol.json').read_bytes()==(parent.OWN/'protocol.json').read_bytes(),'actual_archived525_execution_source')
    for row in execution['files']:need(record(PRIMARY/('execution-'+row['name']))=={k:row[k] for k in ('bytes','sha256')},'actual_immutable525_entry_and_guard')
    pointer=D/'Seals'/parent.ATTEMPT/'pointer.archive.json';need(owner['pointer']==ref(pointer),'actual_whole_Evaluation_seal')
    with redirect_stdout(io.StringIO()):lifecycle.archive_sealer.verify(SimpleNamespace(data_root=D,archive_id=limits['archive_id'],
        maximum_bytes=8*GIB,maximum_files=50000,verify_pointer=pointer))
    return condition,old522,old_context,dict(complete=True,accepted_Train499_and_Cal511_reused=True,original522_zeroNative_preserved=True,
        first_physical_claim=ref(parent.CLAIM),actual_closed_actors=2,Native_seconds=native['wall_seconds'],
        boundary_modules=len(boundary),observed_module_files=len(loaded),loaded_files_are_point_in_time_not_lifetime_closure=True,
        observed_declared_runtime_assets=observed_assets,other_loaded_modules=other_modules,
        terminal_mapping_and_handshake_and_kernel_limits_checked=True,immutable_five_inputs_checked=True,
        true159600s_Native_budget_and_guard_adapter_checked=True,whole_seal_and_quantity_settlement_checked=True,
        pointer=ref(pointer),models_executed=False)


def reader_context():
    path=C/'p8-reading526-source-01/read-first-evaluation-window526.py'
    need(path.read_bytes()==blob('921f02ef08c6aa6e7721d0f2a74792eb8f70839b',
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-reading526/read-first-evaluation-window526.py'),'qualified_actual_window_reader_context')
    first=load('P8_reading527_source526',path);first.declaration();first.reader_context()
    sys.path.insert(0,str(OWN));return load('p8_scientific_evaluation_reading',OWN/'p8_scientific_evaluation_reading.py')


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,Native_executed=False,
        new_claims_created=False,Train_or_Cal_or_Test_replayed=False,threshold_selected=False,full_P8_accepted=False)
    try:
        own,p,parent,context=declaration();wait_finished(p['maximum_wait_seconds'])
        condition,old522,old_context,bound=provenance(p,parent,context);save(OUT/'closed-provenance.json',bound)
        module=reader_context();retained=old_context[5];request=old_context[9]
        def exact_input(key):
            row=condition['input_records'][key];path=retained.OLD_INPUTS/row['workspace_path']
            need(record(path)=={k:row[k] for k in ('bytes','sha256')},'exact_original_Test_input');return path.read_bytes()
        source=request.strict(exact_input('evaluation'));request.evaluation.validate(source,exact_input('panel'),exact_input('corpus'))
        freeze=read(old522.CAL/'evaluation-freeze.json');reading=module.read_case(WINDOW,source,freeze)
        need(reading['windows']==p['expected_windows'] and reading['dense_scalars']==p['expected_dense_scalars'],
            'all_declared_266_windows_and_every_scalar')
        save(OUT/'independent-reading.json',reading)
        _,_,_,after=provenance(p,parent,context);need(after==bound,'immutable_closed_provenance_after_complete_reading')
        need(sum(v.stat().st_size for v in OUT.rglob('*') if v.is_file())<=p['maximum_output_bytes'],'whole_audit_output_budget')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],closed_provenance_checked=True,
            all_Evaluation_windows_and_native_frames_independently_read=True,all_dense_scalars=reading['dense_scalars'],
            windows=reading['windows'],recipients=reading['recipients'],actual_reading=ref(OUT/'independent-reading.json'),
            actual_cold_import_bound_to_closed_native_source=True,source_guard_bound_to_closed_native=True,
            native_XML_roundtrip_attested=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_whole_independent_reading');OUT.mkdir(exist_ok=False)
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_reading527_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,memory_bytes=4*GIB,
        maximum_processes=16,maximum_wall_seconds=190800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
