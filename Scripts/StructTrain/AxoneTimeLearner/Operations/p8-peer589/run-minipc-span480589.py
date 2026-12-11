"""One first Train/Cal of the unchanged prespecified480ms P8 condition.

Original physical identity and central582 ticket via explicit588 placement are consumed only after peer
preflight. No compiler, repeated25ms Train, independent Test or automatic retry.
Closed positive or negative outputs remain for central publication and reading.
"""
import copy
import ctypes
from contextlib import ExitStack
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import time
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer589-source-01'
spec=importlib.util.spec_from_file_location('P8_peer589_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
PeerControl,need,record,ref,read,save,load,natural=(getattr(support,n) for n in ('PeerControl','need','record','ref','read','save','load','natural'))
SDK=support.SDK;MIB,GIB=support.MIB,support.GIB
CASE='p8s_span480_r01_same_o7_uniform_managed_seq'
ATTEMPT='p8-traincal583-n14-span480-r01-seq-01'
PHYSICAL='35b23993c419c29e47f530d3e93ea88738e355c9b0c9d2f556d89246d933ecb0'
CONFIG='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/actual-TrainCal-inputs-v1/'+CASE+'-583-n14.json'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'
POLICY=dict(kind='axone_P8_peer589_first_span480_MINIPC_TrainCal',schema_version=1,node='MINIPC',case_id=CASE,attempt_id=ATTEMPT,
    actual_configuration=dict(bytes=39709,sha256='bd7b55930cf8c34e04a230eb91b4d5888366e129fd89506368127b2d441b032c'),
    configuration_workspace_path=CONFIG,physical_execution_sha256=PHYSICAL,runtime_fingerprint=FP,native_ID=ID,
    placement_workspace_path='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/platform-placement-v1/'+CASE+'-588-n8.json',
    actual_placement=dict(bytes=4527,sha256='13ec8f6d72e910f3ec509e0ace3dfa09aa30bf0394d707acf04260b3126d82d9'),
    first_claim_schema_version=2,current_owner_kernel_binding_required=True,minimum_run_available_memory_bytes=2*GIB,
    memory_guard_controls_required=3,qualified581_runtime_required=True,compiled_fixture_context_required=True,
    source588_root='ac899146114de20018de8136f48ba4686599c7ed',native_limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=108000),
    primary_limits=dict(maximum_primary_bytes=6*GIB,maximum_log_bytes=64*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.),
    minimum_available_memory_bytes=12*GIB,maximum_host_wait_seconds=7200,
    Native_allowed=True,only_declared_first_TrainCal_allowed=True,compiler_allowed=False,independent_Test_allowed=False,
    Train25_reexecution_allowed=False,automatic_native_retry_allowed=False,P7_results_required=False,full_P8_accepted=False,
    limits=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=118800))
ctx=PeerControl(589,Path(__file__),POLICY,source_files=8)

sys.path.insert(0,str(OWN))
memory_guard=load('P8_peer589_memory_guard',OWN/'p8_server15_cohost_resources.py')
memory_guard.LANE=dict(name='MINIPC_P8_primary_v1',minimum_available_before_start_bytes=12*GIB,
    minimum_available_during_run_bytes=2*GIB,only_own_cancel_file_written=True)


def progress(phase,**fields):
    value=dict(phase=phase,utc_unix=time.time(),**fields);raw=(json.dumps(value,sort_keys=True,allow_nan=False)+'\n').encode()
    need(len(raw)<=8192,'small_progress_line')
    with (ctx.out/'progress.jsonl').open('ab') as stream:stream.write(raw);stream.flush()


