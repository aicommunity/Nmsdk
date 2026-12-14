"""Bind exact681 actors/config/claims for later closed archive reading; no execution."""
import importlib.util
import json
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer682-source-01';SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
spec=importlib.util.spec_from_file_location('bind682_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json');GIB=1024**3
support.need(P['kind']=='axone_P8_actual681_execution_binding682' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['new_claims_allowed'] is P['new_reservations_allowed'] is False and P['cases']==2 and
    P['limits']==dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800),'finite682_metadata_binding')
ctx=support.PeerControl(682,Path(__file__),P,source_files=7)
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/'
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/'
PARENT=C/'p8-peer681-aqua3060-01';SOURCE=C/'p8-peer681-source-01'
PRIMARY=D/'Cohorts/p8-rewired-R2-pair679-aqua3060-01'
EXPECTED={
 'parent':dict(pid=4800,creation_filetime='134415045621193636',job='Local\\AxoneWorker-3730be96-539f-48dd-9dc5-ca265af4dba2'),
 'seq_owner':dict(pid=6176,creation_filetime='134415045853141616',job='Local\\AxoneWorker-816628d8-7757-4608-ba37-2232d2d188c5'),
 'seq_native':dict(pid=11552,creation_filetime='134415046279083885',job='Local\\TimeLearner-4e6ed15a-6afd-4b68-be7e-ad01118d032b'),
 'roundrobin_owner':dict(pid=16764,creation_filetime='134415045853872643',job='Local\\AxoneWorker-425656c9-20f1-49c9-8add-e01befe98259'),
 'roundrobin_native':dict(pid=18352,creation_filetime='134415046279648441',job='Local\\TimeLearner-140e670e-b464-4865-9b1d-99c567d05a6c')}


