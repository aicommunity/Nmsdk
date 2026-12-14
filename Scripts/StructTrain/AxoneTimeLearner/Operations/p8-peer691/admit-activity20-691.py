"""Admit original activity20 configurations; no model, Native or first claim."""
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
OWN=C/'p8-peer691-source-01'
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('activity691_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_activity20_central_admission' and P['Native_allowed'] is
    P['first_claim_consumption_allowed'] is False and P['cases']==20 and P['reserved_bytes_per_case']==8*1024**3,
    'explicit_preparation_only_admission')
ctx=support.PeerControl(691,Path(__file__),P,source_files=6)
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/'
GIB=1024**3
PLACE={25:'AQUA3060',50:'MINIPC',100:'MINIPC',200:'AQUA3060',480:'MINIPC'}


def worker():
    state=dict(complete=False,Native_executed=False,first_claim_consumed=False,
        reservations_created=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration()
        for name in ('verification.json','owner.json'):
            path=C/'p8-peer690-aqua3060-01'/name
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-activity690-refusal/'+name),'exact_closed690_refusal')
        previous=support.read(C/'p8-peer690-aqua3060-01/verification.json')
        owner690=support.read(C/'p8-peer690-aqua3060-01/owner.json')
        support.need(previous['reservations_created'] is previous['Native_executed'] is previous['first_claim_consumed'] is False and
            owner690['returncode']==1 and owner690['all_processes_closed'] is True and owner690['descendants_terminated'] is False,
            'no690_reservations_or_models_to_repeat')
        import p8_activity_semantics as science
        def raw(path):return ctx.blob(ctx.receiver/'Bin',own['bin_commit'],path)
        queue=json.loads(raw(BASE+'operations-v1/activity20-queue-v1.json'))
        science.validate_queue(queue,raw)
        # Reuse the already qualified authority/binder in its immutable scope.
        # Importing its entry does not call its worker or reserve another ticket.
        original=C/'p8-admission566-source-01/prepare-first-local-peer566.py'
        path='Scripts/StructTrain/AxoneTimeLearner/Operations/p8-admission566/prepare-first-local-peer566.py'
        support.need(original.read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],path),'exact_original566_binder')
        qualified=support.load('activity691_original566',original)
        _,_,parent,context=qualified.declaration();_,_,runtime,_,_,binding=context
        authority=support.read(parent.OUT/'authority.json');protected={}
        def load_ref(row):
            support.need(support.record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'exact_bound_reference')
            protected[row['path']]=support.record(row['path']);return support.read(row['path'],8*1024**2)
        local=D/'Reviews/p8-local-cohort565-inputs-01'
        support.need(support.record(local/'verification.json')==dict(bytes=948,
            sha256='e8bb70b17bc5debf4b34987f797a56f3ae5ad2162b2ecc54145d25c041265655') and
            support.read(local/'verification.json')['complete'] is True and
            support.natural(support.read(local/'owner.json')),'accepted_original565')
        inputs=support.read(local/'input-inventory.json')
        support.need(inputs['input_bin_commit']==qualified.INPUT_BIN and len(inputs['files'])==122,'original122_inputs')
        def input_bytes(name):
            support.need(name in inputs['files'],'declared_original_input')
            value=qualified.blob(qualified.INPUT_BIN,name,qualified.helper.CACHE/'Bin')
            support.need(binding.legacy.source_case.panels.raw_record(value)==inputs['files'][name],'original_input_bits')
            return value
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        manifest=support.read(runtime.OUT/'runtime.json');verify_runtime(manifest)
        support.need(manifest['runtime_fingerprint']=='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c',
                     'same_c1_runtime')
        support.need(source_closure(support.SDK)==manifest['source_closure'],'unchanged_execution_SDK')
        basis=authority
        while 'previous_runtime_authority' in basis:basis=basis['previous_runtime_authority']
        receiver=basis['receiver_archive'];load_ref(receiver)
        prepared=[];keys=set()
        for row in queue['cases']:
            case=row['case_id'];source_path=local/'generated/Bin'/binding.legacy.source_case.BASE/(case+'.json')
            source_raw=raw(row['source']['workspace_path']);source=science.validate_source(row,source_raw)
            support.need(source_path.read_bytes()==source_raw,'exact_retained565_source')
            candidate_path=local/'generated/Bin'/binding.BASE/(case+'.json')
            support.need(candidate_path.read_bytes()==raw(binding.BASE+case+'.json'),'exact_Git_runtime_candidate')
            candidate=support.read(candidate_path)
            binding.validate_candidate(candidate,source,authority,load_ref,input_bytes,support.ref(source_path))
            key=candidate['planned_physical_execution_sha256'];claim=D/'PrimaryClaims/P8PrivateTrainCal'/key/'first-native-claim.json'
            support.need(key not in keys and not claim.parent.exists(),'distinct_unconsumed_activity_physical_key')
            keys.add(key);span=row['span_ms'];node=PLACE[span]
            attempt=f'p8-activity691-n{15 if node=="AQUA3060" else 8}-span{span}-r01-{row["initial"]}-{row["method"].replace("_","-")}-01'
            prepared.append(dict(case_id=case,attempt_id=attempt,span_ms=span,initial=row['initial'],method=row['method'],
                execution_node=node,physical_execution_sha256=key,first_claim=str(claim),source=support.ref(source_path),
                candidate=support.ref(candidate_path),value=candidate,queue_row=row,source_raw=source_raw))
        support.need(len(prepared)==20,'all20_prepared_before_any_reservation')
        marker=D/'archive.root.json'
        support.need(support.record(marker)==dict(bytes=417,
            sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4'),'identified_archive_disk')
        old_grants=[];total_granted=0;accounted_existing=0
        for path in sorted(C.glob('*/capability.json')):
            cap=support.read(path)
            if cap.get('kind')!='axone_main_disk_capability' or cap.get('disk_root')!=str(D):continue
            support.need(cap['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and cap['volume_serial']=='CC129017',
                         'same_identified_disk_for_existing_grant')
            pool=DiskCapacity(path.parent)
            with pool.transaction() as db:
                quantities=pool.quantities(db)
                duplicates=db.execute('SELECT attempt_id,case_id FROM allocations WHERE case_id IN ('+
                    ','.join('?' for _ in prepared)+')',[r['case_id'] for r in prepared]).fetchall()
            for duplicate in duplicates:
                support.need(path.parent.name=='p8-activity689-fixture-capacity-v1' and
                    duplicate['attempt_id']=='p8-peer689-aqua3060-01' and
                    support.read(C/'p8-peer689-aqua3060-01/verification.json')['actual_preclaim_controlplane_qualified'] is True and
                    support.read(C/'p8-peer689-aqua3060-01/verification.json')['permanent_claim_created'] is False,
                    'no_previous_scientific_allocation_for_activity_case')
            accounted_existing+=quantities['reserved_bytes']+quantities['committed_bytes']
            total_granted+=cap['capacity_bytes'];old_grants.append(dict(capability=support.ref(path),quantities=quantities))
        free=shutil.disk_usage(D).free;required=accounted_existing+160*GIB+64*GIB
        support.save(ctx.out/'global-capacity-preflight.json',dict(existing_grants=old_grants,existing_granted_bytes=total_granted,
                        existing_reserved_and_committed_bytes=accounted_existing,
            unallocated_quota_is_not_OS_reservation=True,all_previous_allocations_preserved=True,
            committed_bytes_conservatively_counted_against_free_space=True,
            future_allocations_require_fresh_disk_preflight=True,
            new_grant_bytes=160*GIB,headroom_bytes=64*GIB,actual_free_bytes=free,required_free_bytes=required))
        support.need(old_grants and free>=required,'free_disk_covers_all_allocations_new160_and_headroom')
        pool=DiskCapacity.create(C/'p8-activity691-capacity-v1',D,'7d37d9df-beda-4bdd-9cc2-7068e364f154','CC129017',160*GIB)
        state['capacity_registry_created']=True
        realm='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
        tickets=pool.reserve_many([dict(attempt_id=r['attempt_id'],case_id=r['case_id'],root_commit=realm,
            amount=8*GIB,owner_nonce=uuid.uuid4().hex,purpose='native') for r in prepared])
        state['reservations_created']=True;results=[]
        for r in prepared:
            ticket=tickets[r['attempt_id']]
            admission=pool.admit(ticket,case_id=r['case_id'],root_commit=realm,
                storage_id=pool.capability['storage_id'],minimum_bytes=8*GIB)
            actual=binding.promote(r['value'],admission,attempt_id=r['attempt_id'],case_id=r['case_id'],minimum_bytes=8*GIB)
            science.validate_runtime_science(r['queue_row'],r['source_raw'],actual)
            support.need(actual['planned_physical_execution_sha256']==r['physical_execution_sha256'],'unchanged_physical_key')
            folder=ctx.out/r['case_id'];folder.mkdir(exist_ok=False)
            actual_ref=support.save(folder/'runtime-case.json',actual)
            value=dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
                **{k:v for k,v in r.items() if k not in ('value','queue_row','source_raw')},
                scientific_runtime_fingerprint=manifest['runtime_fingerprint'],native_ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration',
                runtime_case=actual_ref,receiver_reference=receiver,capacity_ticket=support.ref(ticket),central_capacity_admission=admission,
                generated_config_workspace_path=BASE+'actual-TrainCal-inputs-v1/'+r['case_id']+'-691.json',
                native_limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=108000),
                outer_limits=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=118800),
                first_claim_consumed=False,independent_Test_admitted=False,automatic_retry_allowed=False,
                scientific_dispatch_admitted=False,exact_config_Git_publication_and_live_resources_still_required=True)
            results.append(support.save(folder/'admission.json',value))
        support.need(all(support.record(path)==value for path,value in protected.items()) and
            all(not Path(r['first_claim']).parent.exists() for r in prepared),'unchanged_inputs_and_unconsumed_claims')
        verify_runtime(manifest)
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],cases=20,pairs=10,
            reserved_bytes=160*GIB,admissions=results,placement_counts=dict(AQUA3060=8,MINIPC=12))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;support.save(ctx.out/'verification.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
