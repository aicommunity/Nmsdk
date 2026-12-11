"""Bind one exact new local P8 case to its first central native ticket.

No Native, models, compiler, Test, new physical claim or repeated25ms Train.
The generated actual case must be published in Bin before peer execution.
"""
import ast
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import uuid

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
OWN=C/'p8-admission566-source-01'
OUT=D/'Reviews/p8-local25-peer566-admission-01'
JOB=C/'p8-admission566-job-01'
CASE='p8s_span25_r01_same_o7_uniform_teacher_plastic_seq'
ATTEMPT='p8-local567-n14-span25-r01-teacher-plastic-01'
PHYSICAL='805326341f0c6ef0c94a86bfff36ca574b2ce33b49b076aa83c1d05e2debf0d9'
CLAIM=D/'PrimaryClaims/P8PrivateTrainCal'/PHYSICAL/'first-native-claim.json'
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/'
CONFIG_PATH=BASE+'actual-TrainCal-inputs-v1/'+CASE+'-567-n14.json'
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
SDK_ROOT='fd6950fad4623217ed9661ad6aca8c5d676f0c8e'
REALM='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
SOURCE521='df065eefff885779b26770e7e3788c5563d0e4fb'
SOURCE565='a551e03209e7512ed98168d54c5a104708eca6e4'
INPUT_BIN='8f985b17b6e245e4f4950912d67cc1666a1abd7e'
MIB,GIB=1024**2,1024**3


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_admission566_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_admission566_'+reason)


def encoded(value):return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()


def save(path,value):
    raw=encoded(value);need(len(raw)<=MIB and Path(path).parent==OUT,'own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return ref(path)


def declaration():
    helper.declaration();need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_admission566_source' and len(own['files'])==2,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes');ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_local25_peer566_TrainCal_admission',schema_version=1,node='AQUA3060',execution_node='RYZEN7-5825U',
        case_id=CASE,attempt_id=ATTEMPT,physical_execution_sha256=PHYSICAL,native_ID=ID,scientific_runtime_fingerprint=FP,
        execution_SDK_root=SDK_ROOT,capacity_realm_root=REALM,generated_config_workspace_path=CONFIG_PATH,
        reserved_bytes=8*GIB,declared_local_cohort_cases=56,current_reservation_cases=1,
        full_local_cohort_execution_admitted=False,qualified_local_source565=SOURCE565,
        Git_published_generated_configs=114,
        native_limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=108000),
        outer_limits=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=118800),
        primary_limits=dict(maximum_primary_bytes=6*GIB,maximum_log_bytes=64*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.),
        Native_allowed=False,models_allowed=False,compiler_allowed=False,first_physical_claim_consumption_allowed=False,
        independent_Test_admitted=False,original_managed25_Train_reexecution_allowed=False,automatic_native_retry_allowed=False,
        P7_results_required=False,full_P8_accepted=False,limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)),
        'published_scope')
    sys.path.insert(0,str(SDK))
    path=C/'p8-bind521-source-01/prepare-longwall-candidates521.py'
    need(path.read_bytes()==blob(SOURCE521,'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-bind521/prepare-longwall-candidates521.py'),
        'accepted521_binder_entry')
    parent=load('P8_admission566_accepted521',path);context=parent.declaration();return own,p,parent,context


def peer_numerical_qualification():
    root=D/'Reviews/p8-peer-numerical539-reading-01';proof=read(root/'verification.json');owner=read(root/'owner.json')
    need(record(root/'verification.json')==dict(bytes=1201,sha256='309c38fc9a33aa8683fc91db7a8d40ca6fb3e0de09f5c2d7e239bc54e6a5c52e') and
        proof['complete'] is proof['quantity_settled'] is proof['numerical_equivalence_for_one_window'] is True and natural(owner) and
        owner['process_times']['creation_filetime']=='134414169547538821' and owner['process_times']['exit_filetime']=='134414170294979181' and
        owner==read(C/'p8-reading539-job-01/result.json'),'actual_accepted539_peer_control')
    need(record(root/'numerical-comparison.json')==dict(bytes=4304,sha256='54fb0f118e4ba7c44e50e0af0869e113ede39fdc4ecc38b8c112bc6a84cb4b43'),
        'exact_full_numeric_reading')
    value=read(root/'numerical-comparison.json')
    need(value['dense']['scalars']==450015 and value['dense']['differing_scalars']==0 and value['dense']['epsilon_used'] is False and
        value['native_and_full_physical_original']==value['native_and_full_physical_peer'] and
        value['first_packet_differences']==[] and value['actual_native_one_ULP_fault_detected'] is True,'actual_full_bit_agreement')
    return ref(root/'verification.json')


