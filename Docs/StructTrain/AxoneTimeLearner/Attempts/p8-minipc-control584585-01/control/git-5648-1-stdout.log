"""One actual peer M4 window, using the original frozen five-input packet.

No Train, Cal, threshold selection or whole scientific Test replay. A distinct
permanent claim prevents metadata repairs from repeating this control.
"""
import copy
import ctypes
from contextlib import ExitStack
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer584-source-01'
spec=importlib.util.spec_from_file_location('P8_peer584_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
PeerControl,need,record,ref,read,save,natural=(getattr(support,n) for n in ('PeerControl','need','record','ref','read','save','natural'))
SDK=support.SDK;MIB,GIB=support.MIB,support.GIB
FP='cb47f8bd8284d0caa4bdee910d8376e772e2faf8ed5ce9516aad489bd052c439'
ID='AxoneP8PeerNumericalControl.ImportsAcceptedFrozenModelAndCapturesFirstTargetWithoutTraining'
KEY='ed6cc69a2c436fd129c1559ac54be007f210760750dfce1a2f277661183bfce7'
CONFIG='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/platform-numerical-control-v1/n8-span25-r01-inputs.json'
CONFIG_RECORD=dict(bytes=7391,sha256='91454d8e7098f4e5d710e9da2cd30f73ca0d26773b9752e7c7639f7095c8d088')
POLICY=dict(kind='axone_P8_peer584_first_target_numerical_control',schema_version=1,node='MINIPC',
    qualified581_runtime_required=True,compiled_fixture_context_required=True,
    actual_configuration=CONFIG_RECORD,configuration_workspace_path=CONFIG,physical_execution_sha256=KEY,
    runtime_fingerprint=FP,native_ID=ID,expected_windows=1,expected_samples=30001,expected_scalars=450015,
    Native_allowed=True,only_frozen_first_target_model_allowed=True,compiler_allowed=False,Train_allowed=False,Cal_allowed=False,
    threshold_selection_allowed=False,whole_scientific_Test_replay_allowed=False,automatic_native_retry_allowed=False,
    numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False,
    limits=dict(memory_bytes=4*GIB,maximum_processes=16,maximum_wall_seconds=5400))
ctx=PeerControl(584,Path(__file__),POLICY,source_files=4)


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
    parent=support.load('P8_peer584_fixture580',path)
    return parent.fixture_basis()


def shared_root():
    failures=[]
    for candidate in (r'Y:\Nmsdk-AxoneTimeLearner-Data',r'\\10.245.1.15\E\Nmsdk-AxoneTimeLearner-Data'):
        root=Path(candidate)
        try:
            need(record(root/'archive.root.json')==dict(bytes=417,
                sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4'),'identified_actual15E')
            need(read(root/'archive.root.json')['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154','identified_archive')
            return root
        except Exception:failures.append(dict(candidate=candidate,error=traceback.format_exc()))
    save(ctx.out/'shared-access-refusal.json',dict(complete=False,candidates=failures))
    raise ValueError('P8_peer584_shared_15E_unavailable')


def shared_path(root,original):
    path=Path(original)
    need(path.is_absolute() and path.is_relative_to(D),'declared_15E_file_only')
    return root/path.relative_to(D)


def shared_ref(root,value):
    path=shared_path(root,value['path']);need(record(path)=={k:value[k] for k in ('bytes','sha256')},'exact_shared_reference')
    return path


def basis(root,own,*,claim_absent=True):
    prep=root/'Reviews/p8-minipc-numeric583-admission-01'
    need(record(prep/'verification.json')==dict(bytes=1511,
        sha256='2ffb2fa6d6ccb2377077db767d540b41f516442423604c41a367194226cd2bf8'),'accepted583_bytes')
    proof=read(prep/'verification.json');owner=read(prep/'owner.json')
    need(proof['complete'] is True and natural(owner) and owner['process_times']['creation_filetime']=='134414566942508558' and
        owner['process_times']['exit_filetime']=='134414566995641648' and proof['first_native_claim_consumed'] is False,
        'accepted_natural_closed_preparation')
    config_path=shared_ref(root,proof['generated_configuration']);config=read(config_path)
    need(record(config_path)==CONFIG_RECORD and config_path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],CONFIG),
        'exact_Git_published_configuration')
    admitted=read(shared_ref(root,proof['admission']));ticket=read(shared_ref(root,proof['capacity_ticket']))
    need(admitted['complete'] is True and admitted['configuration']==proof['generated_configuration'] and
        admitted['capacity_admission']['ticket']==ticket and admitted['capacity_admission']['ticket_record']==record(shared_ref(root,proof['capacity_ticket'])) and
        ticket['attempt_id']==config['attempt_id']=='p8-peer-numeric584-n8-span25-r01-01' and ticket['case_id']==config['case_id'] and
        ticket['purpose']=='native' and ticket['reserved_bytes']==GIB and ticket['root_commit']==support.SDK_ROOT and
        ticket['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and ticket['disk_root']==str(D),
        'same_reserved_central_quantity_no_peer_SQLite')
    physical=config['physical_definition']
    need(hashlib.sha256(json.dumps(physical,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()==KEY==
        config['physical_execution_sha256']==admitted['physical_execution_sha256'] and config['runtime_fingerprint']==FP and
        config['native_ID']==ID and config['execution_node']==ctx.node and
        config['expected_windows']==1 and config['expected_samples']==30001 and config['expected_dense_scalars']==450015,
        'immutable_single_window_physical_identity')
    claim=shared_path(root,config['first_claim'])
    need(claim==root/'PrimaryClaims/P8PeerNumericalControl'/KEY/'first-native-claim.json','separate_diagnostic_claim_namespace')
    if claim_absent:need(not claim.parent.exists(),'same_control_not_previously_consumed')
    artifact=read(shared_ref(root,config['control_artifact']));manifest_path=shared_ref(root,config['control_runtime_manifest'])
    need(artifact['complete'] is True and artifact['runtime_fingerprint']==FP and artifact['producer_root']==
        'b3459272dda9e8a84c5e2bd6d03b95413e4c5069','independently_accepted_control_artifact535')
    manifest=read(manifest_path)
    need(manifest['runtime_fingerprint']==FP and manifest['build_flags']['numerical_control_ID']==ID,'only_control_runtime')
    for row in config['original_inputs']:shared_ref(root,row)
    need(len(config['original_inputs'])==5 and physical['input_bytes']==
        [{k:row[k] for k in ('name','bytes','sha256')} for row in config['original_inputs']],'five_original_inputs_unmodified')
    return config,admitted,manifest,claim


def resources():
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong),*[(v,ctypes.c_ulonglong) for v in
            ('total_physical','available_physical','total_pagefile','available_pagefile','total_virtual','available_virtual','available_extended')]]
    value=Memory();value.length=ctypes.sizeof(value)
    need(bool(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(value))),'actual_memory')
    result=dict(total_physical_bytes=value.total_physical,available_physical_bytes=value.available_physical,
        logical_processors=os.cpu_count(),private_output_free_bytes=shutil.disk_usage(ctx.out).free)
    need(result['available_physical_bytes']>=8*GIB and result['private_output_free_bytes']>=33*GIB,'actual_peer_resources')
    return result


def deploy(root,old):
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    closure=source_closure(SDK);need(closure==old['source_closure'] and len(closure)==8,'exact_clean_peer_SDK')
    runtime=ctx.out/'runtime';runtime.mkdir(exist_ok=False)
    rows=[old['executable'],old['app_ini'],*old['resolved_libraries'],*old['runtime_auxiliary_files'].values()]
    need(len(rows)==len({Path(row['path']).name for row in rows})==20,'exact_twenty_assets')
    for row in rows:
        source=shared_path(root,row['path']);expected=dict(bytes=row['size'],sha256=row['sha256'])
        need(record(source)==expected,'actual_control_asset');target=runtime/Path(row['path']).name
        shutil.copyfile(source,target);need(record(target)==expected,'exact_private_copy')
    compiler=C/'p8-peer580-minipc-01/compiler-provenance/cl.exe'
    need(record(compiler)==dict(bytes=old['compiler']['size'],sha256=old['compiler']['sha256']),'accepted_compiler_bytes_not_executed')
    manifest=copy.deepcopy(old);manifest.update(executable=file_record(runtime/Path(old['executable']['path']).name),
        app_ini=file_record(runtime/Path(old['app_ini']['path']).name),compiler=file_record(compiler),
        resolved_libraries=[file_record(runtime/Path(r['path']).name) for r in old['resolved_libraries']],
        runtime_auxiliary_files={k:file_record(runtime/Path(r['path']).name) for k,r in old['runtime_auxiliary_files'].items()},
        windows_backend=file_record(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py'))
    manifest['loader_environment']['PATH']=str(runtime)+os.pathsep+str(support.GIT.parent)+r';C:\Windows\System32'
    manifest['compiled_fixture_context']=qualified_fixture()
    need(manifest['build_flags']==old['build_flags'] and runtime_content_identity(manifest)==old['runtime_identity'],'locations_only')
    manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
    need(manifest['runtime_fingerprint']==FP,'exact_control_content_identity');verify_runtime(manifest)
    save(ctx.out/'runtime.json',manifest);return manifest


def worker():
    state=dict(kind='axone_windows_peer_p8_numerical_control_native_gate',schema_version=1,execution_node=ctx.node,
        execution_scope='P8_peer_first_target_numerical_control',expected_cases=1,selected_test_id=ID,
        complete=False,finished=False,native_launch_consumed=False,native_checks_passed=False,models_executed=False,
        Train_executed=False,Cal_executed=False,threshold_selected=False,compiler_executed=False,
        whole_scientific_Test_replayed=False,numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
    monitor=None
    try:
        own,p=ctx.declaration();root=shared_root();config,admitted,old,claim=basis(root,own)
        fixtures=qualified_fixture()
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification,audit_junit
        from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import OutputBudgetGuard
        from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
        manifest=deploy(root,old);inputs=ctx.out/'inputs';inputs.mkdir(exist_ok=False);data=[]
        for row in config['original_inputs']:
            source=shared_ref(root,row);target=inputs/source.name;shutil.copyfile(source,target)
            need(record(target)=={k:row[k] for k in ('bytes','sha256')},'five_private_input_bytes')
            data.append(dict(name=row['name'],**ref(target)))
        limits=dict(maximum_wall_seconds=3600,maximum_memory_bytes=2*GIB,maximum_primary_bytes=512*MIB,
            maximum_log_bytes=64*MIB,minimum_free_bytes=32*GIB,guard_poll_seconds=1.)
        monitor=OutputBudgetGuard(ctx.out,ctx.out/'cancel.json',limits)
        with ExitStack() as locks:
            # Existing AX queues use these same host slots. No foreign task or
            # .15 lock is stopped, replaced or treated as a stale PID file.
            locks.enter_context(exclusive_dispatch(C/'main-peer-queue-node-n8.lock'))
            locks.enter_context(exclusive_dispatch(C/'local-evaluation-admission-worker.lock'))
            save(ctx.out/'resource-preflight.json',dict(resources=resources(),output=monitor.preflight(),
                own_peer_host_slots_held=True,central_15_Native_lock_acquired=False))
            basis(root,own);verify_runtime(manifest)
            need(qualified_fixture()==fixtures==manifest['compiled_fixture_context'],'unchanged_actual_fixture_before_Native')
            specification=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(ctx.out/'runtime.json'),
                source_root=str(SDK),expected_test_ids=[ID],maximum_wall_seconds=3600,asan_options='',cooperative_runtime_capture=True,
                process_limits=dict(memory_bytes=2*GIB,maximum_processes=8),worker_lock=str(C/'p8-peer-model-native-worker.lock'),
                artifact_directories={},data_inputs=data)
            need(supported_specification(specification),'supported_exact_frozen_data_gate');save(ctx.out/'gate-specification.json',specification)
            first=dict(kind='axone_P8_peer_first_target_numerical_control_claim',schema_version=1,physical_execution_sha256=KEY,
                execution_node=ctx.node,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
                case_id=config['case_id'],attempt_id=config['attempt_id'],runtime_fingerprint=FP,native_ID=ID,
                physical_definition=config['physical_definition'],configuration=CONFIG_RECORD,capacity_admission=admitted['capacity_admission'],
                original_inputs=config['original_inputs'],private_data_inputs=data,automatic_native_retry_allowed=False,
                Train_allowed=False,Cal_allowed=False,whole_Test_replay_allowed=False,numerical_equivalence_attested=False)
            claim.parent.mkdir(parents=True,exist_ok=False);save(claim,first);shutil.copyfile(claim,ctx.out/'first-native-claim.json')
            state.update(native_launch_consumed=True,first_claim_record=ref(claim),physical_execution_sha256=KEY,
                models_executed=None,central_capacity_ticket=admitted['capacity_admission']['ticket'])
            gate=run_native_gate(ctx.out/'gate-specification.json',ctx.out/'native-gate',monitor=monitor,cancel_file=monitor.cancel)
            closed=read(ctx.out/'native-gate/process/result.json');state.update(gate=gate,native_process=closed,
                models_executed=(ctx.out/'native-gate/process/owned-process.json').is_file())
            need(natural(closed) and gate['validity']=='valid' and gate['assertion_status']=='passed' and
                closed['cooperative_capture']=='completed' and closed['runtime_provenance']=='loaded_files_captured' and
                audit_junit(ctx.out/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],'one_closed_captured_control_body')
            need(record(claim)==record(ctx.out/'first-native-claim.json'),'immutable_consumed_claim')
            basis(root,own,claim_absent=False);verify_runtime(manifest)
            need(qualified_fixture()==fixtures,'unchanged_actual_fixture_after_Native')
            need(source_closure(SDK)==old['source_closure'] and all(record(row['path'])=={k:row[k] for k in ('bytes','sha256')} for row in data),
                'unchanged_SDK_and_private_inputs')
            state.update(complete=True,native_checks_passed=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
                runtime_fingerprint=FP,retained_original_525_not_replayed=True,consolidation_and_independent_comparison_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    finally:
        if monitor is not None:
            try:state['resource_report']=monitor.report()
            except Exception:state.update(complete=False,resource_report_error=traceback.format_exc())
        state['finished']=True;save(ctx.out/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
