"""One admitted conditional A/B diagnostic; no retry or training."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer760-source-01';SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json');GIB,MIB=1024**3,1024**2
support.need(P['kind']=='axone_P8_leaf760_exact_D4_pair' and P['node']=='AQUA3060' and P['Native_allowed'] is True and
    all(P[k] is False for k in ('full_training_allowed','Cal_allowed','Test_allowed','automatic_retry_allowed')) and
    P['limits']==dict(memory_bytes=4*GIB,maximum_processes=32,maximum_wall_seconds=5400),'finite760_conditional_pair')
ctx=support.PeerControl(760,Path(__file__),P,source_files=5)
OUT=D/'Reviews/p8-leaf760-two-stream-01';ADMIT=D/'Reviews/p8-detached-leaf759-D4-admission-01'
PREFIX='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/conduction-diagnostics-v1/'
CONFIG=PREFIX+'D4-span50-r01-hetero-leaf-inputs.json';CONTROL=PREFIX+'D4-span50-r01-hetero-leaf-control.json'
ID='AxoneP8LeafReplay.SavedBoundaryStreamsOnDetachedLeaf'
FP='f8c4f4fe6e8282d3f559d265365db768829338afce4506e9a3362ccba7fde1ca'
NAMES=['P8_leaf_replay_control','P8_leaf_replay_prepared_inputs','P8_private_train_cal_case',
    'P8_original_initial_fingerprints','P8_receiver_reference','P8_leaf_input_A','P8_generator_input_B','P8_expected_leaf_A']

def basis(own,claim_absent=True):
    raw='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-admission759/'
    for name in ('verification.json','owner.json','admission.json','diagnostic-inputs.json','diagnostic-control.json'):
        path=(C/'p8-peer759-aqua3060-01'/name) if name in ('verification.json','owner.json') else ADMIT/name
        support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],raw+name),'exact759_'+name)
    proof=support.read(C/'p8-peer759-aqua3060-01/verification.json')
    support.need(proof['complete'] is True and support.natural(support.read(C/'p8-peer759-aqua3060-01/owner.json')) and
        proof['first_claim_consumed'] is proof['models_executed'] is False,'closed759_admission_without_execution')
    data=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],CONFIG);control_bytes=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],CONTROL)
    support.need(data==(ADMIT/'diagnostic-inputs.json').read_bytes() and len(data)==P['configuration']['bytes'] and
        hashlib.sha256(data).hexdigest()==P['configuration']['sha256'] and
        control_bytes==(ADMIT/'diagnostic-control.json').read_bytes(),'published_exact_pair_configuration')
    config=json.loads(data);control=json.loads(control_bytes);admitted=support.read(ADMIT/'admission.json')
    key=config['physical_execution_sha256']
    support.need(key==proof['physical_execution_sha256']==admitted['physical_execution_sha256']==P['physical_execution_sha256'] and
        config['kind']=='axone_P8_D4_detached_leaf_inputs' and config['runtime_fingerprint']==FP and config['native_ID']==ID and
        config['execution_node']=='AQUA3060' and config['maximum_windows']==2 and config['minimum_windows']==1 and
        config['expected_samples_per_window']==30001 and config['expected_scalars_per_window']==450015 and
        config['B_conditional_on_A_equivalence'] is True and config['reserved_bytes']==GIB and
        config['native_limits']==dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=3600) and
        config['outer_limits']==P['limits'] and all(config[k] is False for k in ('original_scientific_claim_reuse_allowed',
            'automatic_retry_allowed','full_training_allowed','Cal_allowed','Test_allowed','numerical_equivalence_attested','causal_mechanism_established')),
        'exact_D4_one_conditional_pair_scope')
    support.need(control['kind']=='axone_D4_two_stream_admission' and control['schema_version']==1 and
        control['runtime_execution_admitted'] is True and control['full_training_allowed'] is False and
        control['A_baseline_bit_equivalence_required_before_B'] is control['B_conditional_on_A'] is
        control['only_detached_leaf_calculated'] is True,'native_control_conditional_leaf_only')
    reference=config['runtime_manifest'];support.need(support.record(reference['path'])==
        {k:reference[k] for k in ('bytes','sha256')},'exact758_accepted_runtime')
    manifest=support.read(reference['path']);inputs=config['data_inputs']
    support.need([r['name'] for r in inputs]==NAMES,'all_eight_declared_inputs')
    for row in inputs:support.need(support.record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'all_immutable_inputs')
    physical=dict(kind='axone_P8_D4_detached_leaf_replay',schema_version=1,execution_node='AQUA3060',native_ID=ID,
        original_case_id=control['original_case_id'],source_packet_policy='whole_exact_recorded_boundary_no_event_reconstruction',
        carrier='NAxoneChainAndDelay',segments=3,delays=2,frequency_hz=20000,samples_per_condition=30001,
        maximum_conditions=2,B_requires_A_binary64_equivalence=True,executable_sha256=manifest['executable']['sha256'],
        INI_sha256=manifest['app_ini']['sha256'],library_sha256=sorted(row['sha256'] for row in manifest['resolved_libraries']),
        input_bytes=[{k:row[k] for k in ('name','bytes','sha256')} for row in inputs])
    support.need(config['physical_definition']==physical and
        hashlib.sha256(json.dumps(physical,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()==key,'recomputed_pair_physical_identity')
    claim=D/'PrimaryClaims/P8DetachedLeafDiagnostics'/key/'first-native-claim.json'
    support.need(str(claim)==config['first_claim']==admitted['first_claim'],'same_new_D4_claim_namespace')
    if claim_absent:support.need(not claim.parent.exists(),'D4_claim_never_consumed')
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    pool=DiskCapacity(C/'bound-runtime-control-primary-capacity-v1');ticket=proof['capacity_ticket']
    support.need(support.record(ticket['path'])=={k:ticket[k] for k in ('bytes','sha256')},'same759_ticket')
    current=pool.admit(ticket['path'],case_id=config['case_id'],root_commit=config['source_commit'],storage_id=pool.capability['storage_id'],minimum_bytes=GIB)
    support.need(current['ticket']==admitted['capacity_admission']['ticket'] and
        current['ticket_record']==admitted['capacity_admission']['ticket_record'],'original759_quantity_admission_preserved')
    return config,admitted,manifest,claim

def worker():
    value=dict(complete=False,Native_executed=False,first_claim_consumed=False,full_training_executed=False,
        Cal_executed=False,Test_executed=False,numerical_equivalence_attested=False,model_calculation_attested=False,
        causal_mechanism_established=False,full_P8_accepted=False)
    guard=None
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification,audit_junit
        from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import OutputBudgetGuard
        from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
        resources=support.load('leaf760_resources',OWN/'p8_local_cohort_dispatch.py').resources
        config,admitted,manifest,claim=basis(own);verify_runtime(manifest)
        support.need(source_closure(SDK)==manifest['source_closure'] and manifest['runtime_fingerprint']==FP,'exact_runtime_and_executing_SDK')
        private=OUT/'inputs';private.mkdir();data=[]
        for row in config['data_inputs']:
            target=private/Path(row['path']).name;shutil.copyfile(row['path'],target)
            support.need(support.record(target)=={k:row[k] for k in ('bytes','sha256')},'unchanged_private_input_copy')
            data.append(dict(name=row['name'],**support.ref(target)))
        guard=OutputBudgetGuard(OUT,OUT/'resource-cancel.json',dict(maximum_wall_seconds=3600,maximum_memory_bytes=2*GIB,
            maximum_primary_bytes=512*MIB,maximum_log_bytes=64*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.))
        def monitor(sample):
            before=guard.samples;guard(sample)
            if before!=guard.samples and guard.first_stop is None:
                available=resources()
                if available['available_physical_bytes']<2*GIB:guard._stop('minimum_available_physical_memory',available,sample)
        with exclusive_dispatch(C/'leaf760-two-stream-worker.lock'):
            support.need(resources()['available_physical_bytes']>=8*GIB and shutil.disk_usage(D).free>=265*GIB,'actual_RAM_and_existing_grants_headroom')
            support.save(OUT/'preflight.json',dict(resources=resources(),output=guard.preflight()))
            basis(own);verify_runtime(manifest)
            specification=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=config['runtime_manifest']['path'],
                source_root=str(SDK),expected_test_ids=[ID],maximum_wall_seconds=3600,asan_options='',cooperative_runtime_capture=True,
                process_limits=dict(memory_bytes=2*GIB,maximum_processes=16),worker_lock=str(OUT/'native-worker.lock'),
                artifact_directories={},data_inputs=data)
            support.need(supported_specification(specification),'supported_exact_eight_input_D4_gate')
            support.save(OUT/'gate-specification.json',specification)
            first=dict(kind='axone_P8_detached_leaf_D4_first_claim',schema_version=1,
                physical_execution_sha256=config['physical_execution_sha256'],physical_definition=config['physical_definition'],
                producer_root=own['root_commit'],producer_bin=own['bin_commit'],runtime_fingerprint=FP,configuration=P['configuration'],
                capacity_admission=admitted['capacity_admission'],private_inputs=data,original_scientific_claim_reused=False,
                automatic_retry_allowed=False,full_training_allowed=False,Cal_allowed=False,Test_allowed=False)
            claim.parent.mkdir(parents=True,exist_ok=False);support.save(claim,first);shutil.copyfile(claim,OUT/'first-native-claim.json')
            value.update(first_claim_consumed=True,first_claim=support.ref(claim),capacity_admission=admitted['capacity_admission'])
            value['Native_executed']=True
            gate=run_native_gate(OUT/'gate-specification.json',OUT/'native-gate',monitor=monitor,cancel_file=guard.cancel)
            closed=support.read(OUT/'native-gate/process/result.json');value.update(gate=gate,native_process=closed)
            support.need(support.natural(closed) and gate['assertion_status']=='passed' and gate['validity']=='valid' and
                closed['cooperative_capture']=='completed' and closed['runtime_provenance']=='loaded_files_captured' and
                audit_junit(OUT/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],'closed_captured_D4_protocol')
            support.need(support.record(claim)==support.record(OUT/'first-native-claim.json'),'immutable_consumed_D4_claim')
            basis(own,claim_absent=False);verify_runtime(manifest)
            support.need(source_closure(SDK)==manifest['source_closure'] and
                all(support.record(row['path'])=={k:row[k] for k in ('bytes','sha256')} for row in data),'unchanged_inputs_and_SDK')
            value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],runtime_fingerprint=FP,
                independent_closed_archive_and_full_reading_still_required=True,A_equivalence_and_B_execution_not_attested_by_gate=True)
    except Exception:value['error']=traceback.format_exc()
    if guard is not None:value['resource_report']=guard.report()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1
if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
