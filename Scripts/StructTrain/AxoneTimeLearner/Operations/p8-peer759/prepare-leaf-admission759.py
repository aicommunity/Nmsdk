"""Freeze one conditional D4 pair and reserve one new output; no model/claim."""
import hashlib
import json
from pathlib import Path
import re
import sys
import traceback
import uuid
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer759-source-01';SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json');GIB,MIB=1024**3,1024**2
support.need(P['kind']=='axone_P8_detached_leaf759_D4_admission' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','compiler_allowed','claim_consumption_allowed')),'finite759_admission_only')
ctx=support.PeerControl(759,Path(__file__),P,source_files=4)
OUT=D/'Reviews/p8-detached-leaf759-D4-admission-01'
RUNTIME=D/'Reviews/p8-detached-leaf757-runtime-candidate-01/runtime.json'
PREP=D/'Reviews/p8-leaf-replay753-preparation-01'
ATTEMPT='p8-d4-n15-span50-r01-hetero-leaf-replay-01'
CASE='p8diag_span50_r01_o7_hetero_detached_leaf_d4'
ID='AxoneP8LeafReplay.SavedBoundaryStreamsOnDetachedLeaf'
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
PREFIX='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/conduction-diagnostics-v1/'
FP='f8c4f4fe6e8282d3f559d265365db768829338afce4506e9a3362ccba7fde1ca'

def worker():
    value=dict(complete=False,Native_executed=False,models_executed=False,compiler_executed=False,
        new_reservations_created=False,first_claim_consumed=False,full_training_allowed=False,
        numerical_equivalence_attested=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        support.need(re.fullmatch('[a-z][a-z0-9-]{1,95}',ATTEMPT) and re.fullmatch('[a-z0-9_]+',CASE),'service_identifiers_before_reservation')
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        support.need(support.record(D/'archive.root.json')==dict(bytes=417,
            sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4'),'actual15E_root_marker')
        audited=C/'p8-peer758-aqua3060-01';raw='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-admission758/'
        for name in ('verification.json','owner.json'):
            support.need((audited/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],raw+name),'exact758_'+name)
        proof=support.read(audited/'verification.json')
        support.need(support.natural(support.read(audited/'owner.json')) and proof['complete'] is proof['candidate_runtime_verified'] is True and
            proof['scientific_dispatch_admitted'] is proof['numerical_equivalence_attested'] is False,'closed758_runtime_not_science')
        support.need(support.ref(RUNTIME)==proof['runtime_manifest'] and
            RUNTIME.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],raw+'runtime.json'),'exact_independently_accepted_runtime')
        manifest=support.read(RUNTIME);verify_runtime(manifest)
        support.need(manifest['runtime_fingerprint']==FP and source_closure(SDK)==manifest['source_closure'],'same_leaf_payload_and_executing_SDK')
        old=C/'p8-peer753-aqua3060-01';raw753='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-closed753/'
        for name in ('verification.json','owner.json'):
            support.need((old/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],raw753+name),'exact753_'+name)
        prepared=support.read(PREP/'prepared-inputs.json');prep_proof=support.read(old/'verification.json')
        support.need(support.natural(support.read(old/'owner.json')) and prep_proof['complete'] is True and
            prep_proof['full_written_binary64_values_verified']==60002 and
            support.ref(PREP/'prepared-inputs.json')==prep_proof['prepared_inputs'] and
            (PREP/'prepared-inputs.json').read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],PREFIX+'D4-prepared753.json'),
            'exact_complete_two_stream_preparation')
        references=[prepared['original_case'],prepared['original_initial_fingerprints'],prepared['expected_leaf_trace'],
            *[row['record'] for row in prepared['inputs']]]
        for row in references:support.need(support.record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'all753_derived_input_bytes')
        condition=support.read(prepared['original_case']['path'])
        support.need(condition['id']=='p8s_span50_r01_same_o7_hetero_teacher_plastic_seq' and
            condition['kind']=='axone_p8_private_train_cal_case' and condition['training_binding']['M']==4 and
            condition['training_binding']['frequency_hz']==20000,'original_same_span50_case')
        receiver=D/'NativeChecks/common-conditions-full-89d084b1-01/native-gate/native/AxoneReceiverKernel/independent_c25pf/receiver-archive.json'
        expected_receiver=condition['training_binding']['physical_and_algorithm_parameters']['receiver_reference']['archive_sha256']
        support.need(support.record(receiver)==dict(bytes=1074213,sha256=expected_receiver),'exact_original_receiver_archive')
        control=dict(kind='axone_D4_two_stream_admission',schema_version=1,runtime_execution_admitted=True,
            full_training_allowed=False,prepared_inputs_sha256=support.record(PREP/'prepared-inputs.json')['sha256'],
            original_case_id=condition['id'],samples_per_condition=30001,frequency_hz=20000,
            original_source_role='ordinary_generator_retained_D1',diagnostic_source_role='exact_recorded_component_boundary',
            A_baseline_bit_equivalence_required_before_B=True,B_conditional_on_A=True,only_detached_leaf_calculated=True,
            packet_pruning_allowed=False,delay_edits_allowed=False,Cal_allowed=False,Test_allowed=False,
            original_scientific_claim_reuse_allowed=False)
        support.save(OUT/'diagnostic-control.json',control)
        rows=[('P8_leaf_replay_control',OUT/'diagnostic-control.json'),('P8_leaf_replay_prepared_inputs',PREP/'prepared-inputs.json'),
            ('P8_private_train_cal_case',Path(prepared['original_case']['path'])),
            ('P8_original_initial_fingerprints',Path(prepared['original_initial_fingerprints']['path'])),('P8_receiver_reference',receiver),
            ('P8_leaf_input_A',Path(prepared['inputs'][0]['record']['path'])),
            ('P8_generator_input_B',Path(prepared['inputs'][1]['record']['path'])),
            ('P8_expected_leaf_A',Path(prepared['expected_leaf_trace']['path']))]
        inputs=[dict(name=name,**support.ref(path)) for name,path in rows]
        support.need(len({Path(row['path']).name for row in inputs})==len(inputs)==8,'unique_exact_input_basenames')
        physical=dict(kind='axone_P8_D4_detached_leaf_replay',schema_version=1,execution_node='AQUA3060',native_ID=ID,
            original_case_id=condition['id'],source_packet_policy='whole_exact_recorded_boundary_no_event_reconstruction',
            carrier='NAxoneChainAndDelay',segments=3,delays=2,frequency_hz=20000,samples_per_condition=30001,
            maximum_conditions=2,B_requires_A_binary64_equivalence=True,executable_sha256=manifest['executable']['sha256'],
            INI_sha256=manifest['app_ini']['sha256'],library_sha256=sorted(row['sha256'] for row in manifest['resolved_libraries']),
            input_bytes=[{k:row[k] for k in ('name','bytes','sha256')} for row in inputs])
        key=hashlib.sha256(json.dumps(physical,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
        claim=D/'PrimaryClaims/P8DetachedLeafDiagnostics'/key/'first-native-claim.json'
        support.need(not claim.parent.exists(),'new_D4_identity_never_consumed')
        config=dict(kind='axone_P8_D4_detached_leaf_inputs',schema_version=1,case_id=CASE,attempt_id=ATTEMPT,
            execution_node='AQUA3060',native_ID=ID,source_root=str(SDK),source_commit=manifest['source_closure']['root']['head'],
            runtime_manifest=support.ref(RUNTIME),runtime_fingerprint=FP,data_inputs=inputs,physical_definition=physical,
            physical_execution_sha256=key,first_claim=str(claim),reserved_bytes=GIB,maximum_windows=2,minimum_windows=1,
            expected_samples_per_window=30001,expected_scalars_per_window=450015,B_conditional_on_A_equivalence=True,
            native_limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=3600),
            outer_limits=dict(memory_bytes=4*GIB,maximum_processes=32,maximum_wall_seconds=5400),
            maximum_primary_bytes=512*MIB,maximum_log_bytes=64*MIB,minimum_free_bytes=64*GIB,
            original_scientific_claim_reuse_allowed=False,automatic_retry_allowed=False,full_training_allowed=False,
            Cal_allowed=False,Test_allowed=False,numerical_equivalence_attested=False,causal_mechanism_established=False)
        support.save(OUT/'diagnostic-inputs.json',config)
        pool=DiskCapacity(C/'bound-runtime-control-primary-capacity-v1')
        support.need(pool.capability['storage_id']==ARCHIVE and pool.capability['disk_root']==str(D),'same_central_quantity_registry')
        ticket=pool.reserve(ATTEMPT,CASE,config['source_commit'],GIB,uuid.uuid4().hex)
        value.update(new_reservations_created=True,capacity_ticket=support.ref(ticket))
        admitted=pool.admit(ticket,case_id=CASE,root_commit=config['source_commit'],storage_id=ARCHIVE,minimum_bytes=GIB)
        admission=dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],case_id=CASE,attempt_id=ATTEMPT,
            configuration=support.ref(OUT/'diagnostic-inputs.json'),diagnostic_control=support.ref(OUT/'diagnostic-control.json'),
            physical_execution_sha256=key,capacity_admission=admitted,first_claim=str(claim),first_claim_consumed=False,
            separate_runtime_resource_preflight_and_Git_readback_required=True,only_declared_D4_pair_allowed=True,
            full_training_allowed=False,Cal_allowed=False,Test_allowed=False,original_scientific_claim_reuse_allowed=False)
        support.save(OUT/'admission.json',admission)
        verify_runtime(manifest)
        support.need(not claim.parent.exists() and all(support.record(row['path'])=={k:row[k] for k in ('bytes','sha256')} for row in inputs),
            'all_inputs_unchanged_and_D4_unconsumed')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            generated_config_workspace_path=PREFIX+'D4-span50-r01-hetero-leaf-inputs.json',
            generated_control_workspace_path=PREFIX+'D4-span50-r01-hetero-leaf-control.json',
            configuration=support.ref(OUT/'diagnostic-inputs.json'),diagnostic_control=support.ref(OUT/'diagnostic-control.json'),
            admission=support.ref(OUT/'admission.json'),physical_execution_sha256=key,quantity_reserved_bytes=GIB)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1
if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