def worker():
    value=dict(complete=False,Native_executed=False,new_claims_created=False,new_reservations_created=False,
               scientific_TrainCal_complete=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();sys.path.insert(0,str(SDK));sys.path.insert(0,str(OWN))
        actors=support.load('bind682_actors',OWN/'p8_server15_cohost_resources.py')
        binding=support.load('bind682_pure',OWN/'p8_native_rewire_repeat.py')
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        protected={}
        def exact(path,workspace):
            path=Path(path);support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],workspace),'exact_actual_Git_bound_metadata')
            protected[str(path)]=support.record(path);return support.read(path,8*1024**2)
        source=exact(SOURCE/'source.json',RAW+'p8-rewired681-startup/source.json')
        protocol=exact(SOURCE/'protocol.json',RAW+'p8-rewired681-startup/protocol.json')
        support.need(source['root_commit']=='34355c89e021243dce78ee024df216490a80b156' and len(source['files'])==13 and
            protocol['stage']==681 and protocol['mode']=='dispatch' and protocol['Native_allowed'] is True,'original681_source_and_finite_dispatch')
        source_records={}
        for row in source['files']:
            path=SOURCE/row['name'];expected={k:row[k] for k in ('bytes','sha256')}
            support.need(support.record(path)==expected,'every_original681_executed_source_byte');protected[str(path)]=expected
            source_records[row['name']]=expected
        aggregate=exact(PARENT/'aggregate-preflight.json',RAW+'p8-rewired681-startup/aggregate-preflight.json')
        parent=actors.actor(PARENT/'owned-job',EXPECTED['parent'],protocol['limits'])
        support.need(parent['identity']==aggregate['current_owned_aggregate']['identity'],'actual_original_aggregate_identity')
        cases=[]
        for label in ('seq','roundrobin'):
            case='p8s_span25_r02_cyclic_o0_uniform_managed_'+label;attempt='p8-traincal679-n15-span25-r02-managed-'+label+'-01'
            primary=PRIMARY/attempt
            a=exact(C/'p8-peer679-aqua3060-01'/case/'admission.json',RAW+'p8-pair679/'+label+'-admission.json')
            raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BASE+'actual-TrainCal-inputs-v1/'+case+'-679.json');configuration=json.loads(raw)
            original=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BASE+'actual-TrainCal-inputs-v1/'+case+'-647.json')
            manifest=exact(primary/'runtime.json',RAW+'p8-rewired681-startup/'+label+'-runtime.json');verify_runtime(manifest)
            support.need(manifest['runtime_fingerprint']==binding.FP and source_closure(SDK)==manifest['source_closure'],'actual_fixed_runtime_and_clean_SDK')
            expected=binding.promote(original,label,a['runtime_authority'],a['technical_repeat_lineage'],manifest,a['central_capacity_admission'])
            support.need(binding.canonical(configuration)==binding.canonical(expected),'unchanged_scientific_configuration')
            first=exact(primary/'first-native-claim.json',RAW+'p8-rewired681-startup/'+label+'-first-native-claim.json')
            claim=Path(a['first_claim']);support.need(support.record(claim)==support.record(primary/'first-native-claim.json'),'same_permanent_claim')
            protected[str(claim)]=support.record(claim)
            support.need(first['kind']=='axone_P8_private_TrainCal_first_physical_claim' and first['schema_version']==2 and
                first['producer_root']==source['root_commit'] and first['producer_bin']==source['bin_commit'] and first['case_id']==case and
                first['attempt_id']==attempt and first['physical_execution_sha256']==a['physical_execution_sha256'] and
                first['runtime_fingerprint']==binding.FP and first['execution_node']=='AQUA3060' and first['automatic_native_retry_allowed'] is False and
                first['technical_repeat_lineage']==a['technical_repeat_lineage'] and first['capacity_admission']==a['central_capacity_admission'],'one_exact_new_physical_execution')
            coordinator=first['original_coordinator'];expected_owner=EXPECTED[label+'_owner']
            support.need(coordinator['identity']['pid']==expected_owner['pid'] and coordinator['identity']['creation_filetime']==expected_owner['creation_filetime'] and
                coordinator['identity']['job_name']==expected_owner['job'] and coordinator['actual_named_Job_membership'] is True,'original_child_kernel_binding')
            owner=actors.actor(primary/'owned-job',expected_owner,binding.CHILD)
            native=actors.actor(primary/'native-gate/process',EXPECTED[label+'_native'],binding.NATIVE)
            specification=exact(primary/'gate-specification.json',RAW+'p8-rewired681-startup/'+label+'-gate-specification.json')
            support.need(specification['expected_test_ids']==[binding.ID] and specification['schema_version']==8 and
                specification['maximum_wall_seconds']==187200 and specification['process_limits']==dict(memory_bytes=6*GIB,maximum_processes=16) and
                specification['cooperative_runtime_capture'] is True and specification['artifact_directories']=={} and
                first['data_inputs']==specification['data_inputs'] and len(specification['data_inputs'])==2,'actual_two_input_scientific_gate')
            for row in specification['data_inputs']:
                path=Path(row['path']);support.need(path.is_relative_to(primary/'inputs') and support.record(path)=={k:row[k] for k in ('bytes','sha256')},'actual_immutable_private_input')
                protected[str(path)]=support.record(path)
                if row['name']=='P8_private_train_cal_case':support.need(path.read_bytes()==raw,'exact_published_input_bytes')
                else:support.need(row['name']=='P8_receiver_reference' and support.record(path)=={k:a['receiver_reference'][k] for k in ('bytes','sha256')},'same_receiver_archive')
            launch=exact(primary/'case-launch.json',RAW+'p8-rewired681-startup/'+label+'-case-launch.json')
            support.need(launch['aggregate_binding']==first['aggregate_cohort_binding']==support.ref(PARENT/'aggregate-preflight.json'),'same_original_parent_binding')
            frozen={}
            for name in ('case-launch.json','first-native-claim.json','gate-specification.json','resource-preflight.json','runtime.json',
                         'owned-job/owned-process.json','owned-job/request.json','owned-job/limits-before-exec.json',
                         'native-gate/process/owned-process.json','native-gate/process/request.json','native-gate/process/limits-before-exec.json'):
                frozen[name]=support.record(primary/name);protected[str(primary/name)]=frozen[name]
            late={name:(primary/'native-gate/process'/name).is_file() for name in ('capture-ready.json','capture-ack.json')}
            cases.append(dict(label=label,case_id=case,attempt_id=attempt,origin_primary=str(primary),source_root=source['root_commit'],source_bin=source['bin_commit'],
                execution_node='AQUA3060',physical_execution_sha256=a['physical_execution_sha256'],first_claim=str(claim),admission=a,
                owner_identity=owner['identity'],native_identity=native['identity'],owner_observation=owner,native_observation=native,
                frozen_records=frozen,late_capture_files_present_at_binding=late,loaded_runtime_provenance_attested=False))
        support.need(all(support.record(path)==ref for path,ref in protected.items()),'all_source_inputs_claims_unchanged_after_live_binding')
        output=dict(kind='axone_P8_rewired681_execution_bindings',schema_version=1,execution_node='AQUA3060',
            source_root=source['root_commit'],source_bin=source['bin_commit'],source=source,source_context_records=source_records,
            parent_origin=str(PARENT),parent_identity=parent['identity'],parent_observation=parent,
            parent_files={'aggregate-preflight.json':support.record(PARENT/'aggregate-preflight.json')},cases=cases,
            models_executed=False,new_claims_created=False,new_reservations_created=False,scientific_TrainCal_complete=False,
            loaded_runtime_provenance_attested=False,actual_closed_runtime_capture_still_required=True,full_P8_accepted=False)
        support.save(ctx.out/'bindings.json',output)
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],cases=2,
            actual_actors_observed=5,original_source_files_verified=13,bindings=support.ref(ctx.out/'bindings.json'),
            existing_first_claims_preserved=True,archive_and_independent_reading_still_required=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())