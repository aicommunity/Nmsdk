"""Freeze two explicit technical repeats with652 lineage and new8GiB tickets; no Native."""
import copy
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import traceback
import uuid
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer679-source-01';SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
spec=importlib.util.spec_from_file_location('repeat679_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json');GIB=1024**3
support.need(P['kind']=='axone_P8_fixed_native679_R2_repeat_admission' and P['node']=='AQUA3060' and P['cases']==2 and
    P['Native_allowed'] is P['first_claim_consumption_allowed'] is False and P['reserved_bytes_per_case']==8*GIB and
    P['limits']==dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800),'finite679_two_explicit_repeats')
ctx=support.PeerControl(679,Path(__file__),P,source_files=5)
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/'


def worker():
    value=dict(complete=False,Native_executed=False,compiler_executed=False,first_claim_consumed=False,
               reservations_created=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();sys.path.insert(0,str(SDK))
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        binding=support.load('repeat679_pure_binding',OWN/'p8_native_rewire_repeat.py')
        protected={}
        def exact(path,workspace):
            path=Path(path);support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],workspace),'actual_evidence_matches_Git')
            protected[str(path)]=support.record(path);return support.read(path,8*1024**2)
        refused=C/'p8-peer677-aqua3060-01'
        refusal=exact(refused/'verification.json',RAW+'p8-refusal677/verification.json')
        closed=exact(refused/'owner.json',RAW+'p8-refusal677/owner.json')
        support.need(refusal['complete'] is refusal['reservations_created'] is refusal['first_claim_consumed'] is refusal['Native_executed'] is False and
            'all367_original_and_retained652_members' in refusal['error'] and closed['returncode']==1 and closed['validity']=='valid' and
            closed['all_processes_closed'] is True and closed['descendants_terminated'] is False,'closed677_preallocation_path_scope_refusal')
        refused678=C/'p8-peer678-aqua3060-01'
        refusal678=exact(refused678/'verification.json',RAW+'p8-refusal678/verification.json')
        closed678=exact(refused678/'owner.json',RAW+'p8-refusal678/owner.json')
        support.need(refusal678['complete'] is refusal678['reservations_created'] is refusal678['first_claim_consumed'] is refusal678['Native_executed'] is False and
            'closed_original_preTrain_attachment_failure' in refusal678['error'] and closed678['returncode']==1 and closed678['validity']=='valid' and
            closed678['all_processes_closed'] is True and closed678['descendants_terminated'] is False,'closed678_preallocation_schedule_error_classification_refusal')
        references={};proofs={}
        for stage,receipt,key in [(665,'p8-closed665','attachment665'),(667,'p8-closed667','construction667'),
                                  (675,'p8-numeric675','numerical675'),(676,'p8-longwall676','longwall676')]:
            directory=C/('p8-peer'+str(stage)+'-aqua3060-01')
            proof=exact(directory/'verification.json',RAW+receipt+'/verification.json')
            owner=exact(directory/'owner.json',RAW+receipt+'/owner.json')
            support.need(proof['complete'] is True and support.natural(owner),'positive_closed_required_gate')
            proofs[key]=proof;references[key]=dict(proof=support.ref(directory/'verification.json'),owner=support.ref(directory/'owner.json'))
        support.need(proofs['attachment665']['diagnostic_cases_closed']==2 and
            all(row['gate']['assertion_status']=='passed' and row['attachment']['attached'] is True for row in proofs['attachment665']['diagnostics']),'both_original_schedules_attachment_fixed')
        support.need(proofs['construction667']['all_initial_physical_fingerprints_equal'] is True and proofs['construction667']['reading']['receiver_audits']==31,'cold_rosters_physics_preserved')
        support.need(proofs['numerical675']['numerical_equivalence_for_one_window'] is True and proofs['numerical675']['dense_scalars_compared']==450015 and
            proofs['numerical675']['all_native_frames_and_frozen_physical_images_compared'] is True,'full_first_window_numerical_control')
        runtime_ref=proofs['longwall676']['runtime_manifest'];manifest=support.read(runtime_ref['path'])
        support.need(support.record(runtime_ref['path'])=={k:runtime_ref[k] for k in ('bytes','sha256')} and manifest['runtime_fingerprint']==binding.FP and
            proofs['longwall676']['longwall_candidate_verified'] is True and proofs['longwall676']['declared_native_wall_seconds']==187200,'independently_verified_fixed_longwall_payload')
        verify_runtime(manifest);support.need(source_closure(SDK)==manifest['source_closure'],'unchanged_execution_SDK')
        protected[runtime_ref['path']]=support.record(runtime_ref['path'])
        inventory_path=C/'p8-reader646-context-frozen-01/module-inventory.json'
        inventory=exact(inventory_path,BASE+'interleaved-reader-context-v1/context646.json')
        support.need(len(inventory['records'])==25 and all(support.record(inventory_path.parent/'modules'/name)==row for name,row in inventory['records'].items()),'all_frozen_full_readers_preserved')
        oldroot=D/'Cohorts/p8-original-R2-pair647-aqua3060-02'
        retained=json.loads(ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+'p8-closed652/retained-file-inventory.json'))
        support.need(len(retained)==367,'whole_original652_inventory')
        for row in retained:
            source=Path(row['source']);target=Path(row['copy']);expected={k:row[k] for k in ('bytes','sha256')}
            retained_root=D/'Reviews/p8-original-R2-pair652-closed-01'
            if source.is_relative_to(oldroot):expected_target=retained_root/'primary'/source.relative_to(oldroot)
            elif source.is_relative_to(C/'p8-peer652-aqua3060-01'):
                expected_target=retained_root/'aggregate'/source.relative_to(C/'p8-peer652-aqua3060-01')
            else:raise ValueError('undeclared_original652_source_root')
            support.need(target==expected_target and support.record(source)==support.record(target)==expected,'all367_original_and_retained652_members')
        authority=dict(kind='axone_p8_fixed_payload_runtime_admission',schema_version=1,producer_root=own['root_commit'],
            runtime_fingerprint=binding.FP,runtime_manifest=runtime_ref,evidence=references,scientific_result_attested=False)
        prepared=[]
        for label in ('seq','roundrobin'):
            case='p8s_span25_r02_cyclic_o0_uniform_managed_'+label
            olddir=oldroot/('p8-traincal647-n15-span25-r02-managed-'+label+'-01')
            old_result=exact(olddir/'result.json',RAW+'p8-closed652/'+label+'-result.json')
            old_owner=exact(olddir/'owner.json',RAW+'p8-closed652/'+label+'-owner.json')
            old_native=exact(olddir/'native-gate/process/result.json',RAW+'p8-closed652/'+label+'-native-gate-process-result.json')
            study=exact(olddir/'native-gate/native/P8ScientificTrainCal/study.json',RAW+'p8-closed652/'+label+'-native-gate-native-P8ScientificTrainCal-study.json')
            claim=exact(olddir/'first-native-claim.json',RAW+'p8-closed652/'+label+'-first-native-claim.json')
            support.need(support.natural(old_owner) and old_result['complete'] is old_result['first_claim_consumed'] is old_result['Native_executed'] is True and
                old_native['returncode']==1 and old_native['all_processes_closed'] is True and old_native['descendants_terminated'] is False and
                study['complete'] is False and study['error']==binding.ORIGINALS[label]['error'] and study['training_report']=={} and
                {row['path'] for row in study['artifacts']}=={'case.json','initial-fingerprints.json.zlib'},'closed_original_preTrain_attachment_failure')
            central=D/'PrimaryClaims/P8PrivateTrainCal'/binding.ORIGINALS[label]['key']/'first-native-claim.json'
            support.need(central.read_bytes()==(olddir/'first-native-claim.json').read_bytes(),'original_permanent_claim_retained')
            protected[str(central)]=support.record(central)
            original=C/'p8-peer647-aqua3060-01'/case/'runtime-case.json'
            raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BASE+'actual-TrainCal-inputs-v1/'+case+'-647.json')
            support.need(original.read_bytes()==raw,'exact_original647_input')
            lineage=dict(kind='axone_p8_closed_preTrain_attachment_failure',original_configuration=support.ref(original),
                original_physical_execution_sha256=binding.ORIGINALS[label]['key'],original_claim=support.ref(central),
                original_claim_consumed=True,original_Train_windows=0,original_error=study['error'],automatic_retry_allowed=False,
                original_result=support.ref(olddir/'result.json'),original_owner=support.ref(olddir/'owner.json'),original_native=support.ref(olddir/'native-gate/process/result.json'),
                original_study=support.ref(olddir/'native-gate/native/P8ScientificTrainCal/study.json'))
            candidate=binding.candidate(raw,label,authority,lineage,manifest);key=candidate['planned_physical_execution_sha256']
            newclaim=D/'PrimaryClaims/P8PrivateTrainCal'/key/'first-native-claim.json';support.need(not newclaim.parent.exists(),'new_fixed_payload_identity_unconsumed')
            receiver=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\NativeChecks\common-conditions-full-89d084b1-01\native-gate\native\AxoneReceiverKernel\independent_c25pf\receiver-archive.json')
            support.need(support.record(receiver)==dict(bytes=1074213,sha256='577c04fa3014f970f7c7e23d7aa1e4e64bd6303ab8be85d43b43a5459572b726'),'unchanged_receiver_archive')
            prepared.append(dict(case_id=case,attempt_id=candidate['native_attempt_id'],label=label,raw=raw,lineage=lineage,value=candidate,key=key,claim=newclaim,receiver=receiver))
        for field in ('training_binding','calibration_declaration','source_evaluation_record'):
            support.need(binding.canonical(prepared[0]['value'][field])==binding.canonical(prepared[1]['value'][field]),'identical_pair_scientific_inputs')
        support.need(len({r['key'] for r in prepared})==2,'distinct_schedule_keys')
        pool=DiskCapacity(C/'bound-runtime-control-primary-capacity-v1');support.need(pool.capability['capacity_bytes']==96*GIB,'unchanged_original_capacity')
        support.need(shutil.disk_usage(D).free>=280*GIB,'old_grants_and_new_requests_headroom')
        tickets=pool.reserve_many([dict(attempt_id=r['attempt_id'],case_id=r['case_id'],root_commit=binding.REALM,amount=8*GIB,owner_nonce=uuid.uuid4().hex,purpose='native') for r in prepared])
        value['reservations_created']=True;admissions=[];controls=[]
        for r in prepared:
            ticket=tickets[r['attempt_id']];admitted=pool.admit(ticket,case_id=r['case_id'],root_commit=binding.REALM,storage_id=pool.capability['storage_id'],minimum_bytes=8*GIB)
            actual=binding.promote(r['raw'],r['label'],authority,r['lineage'],manifest,admitted)
            binding.validate(actual,r['raw'],r['label'],authority,r['lineage'],manifest,admitted,claim_exists=False)
            for field in ('training_binding','calibration_declaration','planned_physical_execution_sha256','independent_Test_available_to_training'):
                bad=copy.deepcopy(actual);bad[field]=None
                try:binding.validate(bad,r['raw'],r['label'],authority,r['lineage'],manifest,admitted,claim_exists=False)
                except ValueError:controls.append(r['label']+':'+field)
                else:raise RuntimeError('invalid technical repeat accepted')
            try:binding.validate(actual,r['raw'],r['label'],authority,r['lineage'],manifest,admitted,claim_exists=True)
            except ValueError:controls.append(r['label']+':consumed_claim')
            else:raise RuntimeError('consumed claim accepted')
            out=ctx.out/r['case_id'];out.mkdir();case_ref=support.save(out/'runtime-case.json',actual)
            a=dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],case_id=r['case_id'],attempt_id=r['attempt_id'],label=r['label'],
                schedule=actual['schedule'],execution_node='AQUA3060',physical_execution_sha256=r['key'],first_claim=str(r['claim']),runtime_case=case_ref,
                central_capacity_admission=admitted,capacity_ticket=support.ref(ticket),scientific_runtime_fingerprint=binding.FP,
                execution_SDK_root=binding.SDK_ROOT,receiver_reference=support.ref(r['receiver']),technical_repeat_lineage=r['lineage'],
                generated_config_workspace_path=BASE+'actual-TrainCal-inputs-v1/'+r['case_id']+'-679.json',native_ID=binding.ID,
                native_limits=binding.NATIVE,outer_limits=binding.CHILD,primary_limits=binding.PRIMARY,reader646_inventory=support.ref(inventory_path),
                runtime_authority=authority,first_claim_consumed=False,independent_Test_admitted=False,automatic_retry_allowed=False,
                scientific_dispatch_admitted=False,full_P8_accepted=False)
            admissions.append(support.save(out/'admission.json',a))
        support.need(len(controls)==10 and all(support.record(path)==row for path,row in protected.items()) and all(not r['claim'].parent.exists() for r in prepared),'all_controls_and_protected_claims')
        support.save(ctx.out/'authority.json',authority);support.save(ctx.out/'controls.json',dict(complete=True,faults_rejected=controls,Native_executed=False))
        verify_runtime(manifest)
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],cases=2,reserved_bytes=16*GIB,capacity_increased=False,
            admissions=admissions,controls_rejected=len(controls),retained_original_files_verified=367,
            exact_configs_must_be_Git_published_before_dispatch=True,resource_dispatch_qualification_still_required=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())