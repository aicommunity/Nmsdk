"""Bind ten prespecified local cases to real central tickets, without Native.

Pairs stay on one node. Interrupted805 is retained separately and cannot be
replayed through this admission. Generated actual configs must enter Git before
any dispatcher consumes them; a capacity ticket alone never starts a case.
"""
import importlib.util
import os
from pathlib import Path
import shutil
import sys
import traceback
import uuid

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer597-source-01'


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


support=load('P8_peer597_support',OWN/'p8_peer_control_support.py')
need,read,save,ref,record,natural=(getattr(support,n) for n in ('need','read','save','ref','record','natural'))
MIB,GIB=support.MIB,support.GIB
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/'
REALM='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'
METHODS=('teacher_plastic','teacher_frozen')
SPANS=(25,50,100,200,480)
PLACEMENT={25:'AQUA3060',50:'MINIPC',100:'MINIPC',200:'AQUA3060',480:'MINIPC'}
POLICY=dict(kind='axone_P8_ten_local597_central_admission',schema_version=1,node='AQUA3060',
    initial='hetero',spans_ms=list(SPANS),methods=list(METHODS),receiver_count=1,
    target_policy='same',target_offset=7,schedule='complete_sessions',
    cases=10,placement={str(k):v for k,v in PLACEMENT.items()},capacity_realm_root=REALM,
    reserved_bytes_per_case=8*GIB,maximum_total_reserved_bytes=80*GIB,
    supplemental_capacity_registry=str(C/'p8-local-ten596-capacity-v1'),
    old_capacity_registry=str(C/'bound-runtime-control-primary-capacity-v1'),
    old_capacity_bytes=96*GIB,minimum_global_disk_headroom_bytes=64*GIB,
    old_capacity_capability_and_allocations_must_remain_unchanged=True,
    supplemental_pool_replaces_old_pool=False,
    native_limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=108000),
    case_owner_limits=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=118800),
    primary_limits=dict(maximum_primary_bytes=6*GIB,maximum_log_bytes=64*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.),
    aggregate_parent_memory_bytes=12*GIB,aggregate_parent_maximum_processes=64,
    minimum_available_before_cohort_bytes=16*GIB,minimum_available_during_cohort_bytes=2*GIB,
    cohort_maximum_new_primary_bytes={'AQUA3060':12*GIB,'MINIPC':18*GIB},
    paired_conditions_same_node_required=True,only_new_hetero_first_executions=True,
    interrupted805_reexecution_allowed=False,Native_allowed=False,models_allowed=False,
    compiler_allowed=False,first_claim_consumption_allowed=False,independent_Test_admitted=False,
    scientific_dispatch_admitted=False,full_P8_accepted=False,P7_results_required=False,
    limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800))
ctx=support.PeerControl(597,Path(__file__),POLICY,source_files=5)


def identifier(span,method):return f'p8s_span{span}_r01_same_o7_hetero_{method}_seq'


def interrupted_observation():
    root=D/'NativeChecks/p8-local567-n14-span25-r01-teacher-plastic-01/interrupted-retention594-01'
    proof=read(root/'retention-verification.json')
    need(record(root/'retention-verification.json')==dict(bytes=965,
        sha256='beee4bed0940be312de2ce81cb16912aa4e00a63d1fd4cd70bd64d45b2a29883') and
        proof['transport_complete'] is proof['all_file_hashes_match'] is True and
        proof['verified_files']==464 and proof['verified_bytes']==64148663 and
        proof['models_reexecuted'] is proof['natural_exit_proven'] is proof['first_claim_released'] is False,
        'verified_original_interrupted_retention')
    inventory=read(root/'p8-retention594-source-inventory-01.json')
    need(len(inventory['files'])==464,'original_retained_inventory')
    prefix='p8-peer568-ryzen7-5825u-01/native-gate/native/P8ScientificTrainCal/'
    names={r['name'][len(prefix):] for r in inventory['files'] if r['name'].startswith(prefix)}
    traces=sorted(int(n[5:-10]) for n in names if n.startswith('train') and n.endswith('.json.zlib') and n[5:-10].isdigit())
    missing=[n for n in ('training-report.json.zlib','final-model.json.zlib','summary.json','calibration-report.json.zlib') if n not in names]
    return save(ctx.out/'interrupted-observation.json',dict(original_retention=ref(root/'retention-verification.json'),
        completed_window_observation_ordinals=traces,known_final_files_absent=missing,
        partial_train43_dense_present='train43.csv.qcf' in names,
        dynamic_checkpoint_usable_attested=False,training_completion_attested=False,
        automatic_resume_allowed=False,original_claim_released=False,
        new_ten_case_cohort_substitutes_for_interrupted_case=False))


