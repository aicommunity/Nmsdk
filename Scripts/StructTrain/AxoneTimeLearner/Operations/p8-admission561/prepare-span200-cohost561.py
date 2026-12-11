"""Bind the unchanged prespecified 200ms case to one central native ticket.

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
OWN=C/'p8-admission561-source-01'
OUT=D/'Reviews/p8-span200-cohost561-admission-01'
JOB=C/'p8-admission561-job-01'
CASE='p8s_span200_r01_same_o7_uniform_managed_seq'
ATTEMPT='p8-traincal562-n15-span200-r01-cohost-01'
PHYSICAL='1bdd7498889960dd58f818fe57da3fe773fe9325294d97033df2b9a0209c0ecb'
CLAIM=D/'PrimaryClaims/P8PrivateTrainCal'/PHYSICAL/'first-native-claim.json'
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/'
CONFIG_PATH=BASE+'actual-TrainCal-inputs-v1/'+CASE+'-562-n15-cohost.json'
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
SDK_ROOT='fd6950fad4623217ed9661ad6aca8c5d676f0c8e'
REALM='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
SOURCE521='df065eefff885779b26770e7e3788c5563d0e4fb'
MIB,GIB=1024**2,1024**3


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_admission561_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_admission561_'+reason)


def encoded(value):return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()


def save(path,value):
    raw=encoded(value);need(len(raw)<=MIB and Path(path).parent==OUT,'own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return ref(path)


def declaration():
    helper.declaration();need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_admission561_source' and len(own['files'])==5,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes');ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    sys.path.insert(0,str(SDK));sys.path.insert(0,str(OWN))
    cohost=load('P8_admission561_cohost',OWN/'p8_server15_cohost_resources.py')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_span200_cohost561_TrainCal_admission',schema_version=1,node='AQUA3060',execution_node='AQUA3060',
        case_id=CASE,attempt_id=ATTEMPT,physical_execution_sha256=PHYSICAL,native_ID=ID,scientific_runtime_fingerprint=FP,
        execution_SDK_root=SDK_ROOT,capacity_realm_root=REALM,generated_config_workspace_path=CONFIG_PATH,
        reserved_bytes=8*GIB,remaining_four_TrainCal_aggregate_bytes=32*GIB,
        native_limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=108000),
        outer_limits=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=118800),
        primary_limits=dict(maximum_primary_bytes=6*GIB,maximum_log_bytes=64*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.),
        cohost_lane=cohost.LANE,cohost_helper_checks=7,
        Native_allowed=False,models_allowed=False,compiler_allowed=False,first_physical_claim_consumption_allowed=False,
        independent_Test_admitted=False,Train25_reexecution_allowed=False,automatic_native_retry_allowed=False,
        P7_results_required=False,full_P8_accepted=False,limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)),
        'published_scope')
    sys.path.insert(0,str(SDK))
    path=C/'p8-bind521-source-01/prepare-longwall-candidates521.py'
    need(path.read_bytes()==blob(SOURCE521,'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-bind521/prepare-longwall-candidates521.py'),
        'accepted521_binder_entry')
    parent=load('P8_admission561_accepted521',path);context=parent.declaration();return own,p,parent,context,cohost


def runtime_qualification():
    root=D/'Reviews/p8-longwall-readback520-01';proof=read(root/'verification.json');closed=read(root/'owner.json')
    need(record(root/'verification.json')==dict(bytes=1140,sha256='5c9dabfe9df7e06894fc3d34fb97e157bac909673619303c162e28c62a5dc762') and
        proof['complete'] is proof['platform_capability_qualified'] is proof['closed_actual_Native_independently_read'] is True and
        proof['runtime_fingerprint']==FP and natural(closed) and
        closed['process_times']['creation_filetime']=='134413994984590620' and
        closed['process_times']['exit_filetime']=='134413995450823414' and closed==read(C/'p8-read520-job-01/result.json'),
        'accepted_server15_runtime520_not_peer14_or_control_EXE')
    return ref(root/'verification.json')


def qualify_cohost(cohost,manifest,p):
    observed=cohost.snapshot();faults=[];subject=cohost.ORIGINALS[1]
    for label,identity,limits in [('pid',dict(subject['identity'],pid=11485),subject['limits']),
        ('creation',dict(subject['identity'],creation_filetime='134414038362443505'),subject['limits']),
        ('wall',subject['identity'],dict(subject['limits'],maximum_wall_seconds=159599))]:
        try:cohost.actor(subject['directory'],identity,limits)
        except ValueError as error:faults.append(dict(field=label,rejected=True,reason=str(error)))
        else:raise ValueError('P8_admission561_wrong_original_actor_accepted_'+label)
    guard=load('P8_admission561_guard524',OWN/'p8_longwall_output_guard.py');controls=[]
    for label,available in [('sufficient_memory',12*GIB),('below_2GiB',GIB)]:
        folder=OUT/label;folder.mkdir(exist_ok=False);calls=[]
        def provider():
            calls.append(1)
            return dict(total_physical_bytes=32*GIB,available_physical_bytes=12*GIB if len(calls)==1 else available,logical_processors=12)
        monitor=cohost.MemoryGuard(guard.make_guard(folder,p,manifest),memory_provider=provider)
        monitor.preflight();monitor(dict(pid=os.getpid(),wall_seconds=0.))
        result=monitor.report();stopped=label=='below_2GiB'
        need(result['stop_requested'] is stopped and monitor.cancel.exists() is stopped and
            result['process_termination_performed_by_this_guard'] is False and
            result['cohost_memory_guard']['actual_OS_provider'] is False,'fixture_only_own_cancellation_request')
        if stopped:need(read(monitor.cancel)['reason']=='minimum_available_physical_memory','explicit_low_memory_reason')
        controls.append(dict(label=label,injected_memory_fixture=True,Native_executed=False,report=result))
    need(len(observed['original525_actors'])+len(faults)+len(controls)==7,'seven_actual_actor_and_guard_controls')
    save(OUT/'cohost-helper-checks.json',dict(complete=True,original525=observed,negative_actor_controls=faults,
        memory_guard_controls=controls,actual_checks=7,models_executed=False,processes_created_or_stopped_by_controls=False))
    return cohost.snapshot()


def worker():
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,compiler_executed=False,
        reservations_created=False,first_physical_claim_consumed=False,Train_reexecuted=False,
        independent_Test_admitted=False,full_P8_accepted=False)
    try:
        own,p,parent,context,cohost=declaration();_,_,runtime,policy,retained,binding=context
        qualification=runtime_qualification();protected={}
        def load_ref(row):
            need(record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'actual_immutable_reference')
            protected[row['path']]={k:row[k] for k in ('bytes','sha256')};return read(row['path'],8*MIB)
        proof=read(parent.OUT/'verification.json');closed=read(parent.OUT/'owner.json')
        need(record(parent.OUT/'verification.json')==dict(bytes=1211,sha256='a6510cc31525483133196123c4c2b32773fee00ec45f6d5a504c4890134bf0de') and
            proof['complete'] is True and proof['new_TrainCal_conditions']==6 and proof['cases']==7 and natural(closed),
            'accepted_seven_case521_preparation')
        authority=read(parent.OUT/'authority.json');saved_context=read(parent.OUT/'context.json')
        rows=[row for row in saved_context['sources'] if Path(row['path']).name==CASE+'.json'];need(len(rows)==1,'one_prespecified_source')
        source_ref=rows[0];need(source_ref['bytes']==32929 and source_ref['sha256']=='38826349c45e30130a7361b83f399a46e4ca6c1ac7d80db11fb3ef03ad3fd11a',
            'original200ms_source_bytes')
        source=load_ref(source_ref);inputs=read(D/'Reviews/p8-private-cases488-01/input-inventory.json')
        def input_bytes(name):
            need(name in inputs,'declared_inputs_only');path=retained.OLD_INPUTS/name
            need(record(path)==inputs[name],'all_original_input_bits');protected[str(path)]=inputs[name];return path.read_bytes()
        candidate=binding.candidate(source,authority,load_ref,input_bytes,source_ref)
        candidate_path=parent.OUT/'generated/Bin'/binding.BASE/(CASE+'.json')
        need(record(candidate_path)==dict(bytes=38583,sha256='5884f88674cc8f756fd747c2aa17208b207f4882774585e7ac08190f7802dbfc') and
            read(candidate_path)==candidate and (candidate_path).read_bytes()==blob(own['bin_commit'],binding.BASE+CASE+'.json',helper.CACHE/'Bin'),
            'same_Git_published521_candidate')
        binding.validate_candidate(candidate,source,authority,load_ref,input_bytes,source_ref)
        need(candidate['id']==CASE and candidate['planned_physical_execution_sha256']==source['planned_physical_execution_sha256']==PHYSICAL and
            candidate['new_TrainCal_execution_allowed'] is True and candidate['existing_Train_requires_retained_continuation'] is False and
            candidate['wall_time_envelope']['Native_maximum_wall_seconds']==108000 and
            candidate['wall_time_envelope']['outer_maximum_wall_seconds']==118800 and not CLAIM.parent.exists(),'unchanged_unstarted200ms_case')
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
        cohost_observation=qualify_cohost(cohost,manifest,p)
        pool=DiskCapacity(C/'bound-runtime-control-primary-capacity-v1')
        need(pool.capability['storage_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and pool.capability['disk_root']==str(D),'same_central15E_pool')
        with pool.transaction() as db:amounts=pool.quantities(db)
        need(amounts['capacity_bytes']-amounts['committed_bytes']-amounts['reserved_bytes']>=32*GIB,'space_for_four_remaining_TrainCal_reservations')
        save(OUT/'aggregate-preflight.json',dict(quantities=amounts,remaining_four_TrainCal_bytes=32*GIB,only_current_reservation_requested=8*GIB))
        ticket=pool.reserve(ATTEMPT,CASE,REALM,8*GIB,uuid.uuid4().hex);state.update(reservations_created=True,capacity_ticket=ref(ticket))
        admitted=pool.admit(ticket,case_id=CASE,root_commit=REALM,storage_id=pool.capability['storage_id'],minimum_bytes=8*GIB)
        actual=binding.promote(candidate,admitted,attempt_id=ATTEMPT,case_id=CASE,minimum_bytes=8*GIB)
        need(actual['planned_physical_execution_sha256']==PHYSICAL and actual['independent_Test_available_to_training'] is False and
            actual['native_attempt_id']==ATTEMPT and actual['native_case_id']==CASE,'same_physics_with_real_resources_only')
        save(OUT/'runtime-case.json',actual)
        save(OUT/'cohost-admission.json',dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            case_id=CASE,attempt_id=ATTEMPT,execution_node='AQUA3060',physical_execution_sha256=PHYSICAL,
            scientific_runtime_fingerprint=FP,execution_SDK_root=SDK_ROOT,capacity_realm_root=REALM,
            runtime_case=ref(OUT/'runtime-case.json'),generated_config_workspace_path=CONFIG_PATH,
            candidate=ref(candidate_path),source=source_ref,receiver_reference=receiver,central_capacity_admission=admitted,
            server15_runtime_qualification=qualification,first_claim=str(CLAIM),first_claim_consumed=False,
            native_ID=ID,native_limits=p['native_limits'],outer_limits=p['outer_limits'],primary_limits=p['primary_limits'],
            actual_cohost_resources_and_lane_and_unchanged_runtime_still_required=True,compiler_allowed=False,
            cohost_lane=p['cohost_lane'],cohost_preparation_observation=cohost_observation,
            cohost_helper_checks=ref(OUT/'cohost-helper-checks.json'),
            independent_Test_admitted=False,automatic_native_retry_allowed=False,full_P8_accepted=False))
        need(all(record(path)==value for path,value in protected.items()) and not CLAIM.parent.exists(),'original_inputs_and_unconsumed_claim_unchanged')
        verify_runtime(manifest);runtime_qualification()
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            generated_config_workspace_path=CONFIG_PATH,actual_runtime_case=ref(OUT/'runtime-case.json'),admission=ref(OUT/'cohost-admission.json'),
            physical_execution_sha256=PHYSICAL,quantity_reserved_bytes=8*GIB,only_cohost_TrainCal_after_Git_publication=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_one200ms_cohost_preparation');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_admission561_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
