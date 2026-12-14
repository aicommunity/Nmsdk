"""Freeze one first-reference D1 diagnostic and reserve its new output, no models."""
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace
import traceback
import uuid
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer741-source-01';SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_cohort_case_archive as contract
P=support.read(OWN/'protocol.json');GIB,MIB=1024**3,1024**2
support.need(P['kind']=='axone_P8_conduction741_D1_admission' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','compiler_allowed','claim_consumption_allowed')) and
    P['limits']==dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800),'finite741_admission_only')
ctx=support.PeerControl(741,Path(__file__),P,source_files=7)
OUT=D/'Reviews/p8-conduction741-D1-admission-01'
RUNTIME=D/'Reviews/p8-conduction737-runtime-candidate-01/runtime.json'
ATTEMPT='p8-conduction740-n15-span50-r01-hetero-teacher-plastic-d1-01'
CASE='p8diag_span50_r01_same_o7_hetero_teacher_plastic_d1'
ORIGINAL='p8-local596-n8-span50-r01-hetero-teacher-plastic-01'
ORIGINAL_CASE='p8s_span50_r01_same_o7_hetero_teacher_plastic_seq'
ID='AxoneP8ConductionPassive.CapturesFirstReferenceWithPassiveIntermediateSites'
PREFIX='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/conduction-diagnostics-v1/'
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'