def worker():
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,
        reservations_created=False,first_claim_consumed=False,interrupted_case_reexecuted=False,
        scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,p=ctx.declaration();interrupted=interrupted_observation()
        previous=C/'p8-peer595-aqua3060-01'
        need(record(previous/'verification.json')==dict(bytes=966,
            sha256='8a9f426a4cd14896df3407b59cee2197bfdd54f0f22134ace356f9fcec88f9cd') and
            record(previous/'owner.json')==dict(bytes=814,
            sha256='f8cf466cbe6a0c6afbddb4d842d581e78d4a6973d830391bc38b085bfc555d62'),
            'original595_closed_capacity_refusal')
        refused=read(previous/'verification.json');closed595=read(previous/'owner.json')
        need(refused['complete'] is refused['reservations_created'] is refused['first_claim_consumed'] is False and
            refused['Native_executed'] is False and closed595['all_processes_closed'] is True and
            closed595['descendants_terminated'] is False and closed595['returncode']==1,
            'no_old595_reservations_or_models_to_repeat')
        # Reuse the actual accepted binder and all original source/authority
        # checks. Importing the old entry does not call its worker or reserve.
        old=C/'p8-admission566-source-01/prepare-first-local-peer566.py'
        path='Scripts/StructTrain/AxoneTimeLearner/Operations/p8-admission566/prepare-first-local-peer566.py'
        need(old.read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],path),'unchanged_accepted566_binder')
        qualified=load('P8_peer597_accepted566',old)
        _,_,parent,context=qualified.declaration();_,_,runtime,_,_,binding=context
        authority=read(parent.OUT/'authority.json');protected={}
        def load_ref(row):
            need(record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'exact_immutable_reference')
            protected[row['path']]=record(row['path']);return read(row['path'],8*MIB)
        local=D/'Reviews/p8-local-cohort565-inputs-01'
        proof=read(local/'verification.json');closed=read(local/'owner.json')
        need(record(local/'verification.json')==dict(bytes=948,
            sha256='e8bb70b17bc5debf4b34987f797a56f3ae5ad2162b2ecc54145d25c041265655') and
            proof['complete'] is True and proof['source_cases']==proof['runtime_candidates']==56 and natural(closed),
            'accepted_prespecified565_cohort')
        inputs=read(local/'input-inventory.json')
        need(inputs['input_bin_commit']==qualified.INPUT_BIN and len(inputs['files'])==122,'original_inputs')
        def input_bytes(name):
            need(name in inputs['files'],'declared_input_only')
            raw=qualified.blob(qualified.INPUT_BIN,name,qualified.helper.CACHE/'Bin')
            need(binding.legacy.source_case.panels.raw_record(raw)==inputs['files'][name],'original_input_bits');return raw
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        manifest=read(runtime.OUT/'runtime.json');verify_runtime(manifest)
        need(manifest['runtime_fingerprint']==FP and source_closure(support.SDK)==manifest['source_closure'],'unchanged_scientific_runtime')
        basis=authority
        while 'previous_runtime_authority' in basis:basis=basis['previous_runtime_authority']
        receiver=basis['receiver_archive'];load_ref(receiver)
        peer=D/'Reviews/p8-minipc-numerical586-reading-01/verification.json'
        need(record(peer)==dict(bytes=1255,sha256='e4df2a758634de79d0e066f322cd4cfd0989d7265958463df34e110202a86504') and
            read(peer)['complete'] is True,'actual586_peer_control_not_all_cases_numeric_attestation')
        prepared=[];keys=set()
        for span in SPANS:
            for method in METHODS:
                case=identifier(span,method);source_path=local/'generated/Bin'/binding.legacy.source_case.BASE/(case+'.json')
                source_ref=ref(source_path);source=load_ref(source_ref)
                source_workspace=binding.legacy.source_case.BASE+case+'.json'
                need(source_path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],source_workspace),'Git_source_case')
                candidate_path=local/'generated/Bin'/binding.BASE/(case+'.json')
                candidate=read(candidate_path);candidate_workspace=binding.BASE+case+'.json'
                need(candidate_path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],candidate_workspace),'Git_candidate')
                binding.validate_candidate(candidate,source,authority,load_ref,input_bytes,source_ref)
                f=candidate['factors'];key=candidate['planned_physical_execution_sha256']
                claim=D/'PrimaryClaims/P8PrivateTrainCal'/key/'first-native-claim.json'
                need(key not in keys and key!=qualified.PHYSICAL and not claim.parent.exists() and
                    f['span_ms']==span and f['receiver_count']==1 and f['initial']=='hetero' and
                    candidate['training_binding']['method']==method and candidate['schedule']=='complete_sessions' and
                    candidate['training_binding']['receiver_targets'][0]['target_sample_id']=='matrix_7' and
                    candidate['wall_time_envelope']['Native_maximum_wall_seconds']==108000,
                    'unique_unstarted_declared_hetero_case')
                keys.add(key);attempt=f'p8-local596-n{15 if PLACEMENT[span]=="AQUA3060" else 8}-span{span}-r01-hetero-{method.replace("_","-")}-01'
                prepared.append(dict(case_id=case,attempt_id=attempt,span_ms=span,method=method,execution_node=PLACEMENT[span],
                    physical_execution_sha256=key,first_claim=str(claim),source=source_ref,candidate=ref(candidate_path),value=candidate))
        old_pool=DiskCapacity(Path(p['old_capacity_registry']))
        old_capability_record=record(old_pool.directory/'capability.json')
        need(old_pool.capability['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and
            old_pool.capability['volume_serial']=='CC129017' and old_pool.capability['disk_root']==str(D) and
            old_pool.capability['capacity_bytes']==p['old_capacity_bytes'],'unchanged_old_central_pool')
        with old_pool.transaction() as db:
            old_quantities=old_pool.quantities(db)
            duplicates=db.execute('SELECT case_id FROM allocations WHERE case_id IN ('+
                ','.join('?' for r in prepared)+')',[r['case_id'] for r in prepared]).fetchall()
            need(not duplicates,'these_ten_cases_have_no_old_pool_allocation')
        need(record(D/'archive.root.json')==dict(bytes=417,
            sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4'),
            'identified_actual_disk_before_new_capacity')
        free=shutil.disk_usage(D).free
        # Deliberately count the ENTIRE old96GiB grant, including committed
        # bytes already reflected by the OS. This conservative bound preserves
        # every existing allocation without reclaiming PID-age or closed data.
        required=p['old_capacity_bytes']+p['maximum_total_reserved_bytes']+p['minimum_global_disk_headroom_bytes']
        need(free>=required,'global_actual_disk_covers_old_and_supplemental_grants_plus_headroom')
        save(ctx.out/'supplemental-budget-authority.json',dict(complete=True,
            old_registry=str(old_pool.directory),old_capability=old_pool.capability,old_capability_record=old_capability_record,
            old_quantities=old_quantities,actual_disk_free_bytes=free,required_conservative_free_bytes=required,
            supplemental_registry=p['supplemental_capacity_registry'],supplemental_bytes=80*GIB,
            old_registry_replaced=False,old_allocations_released=False,new_cases_disjoint_from_old_allocations=True,
            capacity_increase_is_explicit=True,previous595_refusal=ref(previous/'verification.json')))
        pool=DiskCapacity.create(Path(p['supplemental_capacity_registry']),D,
            old_pool.capability['storage_id'],old_pool.capability['volume_serial'],80*GIB)
        state['supplemental_capacity_created']=True
        with pool.transaction() as db:quantities=pool.quantities(db)
        need(quantities['capacity_bytes']-quantities['committed_bytes']-quantities['reserved_bytes']>=80*GIB,'space_for_all_ten')
        save(ctx.out/'preflight.json',dict(quantities=quantities,cases=[{k:v for k,v in r.items() if k!='value'} for r in prepared],
            requested_bytes=80*GIB,interrupted_observation=interrupted))
        paths=pool.reserve_many([dict(attempt_id=r['attempt_id'],case_id=r['case_id'],root_commit=REALM,
            amount=8*GIB,owner_nonce=uuid.uuid4().hex,purpose='native') for r in prepared])
        state['reservations_created']=True;results=[]
        for r in prepared:
            ticket=paths[r['attempt_id']]
            admission=pool.admit(ticket,case_id=r['case_id'],root_commit=REALM,storage_id=pool.capability['storage_id'],minimum_bytes=8*GIB)
            actual=binding.promote(r['value'],admission,attempt_id=r['attempt_id'],case_id=r['case_id'],minimum_bytes=8*GIB)
            need(actual['planned_physical_execution_sha256']==r['physical_execution_sha256'],'promotion_preserves_physics')
            directory=ctx.out/r['case_id'];directory.mkdir(exist_ok=False)
            actual_ref=save(directory/'runtime-case.json',actual)
            output=dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
                **{k:v for k,v in r.items() if k!='value'},scientific_runtime_fingerprint=FP,native_ID=ID,
                execution_SDK_root=support.SDK_ROOT,runtime_case=actual_ref,receiver_reference=receiver,
                capacity_ticket=ref(ticket),central_capacity_admission=admission,
                generated_config_workspace_path=BASE+'actual-TrainCal-inputs-v1/'+r['case_id']+'-596.json',
                native_limits=p['native_limits'],outer_limits=p['case_owner_limits'],primary_limits=p['primary_limits'],
                scientific_dispatch_admitted=False,first_claim_consumed=False,independent_Test_admitted=False,
                actual_node_aggregate_memory_job_and_watchdog_and_runtime_still_required=True,
                peer_control=ref(peer) if r['execution_node']=='MINIPC' else None,
                generated_configs_must_be_Git_published_before_dispatch=True,automatic_retry_allowed=False,full_P8_accepted=False)
            results.append(save(directory/'admission.json',output))
        need(all(record(path)==value for path,value in protected.items()) and
            all(not Path(r['first_claim']).parent.exists() for r in prepared),'inputs_and_unconsumed_claims_unchanged')
        verify_runtime(manifest)
        need(record(old_pool.directory/'capability.json')==old_capability_record,'old_capability_preserved')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],admissions=results,
            cases=10,reserved_bytes=80*GIB,placement_counts={'AQUA3060':4,'MINIPC':6},
            generated_actual_cases=10,paired_conditions_same_node=True,interrupted_observation=interrupted)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(ctx.out/'verification.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
