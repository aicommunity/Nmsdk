"""One fixed-header numerical window from original525 inputs; never retry consumed claim."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer672-source-01';SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
spec=importlib.util.spec_from_file_location('run672_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json');GIB,MIB=1024**3,1024**2
support.need(P['kind']=='axone_P8_fixed_header672_first_window_control' and P['node']=='AQUA3060' and
    P['Native_allowed'] is True and P['Train_allowed'] is P['Cal_allowed'] is P['automatic_retry_allowed'] is False and
    P['limits']==dict(memory_bytes=4*GIB,maximum_processes=16,maximum_wall_seconds=5400),'finite672_first_window_only')
ctx=support.PeerControl(672,Path(__file__),P,source_files=5)
OUT=D/'Reviews/p8-fixed-numeric672-n15-span25-r01-01'
ADMIT=D/'Reviews/p8-fixed-header671-numerical-admission-01'
CONFIG='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/fixed-header-numerical-control-v1/n15-span25-r01-inputs.json'
CONFIG_RECORD=dict(bytes=7400,sha256='11beefe2f2e1f2a123f73c9c7fae6a7dad67804b9008cdd4a102052107ae0761')
FP='19fa69a30096b99af663f8c686b3c3a08418d44a0cf294468e25bc784c35d1f0'
KEY='ec01490ea36026e1a00bdf6ce80ecf39bbf1d01244e651248b4e6d2ab9baa1eb'
ID='AxoneP8PeerNumericalControl.ImportsAcceptedFrozenModelAndCapturesFirstTargetWithoutTraining'


def basis(own,claim_absent=True):
    for name in ('verification.json','owner.json','admission.json','numeric-control-inputs.json'):
        path=(C/'p8-peer671-aqua3060-01'/name) if name in ('verification.json','owner.json') else ADMIT/name
        support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
            'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-admission671/'+name),'exact671_'+name)
    proof=support.read(C/'p8-peer671-aqua3060-01/verification.json')
    support.need(proof['complete'] is True and support.natural(support.read(C/'p8-peer671-aqua3060-01/owner.json')) and
        proof['physical_execution_sha256']==KEY,'closed671_original_admission')
    raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],CONFIG)
    support.need(len(raw)==CONFIG_RECORD['bytes'] and hashlib.sha256(raw).hexdigest()==CONFIG_RECORD['sha256'] and
        raw==(ADMIT/'numeric-control-inputs.json').read_bytes(),'published_exact_configuration')
    config=json.loads(raw);admitted=support.read(ADMIT/'admission.json')
    support.need(config['runtime_fingerprint']==FP and config['native_ID']==ID and config['expected_windows']==1 and
        config['expected_samples']==30001 and config['expected_dense_scalars']==450015 and
        config['execution_node']=='AQUA3060' and config['native_limits']==dict(memory_bytes=2*GIB,maximum_processes=8,maximum_wall_seconds=3600) and
        config['outer_limits']==P['limits'] and config['reserved_bytes']==GIB and
        all(config[k] is False for k in ('original_Train_or_Cal_reexecution','threshold_selection','whole_scientific_Test_replay','automatic_native_retry_allowed')),'exact_first_window_scope')
    manifest=support.read(config['control_runtime_manifest']['path'])
    support.need(support.record(config['control_runtime_manifest']['path'])=={k:config['control_runtime_manifest'][k] for k in ('bytes','sha256')},'exact670_runtime')
    data=config['original_inputs'];support.need(len(data)==5 and data==support.read(D/'NativeChecks/p8-evaluation525-span25-r01-seq-01/gate-specification.json')['data_inputs'],'original525_full_packet')
    for row in data:support.need(support.record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'actual_original_input')
    for field in ('accepted_reading','accepted_proof','window'):
        row=config['baseline'][field];support.need(support.record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'accepted526_'+field)
    physical=config['physical_definition']
    support.need(physical==dict(kind='axone_fixed_header_M4_first_target_numerical_control',schema_version=1,execution_node='AQUA3060',
        native_ID=ID,phase='IndependentTest',ordinal=0,M=4,frequency_hz=20000,samples=30001,
        executable_sha256=manifest['executable']['sha256'],INI_sha256=manifest['app_ini']['sha256'],
        library_sha256=sorted(row['sha256'] for row in manifest['resolved_libraries']),
        input_bytes=[{k:row[k] for k in ('name','bytes','sha256')} for row in data]) and
        hashlib.sha256(json.dumps(physical,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()==KEY==config['physical_execution_sha256'],'recomputed_physical_identity')
    claim=D/'PrimaryClaims/P8FixedHeaderNumericalControl'/KEY/'first-native-claim.json'
    support.need(str(claim)==config['first_claim']==admitted['first_claim'],'exact_claim_path')
    if claim_absent:support.need(not claim.parent.exists(),'claim_never_consumed')
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    pool=DiskCapacity(C/'bound-runtime-control-primary-capacity-v1');ticket=proof['capacity_ticket']['path']
    support.need(support.record(ticket)=={k:proof['capacity_ticket'][k] for k in ('bytes','sha256')},'same671_capacity_ticket')
    current=pool.admit(ticket,case_id=config['case_id'],root_commit=config['source_commit'],storage_id=pool.capability['storage_id'],minimum_bytes=GIB)
    support.need(current['ticket']==admitted['capacity_admission']['ticket'] and current['ticket_record']==admitted['capacity_admission']['ticket_record'],'unchanged_admitted_ticket')
    return config,admitted,manifest,claim


def worker():
    state=dict(complete=False,Native_executed=False,first_claim_consumed=False,Train_executed=False,Cal_executed=False,
               numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
    guard=None
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification,audit_junit
        from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import OutputBudgetGuard
        from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
        resources=support.load('run672_resources',OWN/'p8_local_cohort_dispatch.py').resources
        config,admitted,manifest,claim=basis(own);verify_runtime(manifest)
        support.need(source_closure(SDK)==manifest['source_closure'] and manifest['runtime_fingerprint']==FP,'exact_runtime_and_SDK')
        inputs=OUT/'inputs';inputs.mkdir();data=[]
        for row in config['original_inputs']:
            target=inputs/Path(row['path']).name;shutil.copyfile(row['path'],target)
            support.need(support.record(target)=={k:row[k] for k in ('bytes','sha256')},'private_input_copy');data.append(dict(name=row['name'],**support.ref(target)))
        guard=OutputBudgetGuard(OUT,OUT/'resource-cancel.json',dict(maximum_wall_seconds=3600,maximum_memory_bytes=2*GIB,
            maximum_primary_bytes=512*MIB,maximum_log_bytes=64*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.))
        def monitor(sample):
            before=guard.samples;guard(sample)
            if before!=guard.samples and guard.first_stop is None:
                memory=resources()
                if memory['available_physical_bytes']<2*GIB:guard._stop('minimum_available_physical_memory',memory,sample)
        with exclusive_dispatch(C/'fixed-header-numerical672-worker.lock'):
            support.need(resources()['available_physical_bytes']>=8*GIB and shutil.disk_usage(D).free>=265*GIB,'actual_RAM_and_old_grants_headroom')
            support.save(OUT/'preflight.json',dict(resources=resources(),output=guard.preflight()))
            basis(own);verify_runtime(manifest)
            specification=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=config['control_runtime_manifest']['path'],
                source_root=str(SDK),expected_test_ids=[ID],maximum_wall_seconds=3600,asan_options='',cooperative_runtime_capture=True,
                process_limits=dict(memory_bytes=2*GIB,maximum_processes=8),worker_lock=str(OUT/'native-worker.lock'),artifact_directories={},data_inputs=data)
            support.need(supported_specification(specification),'supported_exact_control_gate');support.save(OUT/'gate-specification.json',specification)
            first=dict(kind='axone_P8_fixed_header_numerical_first_claim',schema_version=1,physical_execution_sha256=KEY,
                producer_root=own['root_commit'],producer_bin=own['bin_commit'],runtime_fingerprint=FP,
                physical_definition=config['physical_definition'],configuration=CONFIG_RECORD,capacity_admission=admitted['capacity_admission'],
                private_inputs=data,automatic_native_retry_allowed=False,Train_allowed=False,Cal_allowed=False,whole_Test_replay_allowed=False)
            claim.parent.mkdir(parents=True,exist_ok=False);support.save(claim,first);shutil.copyfile(claim,OUT/'first-native-claim.json')
            state.update(first_claim_consumed=True,first_claim=support.ref(claim),capacity_admission=admitted['capacity_admission'])
            state['Native_executed']=True
            gate=run_native_gate(OUT/'gate-specification.json',OUT/'native-gate',monitor=monitor,cancel_file=guard.cancel)
            closed=support.read(OUT/'native-gate/process/result.json');state.update(gate=gate,native_process=closed)
            support.need(support.natural(closed) and gate['assertion_status']=='passed' and gate['validity']=='valid' and
                closed['cooperative_capture']=='completed' and closed['runtime_provenance']=='loaded_files_captured' and
                audit_junit(OUT/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],'closed_captured_control_body')
            support.need(support.record(claim)==support.record(OUT/'first-native-claim.json'),'immutable_consumed_claim')
            basis(own,claim_absent=False);verify_runtime(manifest)
            support.need(source_closure(SDK)==manifest['source_closure'] and all(support.record(row['path'])=={k:row[k] for k in ('bytes','sha256')} for row in data),'unchanged_inputs_and_SDK')
            state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],runtime_fingerprint=FP,
                         independent_full_numerical_comparison_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    if guard is not None:state['resource_report']=guard.report()
    state['finished']=True;support.save(ctx.out/'verification.json',state)
    if OUT.is_dir():support.save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())