def worker():
    value=dict(complete=False,Native_executed=False,models_executed=False,compiler_executed=False,
        new_reservations_created=False,first_claim_consumed=False,full_training_allowed=False,
        numerical_equivalence_attested=False,scientific_P8_complete=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        support.need(re.fullmatch('[a-z][a-z0-9-]{1,95}',ATTEMPT) and re.fullmatch('[a-z0-9_]+',CASE),
            'valid_new_admission_identifiers_before_expensive_reading')
        failed=C/'p8-peer739-aqua3060-01';previous=D/'Reviews/p8-conduction739-D1-admission-01'
        raw739='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-admission739-identity-failure/'
        for name in ('verification.json','owner.json','diagnostic-inputs.json','diagnostic-control.json'):
            path=(failed/name) if name in ('verification.json','owner.json') else previous/name
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],raw739+name),'exact_failed739_'+name)
        refused=support.read(failed/'verification.json');closed=support.read(failed/'owner.json')
        support.need(refused['complete'] is refused['Native_executed'] is refused['new_reservations_created'] is
            refused['first_claim_consumed'] is False and refused['error'].endswith('ValueError: main_capacity_attempt_identity\n') and
            closed['execution']=='process_error' and closed['returncode']==1 and closed['validity']=='valid' and
            closed['all_processes_closed'] is True and closed['descendants_terminated'] is False,'closed739_pre_reservation_identity_refusal')
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        support.need(support.record(D/'archive.root.json')==dict(bytes=417,
            sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4'),'identified_actual15E')
        audit=C/'p8-peer738-aqua3060-01';raw='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-admission738/'
        for name in ('verification.json','owner.json'):
            support.need((audit/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],raw+name),'exact738_'+name)
        audited=support.read(audit/'verification.json')
        support.need(support.natural(support.read(audit/'owner.json')) and audited['complete'] is True and
            audited['candidate_runtime_verified'] is audited['original734_failure_preserved'] is True and
            audited['numerical_equivalence_attested'] is audited['scientific_dispatch_admitted'] is False,'closed738_runtime_only')
        support.need(RUNTIME.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],raw+'runtime.json') and
            support.ref(RUNTIME)==audited['runtime_manifest'],'same_independently_accepted_runtime')
        manifest=support.read(RUNTIME);verify_runtime(manifest)
        support.need(source_closure(SDK)==manifest['source_closure'] and
            manifest['runtime_fingerprint']=='817c45f293d1627be17c6b7eeacaa7da3c3c43e88dd55f93ca7332e6bd4e6e7e',
            'same_passive_D1_payload_and_execution_SDK')
        primary=D/'NativeChecks'/ORIGINAL;pointer=D/'Seals'/ORIGINAL/'pointer.archive.json'
        saved='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-teacher50-closed630/plastic/'
        support.need(pointer.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],saved+'pointer.archive.json'),
            'exact_existing_original_archive_pointer')
        sealer=support.load('conduction741_sealer',OWN/'Seal-Server15Attempt.py')
        args=SimpleNamespace(data_root=D,archive_id=ARCHIVE,maximum_bytes=8*GIB,maximum_files=50000,verify_pointer=pointer)
        with redirect_stdout(io.StringIO()):sealer.verify(args)
        status=contract.terminal(primary)
        support.need(status['positive_closed_Native_evidence_complete'] is True,'original_closed_capture_not_new_execution')
        old_inputs=support.read(primary/'gate-specification.json')['data_inputs']
        expected=[('P8_private_train_cal_case','runtime-case.json',39985,
            '09bfa6ae78a2350f90223316af76ec1a884ff3c096dc61a7f033e1b480e3b4c2'),
            ('P8_receiver_reference','receiver-reference.json',1074213,
            '577c04fa3014f970f7c7e23d7aa1e4e64bd6303ab8be85d43b43a5459572b726')]
        support.need(len(old_inputs)==2,'original_two_data_inputs')
        inputs=[]
        for row,(name,basename,size,sha) in zip(old_inputs,expected):
            path=primary/'inputs'/basename
            support.need(row['name']==name and row['bytes']==size and row['sha256']==sha and
                support.record(path)==dict(bytes=size,sha256=sha),'exact_original_input_bytes_after_relocation')
            inputs.append(dict(name=name,**support.ref(path)))
        condition=support.read(inputs[0]['path'])
        support.need(condition['id']==ORIGINAL_CASE and condition['schedule']=='complete_sessions' and
            condition['training_binding']['method']=='teacher_plastic','original_single_teacher_plastic_case')
        baseline=D/'Reviews/p8-teacher50-observation731-01/plastic/diagnosis.json'
        support.need(support.record(baseline)==dict(bytes=14037,
            sha256='055b0f52a8b5339e9972834b6a1aee2e609956b75c579a5708ef60c3bd5296f4'),'independently_read_original_first_window')
        control=dict(kind='axone_p8_conduction_D1_admission',schema_version=1,control_id='D1',
            runtime_execution_admitted=True,original_case_id=ORIGINAL_CASE,full_training_allowed=False,
            first_reference_window_only=True,expected_samples=30001,frequency_hz=20000,
            intermediate_values_passive_post_calculation_reads=True,observer_links_allowed=False,
            packet_pruning_allowed=False,delay_edits_allowed=False,Cal_allowed=False,Test_allowed=False,
            original_scientific_claim_reuse_allowed=False)
        support.save(OUT/'diagnostic-control.json',control)
        inputs.append(dict(name='P8_conduction_diagnostic_control',**support.ref(OUT/'diagnostic-control.json')))
        physical=dict(kind='axone_P8_passive_conduction_first_reference_D1',schema_version=1,execution_node='AQUA3060',
            native_ID=ID,original_case_id=ORIGINAL_CASE,source_packet_policy='whole_M4_on_every_path',
            frequency_hz=20000,samples=30001,input_index=0,purpose='CapturingReferences',
            executable_sha256=manifest['executable']['sha256'],INI_sha256=manifest['app_ini']['sha256'],
            library_sha256=sorted(row['sha256'] for row in manifest['resolved_libraries']),
            input_bytes=[{k:row[k] for k in ('name','bytes','sha256')} for row in inputs])
        key=hashlib.sha256(json.dumps(physical,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
        support.need((OUT/'diagnostic-control.json').read_bytes()==(previous/'diagnostic-control.json').read_bytes() and
            key==support.read(previous/'diagnostic-inputs.json')['physical_execution_sha256'],
            'only_service_identifiers_changed_original_D1_physics_preserved')
        claim=D/'PrimaryClaims/P8ConductionPassiveDiagnostics'/key/'first-native-claim.json'
        support.need(not claim.parent.exists(),'new_D1_identity_never_consumed')
        config=dict(kind='axone_P8_conduction_D1_inputs',schema_version=1,case_id=CASE,attempt_id=ATTEMPT,
            execution_node='AQUA3060',native_ID=ID,source_root=str(SDK),source_commit=manifest['source_closure']['root']['head'],
            runtime_manifest=support.ref(RUNTIME),runtime_fingerprint=manifest['runtime_fingerprint'],data_inputs=inputs,
            original_attempt_id=ORIGINAL,original_archive_pointer=support.ref(pointer),baseline_diagnosis=support.ref(baseline),
            physical_definition=physical,physical_execution_sha256=key,first_claim=str(claim),reserved_bytes=GIB,
            expected_windows=1,expected_samples=30001,expected_common_dense_scalars=450015,
            native_limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=3600),
            outer_limits=dict(memory_bytes=4*GIB,maximum_processes=32,maximum_wall_seconds=5400),
            maximum_primary_bytes=512*MIB,maximum_log_bytes=64*MIB,minimum_free_bytes=64*GIB,
            original_scientific_claim_reuse_allowed=False,automatic_retry_allowed=False,full_training_allowed=False,
            Cal_allowed=False,Test_allowed=False,numerical_equivalence_attested=False,causal_localization_attested=False)
        support.save(OUT/'diagnostic-inputs.json',config)
        pool=DiskCapacity(C/'bound-runtime-control-primary-capacity-v1')
        support.need(pool.capability['storage_id']==ARCHIVE and pool.capability['disk_root']==str(D),'actual_central_quantity_registry')
        ticket=pool.reserve(ATTEMPT,CASE,config['source_commit'],GIB,uuid.uuid4().hex)
        value.update(new_reservations_created=True,capacity_ticket=support.ref(ticket))
        admitted=pool.admit(ticket,case_id=CASE,root_commit=config['source_commit'],storage_id=ARCHIVE,minimum_bytes=GIB)
        admission=dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            case_id=CASE,attempt_id=ATTEMPT,configuration=support.ref(OUT/'diagnostic-inputs.json'),
            diagnostic_control=support.ref(OUT/'diagnostic-control.json'),physical_execution_sha256=key,
            capacity_admission=admitted,first_claim=str(claim),first_claim_consumed=False,
            separate_runtime_resource_preflight_and_Git_readback_required=True,only_first_reference_window_allowed=True,
            full_training_allowed=False,Cal_allowed=False,Test_allowed=False,original_scientific_claim_reuse_allowed=False)
        support.save(OUT/'admission.json',admission)
        with redirect_stdout(io.StringIO()):sealer.verify(args)
        support.need(contract.terminal(primary)==status and not claim.parent.exists(),'original_archive_unchanged_and_D1_unconsumed')
        verify_runtime(manifest)
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            generated_config_workspace_path=PREFIX+'D1-span50-r01-hetero-teacher-plastic-inputs.json',
            generated_control_workspace_path=PREFIX+'D1-span50-r01-hetero-teacher-plastic-control.json',
            configuration=support.ref(OUT/'diagnostic-inputs.json'),diagnostic_control=support.ref(OUT/'diagnostic-control.json'),
            admission=support.ref(OUT/'admission.json'),physical_execution_sha256=key,quantity_reserved_bytes=GIB)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
