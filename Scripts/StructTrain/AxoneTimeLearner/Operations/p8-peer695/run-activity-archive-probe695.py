"""Pure-decoder Native with production-sized Jobs; no neuron or training."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import traceback
import uuid
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer695-source-01'
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('archive695_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_activity_archive_native_probe' and P['Native_pure_decoder_allowed'] is True and
    P['models_allowed'] is P['scientific_first_claim_allowed'] is False and
    P['limits']==dict(memory_bytes=8*1024**3,maximum_processes=32,maximum_wall_seconds=118800),
    'explicit_pure_probe_with_production_owner_limits')
ctx=support.PeerControl(695,Path(__file__),P,source_files=9)
PRIMARY=D/'NativeChecks/p8-activity-archive-probe695-01'
SOURCE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/private-scientific-source-v1/p8s_span25_r01_same_o7_uniform_activity_plastic_seq.json'


def worker():
    value=dict(complete=False,Native_executed=False,models_executed=False,
        scientific_first_claim_consumed=False,full_P8_accepted=False)
    guard=None
    try:
        own,_=ctx.declaration()
        import p8_activity_case_archive as contract
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification,audit_junit
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        baseline=D/'Reviews/p8-activity691-admission-closed-01/global-capacity-preflight.json'
        disk=support.read(baseline)
        support.need(shutil.disk_usage(D).free>=disk['required_free_bytes']+8*1024**3,'actual_disk_with_probe_headroom')
        PRIMARY.mkdir(exist_ok=False)
        manifest=support.read(D/'Reviews/p8-longwall-runtime519-01/runtime.json');verify_runtime(manifest)
        support.need(manifest['runtime_fingerprint']==contract.FP and
            source_closure(support.SDK)==manifest['source_closure'],'unchanged_qualified_runtime')
        support.save(PRIMARY/'runtime.json',manifest)
        raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],SOURCE);source=json.loads(raw)
        support.need(source['runtime_execution_allowed'] is False,'probe_input_cannot_authorize_training')
        inputs=PRIMARY/'inputs';inputs.mkdir(exist_ok=False);(inputs/'runtime-case.json').write_bytes(raw)
        receiver=source['training_binding']['physical_and_algorithm_parameters']['receiver_reference']
        receiver_path=D/receiver['archive_relative']
        support.need(support.record(receiver_path)['sha256']==receiver['archive_sha256'],'exact_reference_fixture')
        shutil.copyfile(receiver_path,inputs/'receiver-reference.json')
        data=[dict(name=name,**support.ref(inputs/filename)) for name,filename in
            (('P8_private_train_cal_case','runtime-case.json'),('P8_receiver_reference','receiver-reference.json'))]
        pool=DiskCapacity.create(C/'p8-activity695-probe-capacity-v1',D,
            '7d37d9df-beda-4bdd-9cc2-7068e364f154','CC129017',8*1024**3)
        case='activity_archive_probe695';attempt=PRIMARY.name
        ticket=pool.reserve(attempt,case,support.SDK_ROOT,8*1024**3,uuid.uuid4().hex,purpose='native')
        value['diagnostic_reservation_created']=True
        admission=pool.admit(ticket,case_id=case,root_commit=support.SDK_ROOT,
            storage_id=pool.capability['storage_id'],minimum_bytes=8*1024**3)
        key=hashlib.sha256(b'pure_archive_probe695\0'+raw).hexdigest()
        a=dict(case_id=case,attempt_id=attempt,method='activity_plastic',execution_node=ctx.node,
            physical_execution_sha256=key,central_capacity_admission=admission,
            generated_config_workspace_path=SOURCE,runtime_case=support.ref(inputs/'runtime-case.json'),
            diagnostic_probe=True)
        support.save(PRIMARY/'accepted-admission.json',a)
        context=PRIMARY/'execution-context';context.mkdir(exist_ok=False)
        for name in ['source.json','protocol.json','source-packet-verification.json',*[r['name'] for r in own['files']]]:
            shutil.copyfile(OWN/name,context/name)
        support.save(PRIMARY/'case-launch.json',dict(case_id=case,attempt_id=attempt,primary=str(PRIMARY),
            source_root=own['root_commit'],source_bin=own['bin_commit'],configuration_workspace_path=SOURCE,
            configuration_record=a['runtime_case'],diagnostic_probe=True))
        assets=[manifest['executable'],manifest['app_ini'],*manifest['resolved_libraries'],*manifest['runtime_auxiliary_files'].values()]
        (PRIMARY/'retained-runtime').mkdir(exist_ok=False)
        for row in assets:
            target=PRIMARY/'retained-runtime'/Path(row['path']).name;shutil.copyfile(row['path'],target)
            support.need(support.record(target)==dict(bytes=row['size'],sha256=row['sha256']),'exact_retained_runtime_asset')
        import p8_longwall_output_guard as file_guard
        import p8_server15_cohost_resources as memory
        guard=memory.MemoryGuard(file_guard.make_guard(PRIMARY,P,manifest))
        support.save(PRIMARY/'resource-preflight.json',guard.preflight())
        specification=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(PRIMARY/'runtime.json'),
            source_root=str(support.SDK),expected_test_ids=[contract.PROBE_ID],maximum_wall_seconds=108000,asan_options='',
            cooperative_runtime_capture=True,process_limits=dict(memory_bytes=6*1024**3,maximum_processes=16),
            worker_lock=str(PRIMARY/'native-worker.lock'),artifact_directories={},data_inputs=data)
        support.need(supported_specification(specification),'supported_pure_decoder_gate')
        support.save(PRIMARY/'gate-specification.json',specification)
        import p8_private_claim_ownership as ownership
        owner=ownership.current_owner(ctx.job,ctx.entry,P['limits'])
        first=dict(kind='axone_P8_activity_archive_probe_claim',schema_version=2,case_id=case,attempt_id=attempt,
            physical_execution_sha256=key,runtime_fingerprint=contract.FP,execution_node=ctx.node,
            producer_root=own['root_commit'],producer_bin=own['bin_commit'],original_coordinator=owner,
            capacity_admission=admission,data_inputs=data,automatic_native_retry_allowed=False,
            independent_Test_available_to_training=False,diagnostic_probe=True)
        claim=D/'ArchiveProbeClaims'/attempt/'first-probe-claim.json';claim.parent.mkdir(exist_ok=False,parents=True)
        support.save(claim,first);shutil.copyfile(claim,PRIMARY/'first-native-claim.json')
        gate=run_native_gate(PRIMARY/'gate-specification.json',PRIMARY/'native-gate',monitor=guard,cancel_file=guard.cancel)
        native=support.read(PRIMARY/'native-gate/process/result.json')
        support.need(support.natural(native) and gate['validity']=='valid' and gate['assertion_status']=='passed' and
            audit_junit(PRIMARY/'native-gate/native.xml',[contract.PROBE_ID],full_names=True)==gate['inventory'],
            'actual_pure_decoder_closed_capture')
        result=dict(kind='axone_P8_activity_archive_probe',schema_version=1,complete=True,finished=True,
            first_claim_consumed=False,probe_claim_created=True,Native_executed=True,models_executed=False,
            independent_Test_executed=False,full_P8_accepted=False,gate=gate,native_process=native)
        support.save(PRIMARY/'result.json',result)
        support.save(PRIMARY/'wrapper-result.json',dict(complete=True,finished=True,actual_dispatch_performed=True,
            case_id=case,attempt_id=attempt,result_record=support.ref(PRIMARY/'result.json'),diagnostic_only=True))
        names=['accepted-admission.json','runtime.json','case-launch.json','first-native-claim.json','gate-specification.json',
            'inputs/runtime-case.json','inputs/receiver-reference.json','native-gate/process/owned-process.json',
            'native-gate/process/request.json','native-gate/process/limits-before-exec.json']
        binding=dict(kind='axone_P8_activity_execution_bindings',schema_version=1,profile='archive_probe',
            execution_node=ctx.node,scientific_completion_attested=False,cases=[dict(case_id=case,attempt_id=attempt,
            origin_primary=str(PRIMARY),admission=a,owner_identity=owner['identity'],source=own,
            native_identity=support.read(PRIMARY/'native-gate/process/owned-process.json'),
            frozen_records={name:support.record(PRIMARY/name) for name in names})])
        support.save(PRIMARY/'activity-binding.json',binding)
        verify_runtime(manifest)
        support.need(source_closure(support.SDK)==manifest['source_closure'],'SDK_unchanged_after_probe')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            Native_executed=True,primary=str(PRIMARY),actual_pure_decoder_ID=contract.PROBE_ID,
            native_identity=binding['cases'][0]['native_identity'],owner_identity=owner['identity'],
            binding=support.ref(PRIMARY/'activity-binding.json'),capacity_ticket=support.ref(ticket),
            archive_contract_source=support.record(OWN/'p8_activity_case_archive.py'),
            scientific_primary_claim_namespace_untouched=True,closed_archive_review_and_settlement_still_required=True)
    except Exception:value['error']=traceback.format_exc()
    if guard is not None:value['resource_report']=guard.report()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
