"""Admit the two original R2 cases atomically, without consuming first claims."""
import importlib.util
from pathlib import Path
import shutil
import sys
import traceback
import uuid
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer647-source-01')
spec=importlib.util.spec_from_file_location('paired647_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_original_R2_pair647_admission' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['new_physical_claims_allowed'] is False and P['reserved_bytes_per_case']==8*1024**3 and
    P['cases']==2 and P['limits']==dict(memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=1800),'finite_pair_admission')
ctx=support.PeerControl(647,Path(__file__),P,source_files=5)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIB=1024**3
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/'
REALM='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'


def need(value,reason):support.need(value,'paired647_'+reason)


def worker():
    value=dict(complete=False,finished=False,Native_executed=False,models_executed=False,reservations_created=False,
        first_physical_claim_consumed=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration()
        entry=support.C/'p8-bind521-source-01/prepare-longwall-candidates521.py'
        need(entry.read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-bind521/prepare-longwall-candidates521.py'),'unchanged_qualified521_binder')
        parent=support.load('paired647_original521',entry)
        _,_,runtime,_,retained,binding=parent.declaration()
        proof=support.read(parent.OUT/'verification.json')
        need(support.record(parent.OUT/'verification.json')==dict(bytes=1211,sha256='a6510cc31525483133196123c4c2b32773fee00ec45f6d5a504c4890134bf0de') and
            proof['complete'] is True and proof['new_TrainCal_conditions']==6 and proof['cases']==7 and
            support.natural(support.read(parent.OUT/'owner.json')),'accepted_original_seven_cases')
        context=support.C/'p8-reader646-context-frozen-01';qualification=support.C/'p8-peer646-aqua3060-01'
        need(support.record(qualification/'verification.json')==P['reader646_proof'] and
            support.record(qualification/'owner.json')==P['reader646_owner'] and
            support.read(qualification/'verification.json')['complete'] is True and support.natural(support.read(qualification/'owner.json')),
            'actual_closed_full_reader646')
        inventory=context/'module-inventory.json'
        need(inventory.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BASE+'interleaved-reader-context-v1/context646.json') and
            support.record(inventory)==dict(bytes=10009,sha256='3d55af344f264feb1d2f8d0eb3ec6543f7f443941c36f3b80ea29dc509ef91a6'),
            'exact_Git_frozen_reader_inventory')
        for name,record in support.read(inventory)['records'].items():need(support.record(context/'modules'/name)==record,'all25_reader_bytes_before_admission')
        protected={}
        def load_ref(row):
            record={k:row[k] for k in ('bytes','sha256')};need(support.record(row['path'])==record,'actual_reference_bytes')
            protected[row['path']]=record;return support.read(row['path'],8*1024**2)
        inputs=support.read(D/'Reviews/p8-private-cases488-01/input-inventory.json')
        def input_bytes(name):
            need(name in inputs,'original_input_scope');path=retained.OLD_INPUTS/name
            need(support.record(path)==inputs[name],'all_original_historical_input_bits');protected[str(path)]=inputs[name]
            return path.read_bytes()
        authority=support.read(parent.OUT/'authority.json');saved=support.read(parent.OUT/'context.json');prepared=[]
        for label,schedule in [('seq','complete_sessions'),('roundrobin','safe_step_round_robin')]:
            case='p8s_span25_r02_cyclic_o0_uniform_managed_'+label
            rows=[r for r in saved['sources'] if Path(r['path']).name==case+'.json'];need(len(rows)==1,'one_original_prespecified_source')
            source_ref=rows[0];source=load_ref(source_ref)
            need(Path(source_ref['path']).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BASE+'private-scientific-source-v1/'+case+'.json'),
                'exact_Git_original_source_case')
            candidate=binding.candidate(source,authority,load_ref,input_bytes,source_ref)
            candidate_path=parent.OUT/'generated/Bin'/binding.BASE/(case+'.json')
            need(support.read(candidate_path)==candidate and candidate_path.read_bytes()==
                ctx.blob(ctx.receiver/'Bin',own['bin_commit'],binding.BASE+case+'.json'),'exact_original521_candidate')
            binding.validate_candidate(candidate,source,authority,load_ref,input_bytes,source_ref)
            key=candidate['planned_physical_execution_sha256'];claim=D/'PrimaryClaims/P8PrivateTrainCal'/key/'first-native-claim.json'
            factors=candidate['factors'];targets=candidate['training_binding']['receiver_targets']
            need(candidate['id']==case and candidate['schedule']==schedule and factors['receiver_count']==2 and factors['span_ms']==25 and
                factors['initial']=='uniform' and candidate['training_binding']['method']=='managed' and
                [r['target_sample_id'] for r in targets]==['matrix_0','matrix_1'] and key==source['planned_physical_execution_sha256'] and
                candidate['new_TrainCal_execution_allowed'] is True and candidate['existing_Train_requires_retained_continuation'] is False and
                candidate['wall_time_envelope']['Native_maximum_wall_seconds']==187200 and
                candidate['wall_time_envelope']['outer_maximum_wall_seconds']==198000 and not claim.parent.exists(),'unchanged_unstarted_original_R2_condition')
            attempt='p8-traincal647-n15-span25-r02-managed-'+label+'-01'
            prepared.append(dict(case_id=case,attempt_id=attempt,label=label,schedule=schedule,execution_node='AQUA3060',
                physical_execution_sha256=key,first_claim=str(claim),source=source_ref,candidate=support.ref(candidate_path),value=candidate))
        a,b=[r['value'] for r in prepared]
        need(a['training_binding']==b['training_binding'] and a['calibration_declaration']==b['calibration_declaration'] and
            a['source_evaluation_record']==b['source_evaluation_record'] and
            prepared[0]['physical_execution_sha256']!=prepared[1]['physical_execution_sha256'],'paired_inputs_physics_Cal_Test_differ_only_in_schedule')
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        manifest=support.read(runtime.OUT/'runtime.json');verify_runtime(manifest)
        need(manifest['runtime_fingerprint']==FP and source_closure(support.SDK)==manifest['source_closure'],'unchanged_scientific_c1_runtime')
        basis=authority
        while 'previous_runtime_authority' in basis:basis=basis['previous_runtime_authority']
        receiver=basis['receiver_archive'];load_ref(receiver)
        need(support.record(D/'archive.root.json')==dict(bytes=417,sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4'),
            'identified_actual_primary_archive_before_reservation')
        pool=DiskCapacity(support.C/'bound-runtime-control-primary-capacity-v1')
        need(pool.capability['capacity_bytes']==96*GIB and pool.capability['disk_root']==str(D) and
            pool.capability['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154','same_original96GiB_pool')
        with pool.transaction() as db:
            quantities=pool.quantities(db)
            existing=db.execute('SELECT case_id FROM allocations WHERE case_id IN (?,?)',[r['case_id'] for r in prepared]).fetchall()
        need(not existing and quantities['capacity_bytes']-quantities['committed_bytes']-quantities['reserved_bytes']>=16*GIB,
            'no_existing_pair_tickets_and_free_original_capacity')
        free=shutil.disk_usage(D).free
        need(free>=(96+80+24+64)*GIB,'all_existing_grants_and_headroom_preserved')
        support.save(ctx.out/'preflight.json',dict(complete=True,original_quantities=quantities,requested_bytes=16*GIB,
            actual_disk_free_bytes=free,capacity_increased=False,first_claims_absent=True,paired_frozen_reader=support.ref(inventory)))
        tickets=pool.reserve_many([dict(attempt_id=r['attempt_id'],case_id=r['case_id'],root_commit=REALM,
            amount=8*GIB,owner_nonce=uuid.uuid4().hex,purpose='native') for r in prepared])
        value['reservations_created']=True;results=[]
        for r in prepared:
            ticket=tickets[r['attempt_id']]
            admission=pool.admit(ticket,case_id=r['case_id'],root_commit=REALM,storage_id=pool.capability['storage_id'],minimum_bytes=8*GIB)
            actual=binding.promote(r['value'],admission,attempt_id=r['attempt_id'],case_id=r['case_id'],minimum_bytes=8*GIB)
            need(actual['planned_physical_execution_sha256']==r['physical_execution_sha256'],'actual_promotion_preserves_physical_key')
            output=ctx.out/r['case_id'];output.mkdir(exist_ok=False)
            actual_ref=support.save(output/'runtime-case.json',actual)
            result=dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
                **{k:v for k,v in r.items() if k!='value'},runtime_case=actual_ref,central_capacity_admission=admission,
                scientific_runtime_fingerprint=FP,execution_SDK_root=support.SDK_ROOT,receiver_reference=receiver,
                generated_config_workspace_path=BASE+'actual-TrainCal-inputs-v1/'+r['case_id']+'-647.json',
                native_ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration',
                native_limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=187200),
                outer_limits=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=198000),
                primary_limits=dict(maximum_primary_bytes=6*GIB,maximum_log_bytes=64*1024**2,minimum_free_bytes=64*GIB,guard_poll_seconds=1.),
                reader646_inventory=support.ref(inventory),scientific_dispatch_admitted=False,first_claim_consumed=False,
                actual_aggregate_resources_runtime_and_Git_config_publication_still_required=True,
                independent_Test_admitted=False,automatic_retry_allowed=False,full_P8_accepted=False)
            results.append(support.save(output/'admission.json',result))
        need(all(support.record(path)==record for path,record in protected.items()) and
            all(not Path(r['first_claim']).parent.exists() for r in prepared),'all_inputs_and_unconsumed_claims_unchanged')
        verify_runtime(manifest)
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],admissions=results,
            reserved_bytes=16*GIB,cases=2,capacity_increased=False,original_source521_reused=True,
            configs_must_be_Git_published_before_dispatch=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value);return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