def qualified_fixture():
    prefix=C/'p8-peer581-minipc-01'
    need(record(prefix/'verification.json')==dict(bytes=890,
        sha256='52e7ad791ed4745ba050fd5712a053c7ec916482091d8e78524e86bdb12b6346'),'exact_independent581_proof')
    proof,owner=read(prefix/'verification.json'),read(prefix/'owner.json')
    need(proof['complete'] is proof['peer_runtime_qualified'] is True and
        proof['actual_runtime_files']==20 and proof['actual_observed_module_files']==45 and
        proof['actual_closed_actors']==2 and proof['producer_root']=='e4ea52f02a8ee8e7f0cbc90f72f01a3aae7ecdd7' and
        owner==read(prefix/'owned-job/result.json') and natural(owner) and
        owner['process_times']['creation_filetime']=='134414549895723256' and
        owner['process_times']['exit_filetime']=='134414549967694523' and owner['job_name']==
        'Local\\AxoneWorker-5b91d3c8-46c6-434e-9fe4-f138ff1e202a','actual_closed_independent581')
    need(record(prefix/'runtime-reading.json')==dict(bytes=13512,
        sha256='8b4be137c672ab9a50def01181f855887d37ad47e2de6a591e82fa6bb1a19be6'),'exact581_runtime_reading')
    original=C/'p8-peer580-source-01';path=original/'prepare-minipc-runtime580.py'
    need(path.read_bytes()==ctx.blob(original/'git-receiver','e497a1e49c69e1d34bfaad0c5e932502f6baba6c',
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-peer580/prepare-minipc-runtime580.py'),'unchanged_qualified580_source')
    parent=support.load('P8_peer589_fixture580',path)
    return parent.fixture_basis()


def shared_root():
    failures=[]
    for candidate in (r'Y:\Nmsdk-AxoneTimeLearner-Data',r'\\10.245.1.15\E\Nmsdk-AxoneTimeLearner-Data'):
        root=Path(candidate)
        try:
            need(record(root/'archive.root.json')==dict(bytes=417,sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4'),
                'identified_actual15E')
            need(read(root/'archive.root.json')['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154','identified_archive')
            return root
        except Exception:failures.append(dict(candidate=candidate,error=traceback.format_exc()))
    save(ctx.out/'shared-access-refusal.json',dict(complete=False,candidates=failures));raise ValueError('P8_peer589_shared15E_unavailable')


def shared_path(root,original):
    path=Path(original);need(path.is_absolute() and path.is_relative_to(D),'declared15E_only');return root/path.relative_to(D)


def shared_ref(root,value):
    path=shared_path(root,value['path']);need(record(path)=={k:value[k] for k in ('bytes','sha256')},'exact_shared_reference');return path


def basis(root,own,*,claim_absent=True):
    prep=root/'Reviews/p8-minipc-span480-placement588-01';v=read(prep/'verification.json');owner=read(prep/'owner.json')
    need(record(prep/'verification.json')==dict(bytes=1570,
        sha256='ad15507ac1702c34b9c6a480374b095d7adf93045e9d3891868d91c7315b051a') and
        v['complete'] is True and v['new_reservations_created'] is v['first_physical_claim_consumed'] is False and natural(owner) and
        v['producer_root']==POLICY['source588_root'] and
        owner['process_times']['creation_filetime']=='134414592811241293' and
        owner['process_times']['exit_filetime']=='134414592825592789','actual_closed588_placement')
    placement_path=shared_ref(root,v['placement']);placement=read(placement_path)
    need(record(placement_path)==POLICY['actual_placement'] and placement_path.read_bytes()==
        ctx.blob(ctx.receiver/'Bin',own['bin_commit'],POLICY['placement_workspace_path']),'exact_Git_placement')
    need(placement['complete'] is placement['supersedes_execution_node_only'] is True and
        placement['execution_node']==ctx.node=='MINIPC' and placement['previous_execution_node']=='RYZEN7-5825U' and
        placement['case_id']==CASE and placement['attempt_id']==ATTEMPT and placement['physical_execution_sha256']==PHYSICAL and
        placement['runtime_fingerprint']==FP and placement['native_ID']==ID and placement['execution_SDK_root']==support.SDK_ROOT and
        placement['independent_Test_admitted'] is placement['automatic_native_retry_allowed'] is False,
        'explicit_same_case_new_host_not_silent_admission_reuse')
    original=read(shared_ref(root,placement['previous_admission']));config_path=shared_ref(root,placement['original_configuration'])
    condition=read(config_path)
    need(record(config_path)==POLICY['actual_configuration'] and config_path.read_bytes()==
        ctx.blob(ctx.receiver/'Bin',own['bin_commit'],CONFIG),'exact_unchanged_Git_runtime_case')
    need(original['execution_node']=='RYZEN7-5825U' and original['case_id']==condition['id']==condition['native_case_id']==CASE and
        original['attempt_id']==condition['native_attempt_id']==ATTEMPT and original['physical_execution_sha256']==
        condition['planned_physical_execution_sha256']==PHYSICAL and condition['kind']=='axone_p8_private_train_cal_case' and
        condition['runtime_execution_allowed'] is True and condition['independent_Test_available_to_training'] is False and
        condition['schedule']=='complete_sessions' and original['central_capacity_admission']==condition['actual_resource_ticket'],
        'same_declared480_TrainCal_physics_and_resources')
    need(placement['native_limits']==POLICY['native_limits'] and placement['outer_limits']==POLICY['limits'] and
        placement['primary_limits']==POLICY['primary_limits'],'unchanged_scientific_budgets')
    ticket_path=shared_ref(root,placement['capacity_ticket']);ticket=read(ticket_path)
    need(record(ticket_path)==dict(bytes=776,sha256='c90c4a725c2ec441f197eba23ef6cbfc7f506c19e6879327a1e1d51164f26748') and
        placement['current_capacity_admission']['ticket']==original['central_capacity_admission']['ticket']==ticket and
        placement['current_capacity_admission']['ticket_record']==record(ticket_path) and ticket['attempt_id']==ATTEMPT and
        ticket['case_id']==CASE and ticket['reserved_bytes']==8*GIB and ticket['purpose']=='native',
        'one_unchanged_central_ticket_no_peer_SQLite_or_second_reservation')
    qpath=shared_ref(root,placement['numerical_qualification']);q=read(qpath)
    need(record(qpath)==dict(bytes=1255,sha256='e4df2a758634de79d0e066f322cd4cfd0989d7265958463df34e110202a86504') and
        q['complete'] is q['numerical_equivalence_for_one_window'] is q['quantity_settled'] is True,'accepted_full_bit586')
    receiver=shared_ref(root,placement['receiver_reference']);claim=shared_path(root,placement['first_claim'])
    need(claim==root/'PrimaryClaims/P8PrivateTrainCal'/PHYSICAL/'first-native-claim.json','original_first_claim_namespace')
    if claim_absent:need(not claim.parent.exists(),'this_physical_TrainCal_has_not_started')
    return placement,condition,config_path,receiver,claim


def qualify_memory_guard(guard,manifest):
    """Real owned cancel-file controls, without invoking a process backend."""
    prefix=ctx.out/'memory-adapter-controls';prefix.mkdir(exist_ok=False);results=[]
    def base(name):
        path=prefix/name;path.mkdir(exist_ok=False);return guard.make_guard(path,POLICY,manifest)
    small=dict(total_physical_bytes=32*GIB,available_physical_bytes=12*GIB-1)
    start=memory_guard.MemoryGuard(base('start-refusal'),memory_provider=lambda:small)
    try:start.preflight()
    except ValueError as error:need('guard_start_memory_headroom' in str(error),'expected_start_refusal')
    else:raise ValueError('P8_peer589_missing_start_memory_refusal')
    need(not start.cancel.exists(),'start_refusal_did_not_cancel_any_process');results.append('start_below12GiB_refused')
    for name,available,expected_stop in (('drop-refusal',2*GIB-1,True),('exact-floor',2*GIB,False)):
        observations=iter((dict(total_physical_bytes=32*GIB,available_physical_bytes=12*GIB),
            dict(total_physical_bytes=32*GIB,available_physical_bytes=available)))
        monitor=memory_guard.MemoryGuard(base(name),memory_provider=lambda:next(observations))
        monitor.preflight();monitor(dict(pid=os.getpid(),wall_seconds=1.))
        need(monitor.cancel.exists() is expected_stop,'exact_runtime_memory_floor')
        report=monitor.report();need(report['process_termination_performed_by_this_guard'] is False,'cancel_only_no_process_termination')
        if expected_stop:
            need(read(monitor.cancel)['reason']=='minimum_available_physical_memory','actual_owned_low_RAM_cancel_reason')
        results.append(dict(name=name,available_physical_bytes=available,cancel_written=expected_stop,report=report))
    save(ctx.out/'memory-adapter-checks.json',dict(complete=True,checks=3,results=results,
        own_fixture_cancel_files_only=True,Native_executed=False,processes_terminated=False,
        actual_runtime_provider='Win32_GlobalMemoryStatusEx_MINIPC_resources',default_server15_provider_used=False))


def deploy():
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    fixtures=qualified_fixture();basis=C/'p8-peer580-minipc-01';old=read(basis/'runtime.json')
    need(old['runtime_fingerprint']==FP and old['compiled_fixture_context']==fixtures,'accepted580581_scientific_runtime_c1')
    verify_runtime(old);closure=source_closure(SDK);need(closure==old['source_closure'] and len(closure)==8,'exact_clean_peer_SDK')
    runtime=ctx.out/'runtime';runtime.mkdir(exist_ok=False)
    rows=[old['executable'],old['app_ini'],*old['resolved_libraries'],*old['runtime_auxiliary_files'].values()]
    need(len(rows)==len({Path(row['path']).name for row in rows})==20,'exact_twenty_assets')
    for row in rows:
        source=Path(row['path']);need(source.parent==basis/'runtime' and record(source)==dict(bytes=row['size'],sha256=row['sha256']),
            'actual_original_scientific_asset');shutil.copyfile(source,runtime/source.name)
        need(record(runtime/source.name)==record(source),'exact_private_asset_copy')
    manifest=copy.deepcopy(old);manifest.update(executable=file_record(runtime/Path(old['executable']['path']).name),
        app_ini=file_record(runtime/Path(old['app_ini']['path']).name),
        resolved_libraries=[file_record(runtime/Path(r['path']).name) for r in old['resolved_libraries']],
        runtime_auxiliary_files={k:file_record(runtime/Path(r['path']).name) for k,r in old['runtime_auxiliary_files'].items()})
    manifest['loader_environment']['PATH']=str(runtime)+os.pathsep+str(support.GIT.parent)+r';C:\Windows\System32'
    need(manifest['build_flags']==old['build_flags'] and runtime_content_identity(manifest)==old['runtime_identity'],'locations_only')
    manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
    need(manifest['runtime_fingerprint']==FP,'same_scientific_content_identity');verify_runtime(manifest)
    save(ctx.out/'runtime.json',manifest);return manifest


def guard_adapter(root,manifest):
    path=OWN/'p8_longwall_output_guard.py'
    need(path.read_bytes()==ctx.blob(ctx.receiver,read(OWN/'source.json')['root_commit'],
        'Scripts/StructTrain/AxoneTimeLearner/p8_longwall_output_guard.py'),'published_adapter_source')
    proof_path=root/'Reviews/p8-longwall-output-guard524-01/verification.json';proof=read(proof_path)
    need(record(proof_path)==dict(bytes=1040,sha256='836dbf2e3ac25b7f63b65729c1fd6b4108dcd111e7466ff3f1cb89421e059645') and
        proof['complete'] is True and proof['source_tests']==dict(tests_run=8,failures=0,errors=0,skipped=0) and
        proof['actual_file_quota_controls']==2,'qualified524_file_guard')
    guard=load('P8_peer589_longwall_guard',path);base=Path(sys.modules[guard.OutputBudgetGuard.__module__].__file__)
    need(base.resolve()==(SDK/'Scripts/StructTrain/AxoneTimeLearner/main_execution_budget.py').resolve() and
        record(base)=={k:proof['original_guard'][k] for k in ('bytes','sha256')} and
        base.read_bytes()==ctx.blob(SDK,support.SDK_ROOT,'Scripts/StructTrain/AxoneTimeLearner/main_execution_budget.py'),
        'unchanged_actual_base_guard_in_clean_peer_SDK')
    qualify_memory_guard(guard,manifest)
    return memory_guard.MemoryGuard(guard.make_guard(ctx.out,POLICY,manifest),memory_provider=resources)


def resources():
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong),*[(v,ctypes.c_ulonglong) for v in
            ('total_physical','available_physical','total_pagefile','available_pagefile','total_virtual','available_virtual','available_extended')]]
    value=Memory();value.length=ctypes.sizeof(value)
    need(bool(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(value))),'actual_memory')
    return dict(total_physical_bytes=value.total_physical,available_physical_bytes=value.available_physical,
        logical_processors=os.cpu_count(),private_output_free_bytes=shutil.disk_usage(ctx.out).free)


def host_slots(root):
    from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
    start=time.monotonic();deadline=start+POLICY['maximum_host_wait_seconds']
    while True:
        need(time.monotonic()<deadline,'host_wait_exhausted_before_first_claim')
        current=resources();progress('waiting_for_peer_host_slots_and_resources',elapsed_seconds=time.monotonic()-start,**current)
        locks=ExitStack()
        try:
            locks.enter_context(exclusive_dispatch(C/'main-peer-queue-node-n8.lock'))
            locks.enter_context(exclusive_dispatch(C/'local-evaluation-admission-worker.lock'))
        except OSError:locks.close();time.sleep(10);continue
        if (current['available_physical_bytes']<POLICY['minimum_available_memory_bytes'] or
            current['private_output_free_bytes']<70*GIB or shutil.disk_usage(root).free<72*GIB):
            locks.close();time.sleep(10);continue
        return locks,current


def worker():
    state=dict(kind='axone_windows_peer_p8_traincal_native_gate',schema_version=1,execution_node=ctx.node,
        execution_scope='P8_first_private_span480_TrainCal_MINIPC',case_id=CASE,attempt_id=ATTEMPT,expected_cases=1,selected_test_id=ID,
        complete=False,finished=False,native_launch_consumed=False,native_checks_passed=False,models_executed=False,
        training_requested=True,calibration_requested=True,independent_Test_executed=False,Train25_reexecuted=False,
        compiler_executed=False,scientific_reading_complete=False,full_P8_accepted=False,scientific_verdict=None)
    locks=monitor=None
    try:
        own,p=ctx.declaration();state.update(producer_root=own['root_commit'],producer_bin=own['bin_commit'])
        root=shared_root();admission,condition,case_path,receiver,claim=basis(root,own);manifest=deploy()
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification,audit_junit
        inputs=ctx.out/'inputs';inputs.mkdir(exist_ok=False);data=[]
        for name,source in (('P8_private_train_cal_case',case_path),('P8_receiver_reference',receiver)):
            target=inputs/('runtime-case.json' if name=='P8_private_train_cal_case' else 'receiver-reference.json')
            shutil.copyfile(source,target);need(record(source)==record(target),'exact_private_input_copy');data.append(dict(name=name,**ref(target)))
        monitor=guard_adapter(root,manifest);locks,current=host_slots(root)
        save(ctx.out/'resource-preflight.json',dict(resources=current,output=monitor.preflight(),own_peer_host_slots_held=True,
            central15_Native_lock_acquired=False,qualified_longwall_guard=monitor.wall_ownership))
        basis(root,own);verify_runtime(manifest)
        need(qualified_fixture()==manifest['compiled_fixture_context'],'unchanged_live_fixture_before_first_claim')
        specification=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(ctx.out/'runtime.json'),source_root=str(SDK),
            expected_test_ids=[ID],maximum_wall_seconds=108000,asan_options='',cooperative_runtime_capture=True,
            process_limits=dict(memory_bytes=6*GIB,maximum_processes=16),worker_lock=str(C/'p8-peer-model-native-worker.lock'),
            artifact_directories={},data_inputs=data)
        need(supported_specification(specification),'supported_exact_scientific_data_gate');save(ctx.out/'gate-specification.json',specification)
        ownership=load('P8_peer589_current_owner',OWN/'p8_private_claim_ownership.py')
        owner_observation=ownership.current_owner(ctx.job,Path(__file__),p['limits'])
        first=dict(kind='axone_P8_private_TrainCal_first_physical_claim',schema_version=2,physical_execution_sha256=PHYSICAL,
            case_id=CASE,attempt_id=ATTEMPT,execution_node=ctx.node,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            original_coordinator=owner_observation,original_gate_specification=ref(ctx.out/'gate-specification.json'),
            runtime_fingerprint=FP,capacity_admission=admission['current_capacity_admission'],data_inputs=data,
            exact_Git_configuration=POLICY['actual_configuration'],central588_placement=ref(root/'Reviews/p8-minipc-span480-placement588-01/placement.json'),
            exact_Git_placement=POLICY['actual_placement'],central582_admission=admission['previous_admission'],
            automatic_native_retry_allowed=False,independent_Test_available_to_training=False,actual_parent_archive=None,full_P8_accepted=False)
        claim.parent.mkdir(parents=True,exist_ok=False);state.update(native_launch_consumed=True,first_claim_directory_created=True,models_executed=None)
        save(claim,first);shutil.copyfile(claim,ctx.out/'first-native-claim.json');state.update(first_claim_record=ref(claim),physical_execution_sha256=PHYSICAL,
            central_capacity_ticket=admission['current_capacity_admission']['ticket'])
        progress('first_TrainCal_claim_consumed_Native_gate_entered',physical_execution_sha256=PHYSICAL)
        gate=run_native_gate(ctx.out/'gate-specification.json',ctx.out/'native-gate',monitor=monitor,cancel_file=monitor.cancel)
        closed=read(ctx.out/'native-gate/process/result.json');state.update(gate=gate,native_process=closed,
            models_executed=(ctx.out/'native-gate/process/owned-process.json').is_file())
        need(closed['all_processes_closed'] is True and gate['validity']=='valid' and gate['assertion_status'] in ('passed','failed'),
            'actual_closed_Native_even_if_assertions_failed')
        need(audit_junit(ctx.out/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],'one_exact_scientific_test_body')
        basis(root,own,claim_absent=False);verify_runtime(manifest)
        need(qualified_fixture()==manifest['compiled_fixture_context'],'unchanged_live_fixture_after_Native')
        need(record(claim)==record(ctx.out/'first-native-claim.json') and source_closure(SDK)==manifest['source_closure'] and
            all(record(row['path'])=={k:row[k] for k in ('bytes','sha256')} for row in data),'unchanged_claim_inputs_and_SDK')
        state.update(complete=True,native_checks_passed=gate['assertion_status']=='passed',runtime_fingerprint=FP,
            actual_export_manifest_exists=(ctx.out/'native-gate/native/P8ScientificTrainCal/export-manifest.json').is_file(),
            closed_publication_seal_quantity_and_independent_TrainCal_reading_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    finally:
        if locks is not None:locks.close()
        if monitor is not None:
            try:state['resource_report']=monitor.report()
            except Exception:state.update(complete=False,resource_report_error=traceback.format_exc())
        state['finished']=True;save(ctx.out/'result.json',state)
    return 0 if state['complete'] else 1


def close_controller():
    owner=read(ctx.out/'owner.json');result=read(ctx.out/'result.json')
    need(owner==read(ctx.job/'result.json') and owner['all_processes_closed'] is True and result['finished'] is True,
        'whole_closed_owner_before_publication')
    source=read(OWN/'source.json');target=ctx.out/'execution-context';target.mkdir(exist_ok=False)
    for name in [r['name'] for r in source['files']]+['source.json','protocol.json','source-packet-verification.json']:
        before=record(OWN/name);shutil.copyfile(OWN/name,target/name)
        need(record(OWN/name)==record(target/name)==before,'exact_closed_execution_source_copy')
    save(ctx.out/'closed-controller.json',dict(complete=True,producer_root=source['root_commit'],producer_bin=source['bin_commit'],
        actual_closed_owner=owner,case_result=ref(ctx.out/'result.json'),case_complete=result['complete'],
        Native_replayed=False,scientific_reading_complete=False,seal_quantity_and_independent_reading_still_required=True))


def main():
    if sys.argv[1:]==['--worker']:return worker()
    code=ctx.run();close_controller();return code


if __name__=='__main__':raise SystemExit(main())
