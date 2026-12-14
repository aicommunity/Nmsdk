"""Reserve one frozen span480 Evaluation output; never consume a Native claim."""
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
OWN=C/'p8-peer705-source-01'
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('admit705_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
GIB=1024**3
support.need(P['kind']=='axone_P8_saved_span480_output_admission' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['models_allowed'] is P['first_claim_consumption_allowed'] is False and
    P['new_reservations_allowed'] is True and P['maximum_new_reserved_bytes']==8*GIB,'one_output_ticket_only')
ctx=support.PeerControl(705,Path(__file__),P,source_files=4)
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-phase704/'
CASE='p8eval_span480_r01_same_o7_uniform_managed_seq'
ATTEMPT='p8-evaluation705-n15-span480-r01-seq-01'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'


def worker():
    state=dict(complete=False,models_executed=False,Native_executed=False,first_claim_consumed=False,
        reservations_created=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();previous=C/'p8-peer704-aqua3060-01'
        for name in ('verification.json','owner.json'):
            support.need((previous/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+name),
                'exact_Git_pinned_closed704')
        accepted=support.read(previous/'verification.json')
        support.need(support.natural(support.read(previous/'owner.json')) and accepted['complete'] is True and
            accepted['Native_executed'] is accepted['models_executed'] is accepted['first_claim_consumed'] is
            accepted['new_reservations_created'] is False and len(accepted['negative_controls_rejected'])==7 and
            all(r['exact_original611_packet'] is True for r in accepted['legacy_regression']),
            'actual_metadata_only_qualified704')
        summary=accepted['prepared'];primary=Path(summary['original_primary'])
        support.need(summary['span_ms']==480 and summary['expected_windows']==266 and summary['expected_fresh_imports']==2,
            'complete480_phase_declaration')
        packet=summary['packet'];packet_path=Path(packet['path'])
        support.need(support.record(packet_path)=={k:packet[k] for k in ('bytes','sha256')} and
            packet_path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/postcal-evaluation-preparation-v1/span480-phase704.jsonl'),
            'exact_published480_packet')
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        manifest=support.read(D/'Reviews/p8-longwall-runtime519-01/runtime.json');verify_runtime(manifest)
        support.need(manifest['runtime_fingerprint']==FP and source_closure(support.SDK)==manifest['source_closure'],
            'same_immutable_c1_runtime')
        inputs=[]
        for name,filename in [('P8_export_manifest','export-manifest.json'),('P8_external_freeze','evaluation-freeze.json'),
            ('P8_frozen_archive','frozen-archive.json.zlib'),('P8_calibration_report','frozen-calibration-report.json.zlib')]:
            row=summary['frozen_inputs'][filename]
            support.need(support.record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'same_accepted_frozen_input')
            inputs.append(dict(name=name,**row))
        inputs.append(dict(name='P8_evaluation_phase_packet',**packet))
        export=support.read(summary['frozen_inputs']['export-manifest.json']['path'])
        freeze=support.read(summary['frozen_inputs']['evaluation-freeze.json']['path'])
        support.need(digest(export)==freeze['export_manifest_sha256'],'exact_frozen_export_identity')
        condition=support.read(primary/'inputs/runtime-case.json');key=condition['planned_physical_execution_sha256']
        support.need(condition['id']=='p8s_span480_r01_same_o7_uniform_managed_seq' and
            condition['source_evaluation_record']==freeze['source_evaluation_record'],'same480_original_condition')
        physical=digest(dict(kind='axone_p8_post_Cal_Evaluation_physical_case',schema_version=1,
            Train_physical_sha256=key,Cal_physical_sha256=key,fingerprints=export['fingerprints'],
            source_evaluation_record=condition['source_evaluation_record'],
            evaluation_policy='all_IndependentTest_HistoricalReadout_ColdTargetReplay_v1'))
        claim=D/'PrimaryClaims/P8PostCalEvaluation'/physical/'first-native-claim.json'
        support.need(not claim.parent.exists(),'unconsumed_original480_frozen_physical_claim')
        support.need(support.record(D/'archive.root.json')==dict(bytes=417,
            sha256='0a116b89ea17f8a716f306960a3f6eb8f2945cb3a4a5281dca43c5caa731f7b4'),'identified_archive_disk')
        grants=[];accounted=0
        for path in sorted(C.glob('*/capability.json')):
            cap=support.read(path)
            if cap.get('kind')!='axone_main_disk_capability' or cap.get('disk_root')!=str(D):continue
            support.need(cap['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and cap['volume_serial']=='CC129017',
                'same_identified_existing_pool')
            pool=DiskCapacity(path.parent)
            with pool.transaction() as db:
                quantities=pool.quantities(db)
                duplicates=db.execute('SELECT attempt_id FROM allocations WHERE case_id=? OR attempt_id=?',(CASE,ATTEMPT)).fetchall()
            support.need(not duplicates,'no_previous480_Evaluation_allocation')
            accounted+=quantities['reserved_bytes']+quantities['committed_bytes']
            grants.append(dict(capability=support.ref(path),quantities=quantities))
        free=shutil.disk_usage(D).free;required=accounted+8*GIB+64*GIB
        support.save(ctx.out/'global-capacity-preflight.json',dict(existing_grants=grants,
            existing_reserved_and_committed_bytes=accounted,actual_free_bytes=free,required_free_bytes=required,
            new_grant_bytes=8*GIB,headroom_bytes=64*GIB,all_previous_allocations_preserved=True,
            unallocated_quota_is_not_OS_reservation=True,committed_bytes_conservatively_counted_against_free_space=True))
        support.need(grants and free>=required,'global_disk_covers_all_allocations_new8_and_headroom')
        pool=DiskCapacity.create(C/'p8-frozen-evaluation705-capacity-v1',D,
            '7d37d9df-beda-4bdd-9cc2-7068e364f154','CC129017',8*GIB)
        state['capacity_registry_created']=True;realm='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
        ticket=pool.reserve_many([dict(attempt_id=ATTEMPT,case_id=CASE,root_commit=realm,
            amount=8*GIB,owner_nonce=uuid.uuid4().hex,purpose='native')])[ATTEMPT]
        state['reservations_created']=True
        admission=pool.admit(ticket,case_id=CASE,root_commit=realm,storage_id=pool.capability['storage_id'],minimum_bytes=8*GIB)
        row=dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],case_id=CASE,
            original_case_id=condition['id'],span_ms=480,execution_node='AQUA3060',attempt_id=ATTEMPT,
            physical_execution_sha256=physical,parent_TrainCal_physical_sha256=key,first_claim=str(claim),
            accepted_parent_scope=summary['scope'],accepted_TrainCal_reading=summary,
            source_evaluation_record=condition['source_evaluation_record'],data_inputs=inputs,
            scientific_runtime_fingerprint=FP,native_ID='AxoneP8ScientificEvaluation.ImportsFrozenModelAndCapturesDeclaredPhases',
            expected_windows=266,expected_fresh_imports=2,capacity_ticket=support.ref(ticket),central_capacity_admission=admission,
            native_limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=159600),
            owner_limits=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=170400),
            primary_limits=dict(maximum_primary_bytes=6*GIB,maximum_log_bytes=64*1024**2,minimum_free_bytes=64*GIB,guard_poll_seconds=1.),
            Train_allowed=False,Cal_allowed=False,automatic_native_retry_allowed=False,first_claim_consumed=False,
            scientific_dispatch_admitted=False,full_P8_accepted=False,
            generated_config_workspace_path='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/actual-frozen-evaluation-v1/'+CASE+'-705.json')
        support.save(ctx.out/'admission.json',row)
        support.need(not claim.parent.exists() and all(support.record(r['capability']['path'])==
            {k:r['capability'][k] for k in ('bytes','sha256')} for r in grants),'old_grants_and_first_claim_unchanged')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            admission=support.ref(ctx.out/'admission.json'),physical_execution_sha256=physical,reserved_bytes=8*GIB)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;support.save(ctx.out/'verification.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