def worker():
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,compiler_executed=False,
        reservations_created=False,first_physical_claim_consumed=False,Train_reexecuted=False,
        independent_Test_admitted=False,full_P8_accepted=False)
    try:
        own,p,parent,context=declaration();_,_,runtime,policy,retained,binding=context
        qualification=peer_numerical_qualification();protected={}
        def load_ref(row):
            need(record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'actual_immutable_reference')
            protected[row['path']]={k:row[k] for k in ('bytes','sha256')};return read(row['path'],8*MIB)
        local=D/'Reviews/p8-local-cohort565-inputs-01';proof=read(local/'verification.json');closed=read(local/'owner.json')
        need(record(local/'verification.json')==dict(bytes=948,sha256='e8bb70b17bc5debf4b34987f797a56f3ae5ad2162b2ecc54145d25c041265655') and
            proof['complete'] is True and proof['source_cases']==proof['runtime_candidates']==56 and proof['generated_files']==114 and
            proof['generated_bytes']==4139585 and proof['source_controls']==8 and proof['producer_root']==SOURCE565 and natural(closed) and
            closed['process_times']['creation_filetime']=='134414380476102970' and
            closed['process_times']['exit_filetime']=='134414381266017588' and closed==read(C/'p8-local565-job-01/result.json'),
            'actual_natural_closed565_local_input_preparation')
        publication=read(D/'Reviews/p8-local565-export-01/manifest.json')
        need(publication['producer_root']==SOURCE565 and len(publication['configs'])==114 and
            len({r['workspace_path'] for r in publication['configs']})==114 and publication['config_bytes']==4139585,
            'all_published_local_configuration_records')
        for row in publication['configs']:
            path=local/'generated/Bin'/row['workspace_path'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
                path.read_bytes()==blob(own['bin_commit'],row['workspace_path'],helper.CACHE/'Bin'),'all114_configs_exact_Git_bytes')
            protected[str(path)]=record(path)
        authority=read(parent.OUT/'authority.json');source_path=local/'generated/Bin'/binding.legacy.source_case.BASE/(CASE+'.json')
        source_ref=ref(source_path)
        need(source_ref['bytes']==32832 and source_ref['sha256']=='46d0c7a6ce73f6d3c6b8cdaca0cbd335bfbe052d40f8b9a6a9ea8bfb2b7bfe8d',
            'original_local_matrix7_source_bytes')
        source=load_ref(source_ref);inventory=read(local/'input-inventory.json');inputs=inventory['files']
        need(inventory['input_bin_commit']==INPUT_BIN and len(inputs)==122,'all_original_local_and_managed_input_references')
        def input_bytes(name):
            need(name in inputs,'declared_inputs_only');raw=blob(INPUT_BIN,name,helper.CACHE/'Bin')
            need(binding.legacy.source_case.panels.raw_record(raw)==inputs[name],'all_original_input_bits');return raw
        candidate=binding.candidate(source,authority,load_ref,input_bytes,source_ref)
        candidate_path=local/'generated/Bin'/binding.BASE/(CASE+'.json')
        need(record(candidate_path)==dict(bytes=38589,sha256='731e4b1cb2fae03717ce1075eee329ca5d9ecffcf089f68c8fbf5b722f4416e9') and
            read(candidate_path)==candidate and (candidate_path).read_bytes()==blob(own['bin_commit'],binding.BASE+CASE+'.json',helper.CACHE/'Bin'),
            'same_Git_published565_local_candidate')
        binding.validate_candidate(candidate,source,authority,load_ref,input_bytes,source_ref)
        need(candidate['id']==CASE and candidate['planned_physical_execution_sha256']==source['planned_physical_execution_sha256']==PHYSICAL and
            candidate['new_TrainCal_execution_allowed'] is True and candidate['existing_Train_requires_retained_continuation'] is False and
            candidate['wall_time_envelope']['Native_maximum_wall_seconds']==108000 and
            candidate['wall_time_envelope']['outer_maximum_wall_seconds']==118800 and not CLAIM.parent.exists() and
            candidate['training_binding']['method']=='teacher_plastic' and candidate['schedule']=='complete_sessions' and
            candidate['factors']['receiver_count']==1 and candidate['factors']['span_ms']==25 and
            candidate['training_binding']['receiver_targets'][0]['target_sample_id']=='matrix_7','unchanged_first_new_local_P8_case')
        original_authority=authority
        while 'previous_runtime_authority' in original_authority:original_authority=original_authority['previous_runtime_authority']
        receiver=original_authority['receiver_archive'];need(record(receiver['path'])=={k:receiver[k] for k in ('bytes','sha256')} and
            receiver['bytes']==1074213 and receiver['sha256']=='577c04fa3014f970f7c7e23d7aa1e4e64bd6303ab8be85d43b43a5459572b726',
            'same_full_P5_receiver_reference_not_new_training')
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        manifest=read(runtime.OUT/'runtime.json');verify_runtime(manifest)
        need(manifest['runtime_fingerprint']==FP and source_closure(SDK)==manifest['source_closure'],'accepted_scientific_runtime_c1_not_control_EXE')
        pool=DiskCapacity(C/'bound-runtime-control-primary-capacity-v1')
        need(pool.capability['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and pool.capability['disk_root']==str(D),'same_central15E_pool')
        with pool.transaction() as db:amounts=pool.quantities(db)
        need(amounts['capacity_bytes']-amounts['committed_bytes']-amounts['reserved_bytes']>=8*GIB,'space_for_one_first_local_reservation')
        save(OUT/'aggregate-preflight.json',dict(quantities=amounts,declared_local_cohort_cases=56,current_reservation_cases=1,
            only_current_reservation_requested=8*GIB,full_local_cohort_execution_admitted=False))
        ticket=pool.reserve(ATTEMPT,CASE,REALM,8*GIB,uuid.uuid4().hex);state.update(reservations_created=True,capacity_ticket=ref(ticket))
        admitted=pool.admit(ticket,case_id=CASE,root_commit=REALM,storage_id=pool.capability['storage_id'],minimum_bytes=8*GIB)
        actual=binding.promote(candidate,admitted,attempt_id=ATTEMPT,case_id=CASE,minimum_bytes=8*GIB)
        need(actual['planned_physical_execution_sha256']==PHYSICAL and actual['independent_Test_available_to_training'] is False and
            actual['native_attempt_id']==ATTEMPT and actual['native_case_id']==CASE,'same_physics_with_real_resources_only')
        save(OUT/'runtime-case.json',actual)
        save(OUT/'peer-admission.json',dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            case_id=CASE,attempt_id=ATTEMPT,execution_node='RYZEN7-5825U',physical_execution_sha256=PHYSICAL,
            scientific_runtime_fingerprint=FP,execution_SDK_root=SDK_ROOT,capacity_realm_root=REALM,
            runtime_case=ref(OUT/'runtime-case.json'),generated_config_workspace_path=CONFIG_PATH,
            candidate=ref(candidate_path),source=source_ref,receiver_reference=receiver,central_capacity_admission=admitted,
            peer_numerical_qualification=qualification,first_claim=str(CLAIM),first_claim_consumed=False,
            native_ID=ID,native_limits=p['native_limits'],outer_limits=p['outer_limits'],primary_limits=p['primary_limits'],
            actual_peer_resources_and_host_slots_and_unchanged_runtime_still_required=True,compiler_allowed=False,
            independent_Test_admitted=False,automatic_native_retry_allowed=False,full_P8_accepted=False))
        need(all(record(path)==value for path,value in protected.items()) and not CLAIM.parent.exists(),'original_inputs_and_unconsumed_claim_unchanged')
        verify_runtime(manifest);peer_numerical_qualification()
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            generated_config_workspace_path=CONFIG_PATH,actual_runtime_case=ref(OUT/'runtime-case.json'),admission=ref(OUT/'peer-admission.json'),
            physical_execution_sha256=PHYSICAL,quantity_reserved_bytes=8*GIB,only_peer_TrainCal_after_Git_publication=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_first_local_case_preparation');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_admission566_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
