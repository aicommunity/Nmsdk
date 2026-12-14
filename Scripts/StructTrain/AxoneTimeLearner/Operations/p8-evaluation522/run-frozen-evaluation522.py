"""One separate frozen Evaluation after accepted511; never Train or Cal.

Wait for actual reader closure before preparing any Test input. One permanent
physical claim protects the complete 266-window experiment from metadata replay.
"""
import ast
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace
import uuid
import xml.etree.ElementTree as ET

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
sys.path.insert(0,str(SDK))
OWN=C/'p8-evaluation522-source-01'
OWNER=C/'p8-evaluation522-owner-01'
JOB=C/'p8-evaluation522-native-job-01'
PREPARE=C/'p8-evaluation522-prepare-job-01'
ATTEMPT='p8-evaluation522-span25-r01-seq-01'
CASE='p8eval_span25_r01_same_o7_uniform_managed_seq'
OUT=D/'NativeChecks'/ATTEMPT
READING=D/'Reviews/p8-continued-cal511-reading-01'
CAL=D/'NativeChecks/p8-cal510-span25-r01-seq-01/native-gate/native/P8ScientificCalContinuation'
PUBLICATION=C/'p8-bind521-publication-01/git-transport-readback.json'
PUB_ROOT='3c81e31663bf3444ffe291e8c232e1b7e883a47f'
PUB_BIN='968fc15d90a61bbaf266c89d8718c85fa11a3587'
TRAIN_KEY='aa91496520451ad8e3741c35955429b1f7967cd5b33d8b8e3037608be5c4a20d'
CAL_KEY='621a326a3a03d365bb46f133bfe3d2a513d12fc8d81b0134066d5b2e252888f8'
SOURCE511='c40bc350c19ba28b208547184c21db12dce86cdb'
ID='AxoneP8ScientificEvaluation.ImportsFrozenModelAndCapturesDeclaredPhases'
MIB,GIB=1024**2,1024**3


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_evaluation522_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_evaluation522_'+reason)


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB,'bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)
    return ref(path)


def bound(row):
    need(record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'actual_immutable_reference')
    return read(row['path'],8*MIB)


def declaration():
    helper.declaration();own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_evaluation522_source' and len(own['files'])==3,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes');ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_frozen_evaluation522',schema_version=1,cases=[CASE],expected_test_ids=[ID],
        candidate_publication_root=PUB_ROOT,candidate_publication_bin=PUB_BIN,accepted_Cal_reader_source_root=SOURCE511,
        maximum_parent_wait_seconds=28800,expected_windows=266,expected_fresh_imports=2,
        compiler_allowed=False,Train_allowed=False,Cal_allowed=False,independent_Test_allowed=True,
        full_P8_accepted=False,P7_results_required=False,automatic_native_retry_allowed=False,
        reserved_bytes=8*GIB,maximum_archive_bytes=8*GIB,maximum_archive_files=50000,
        native_limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=159600),
        outer_limits=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=170400),
        primary_limits=dict(maximum_primary_bytes=6*GIB,maximum_log_bytes=64*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.)),
        'published_scope')
    path=C/'p8-bind521-source-01/prepare-longwall-candidates521.py'
    need(path.read_bytes()==blob('df065eefff885779b26770e7e3788c5563d0e4fb',
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-bind521/prepare-longwall-candidates521.py'),'qualified521_context')
    current=load('P8_evaluation522_qualified521',path);_,_,runtime,policy,retained,binding=current.declaration()
    original=sys.modules['P8_bind521_original495'];_,_,_,_,lifecycle,limits,_=original.declaration()
    limits=dict(limits);limits.update(native_limits=p['native_limits'],primary_limits=p['primary_limits'],reserved_bytes=p['reserved_bytes'],
        maximum_archive_bytes=p['maximum_archive_bytes'],maximum_archive_files=p['maximum_archive_files'])
    from Scripts.StructTrain.TimeLearner import windows_process,native_gate
    need(Path(windows_process.__file__).resolve()==SDK/'Scripts/StructTrain/TimeLearner/windows_process.py' and
        Path(native_gate.__file__).resolve()==SDK/'Scripts/StructTrain/TimeLearner/native_gate.py','actual_new_backend_and_gate')
    sys.path.insert(0,str(OWN));request=load('p8_native_evaluation_request',OWN/'p8_native_evaluation_request.py')
    return own,p,current,runtime,policy,retained,binding,lifecycle,limits,request


def runtime_ready(current,runtime,policy,binding):
    need(record(PUBLICATION)==dict(bytes=1217,sha256='092b8803c882fd3c244f19d7805617e83d793988c3938b73e66891aa4eca25ed'),
        'exact_server_Git_readback')
    publication=read(PUBLICATION);need(publication['complete'] is True and publication['producer_root']==PUB_ROOT and
        publication['producer_bin']==PUB_BIN and publication['catalog']['files']==10,'actual_published521_catalog')
    name=binding.BASE+'p8s_span25_r01_same_o7_uniform_managed_seq.json'
    raw=blob(PUB_BIN,name,helper.CACHE/'Bin')
    need(raw==(current.OUT/'generated/Bin'/name).read_bytes(),'published_candidate_exact_generated_bytes')
    candidate=binding.legacy.training.read(raw);authority=candidate['actual_runtime_authority']
    binding.validate_authority(authority,bound)
    need(ID in bound(authority['previous_runtime_authority']['artifact_proof'])['required_linked_ids'],
        'actual_linked_scientific_Evaluation_entry')
    need(candidate['planned_physical_execution_sha256']==TRAIN_KEY and candidate['new_TrainCal_execution_allowed'] is False and
        candidate['existing_Train_requires_retained_continuation'] is True,'first_Train_must_remain_retained')
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    manifest=read(runtime.OUT/'runtime.json');verify_runtime(manifest);runtime.basis(policy)
    need(manifest['runtime_fingerprint']==binding.FINGERPRINT,'qualified_current_runtime')
    return candidate,manifest


def wait_reader(seconds):
    deadline=time.monotonic()+seconds
    while True:
        path=READING/'owner.json'
        if path.is_file():
            owner=read(path)
            need(natural(owner),'independent_reader_failed_no_scientific_replay_authority')
            return
        need(time.monotonic()<deadline,'parent_reader_wait_exhausted_no_replay_authority');time.sleep(2)


def accepted_parent(lifecycle):
    path=C/'p8-cal511-source-01/read-continued-cal511.py'
    need(path.read_bytes()==blob(SOURCE511,'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-cal511/read-continued-cal511.py'),
        'published_independent511_reader')
    reader=load('P8_evaluation522_accepted511',path);_,scope,retained,policy,old_lifecycle,limits=reader.declaration()
    proof=read(READING/'verification.json');owner=read(READING/'owner.json')
    identity=read(C/'p8-cal511-job-01/owned-process.json')
    need(natural(owner) and owner==read(C/'p8-cal511-job-01/result.json') and identity['pid']==5628 and
        identity['creation_filetime']==owner['process_times']['creation_filetime']=='134413861479002811' and
        owner['job_name']==identity['job_name']=='Local\\AxoneWorker-b48e6b8c-a486-41fe-a0aa-c33a402e3111','actual_closed511_actor')
    need(proof['complete'] is proof['finished'] is proof['closed_provenance_checked'] is
        proof['actual_reconstruction_independently_read'] is proof['all_Cal_primary_independently_read'] is
        proof['actual_export_and_freeze_checked'] is True and proof['producer_root']==SOURCE511 and
        proof['Train_reexecuted'] is proof['Cal_reexecuted'] is proof['independent_Test_executed'] is False,
        'whole_independently_read_Cal_not_prefix')
    reading=bound(proof['reading']);need(Path(proof['reading']['path'])==READING/'Cal-reading.json' and
        reading['calibration']==proof['calibration'] and reading['Cal_dense_scalars']==proof['Cal_dense_scalars'],
        'immutable_complete_Cal_reading')
    condition,rest,report,provenance=reader.provenance(retained,policy,old_lifecycle,limits,scope)
    need(condition['planned_physical_execution_sha256']==TRAIN_KEY and provenance['Train_reexecuted'] is False,
        'actual_retained_Train_lineage')
    return condition,dict(reader_proof=ref(READING/'verification.json'),reader_owner=ref(READING/'owner.json'),
        reading=proof['reading'],closed_provenance=provenance,original_Train_and_Cal_not_reexecuted=True)


def frozen_inputs(current,runtime,policy,retained,binding,lifecycle,request):
    candidate,manifest=runtime_ready(current,runtime,policy,binding);condition,parent=accepted_parent(lifecycle)
    for key in ('training_binding','calibration_declaration','input_records','source_evaluation_record'):
        need(condition[key]==candidate[key],'unchanged_original_input_and_condition_'+key)
    freeze=read(CAL/'evaluation-freeze.json');export=read(CAL/'export-manifest.json')
    need(freeze['run_id']==export['case_id']==condition['id'] and freeze['source_evaluation_record']==condition['source_evaluation_record'],
        'actual_same_post_Cal_export')
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
    need(canonical_model_sha256(export)==freeze['export_manifest_sha256'],'actual_export_manifest_hash')
    physical=dict(kind='axone_p8_post_Cal_Evaluation_physical_case',schema_version=1,Train_physical_sha256=TRAIN_KEY,
        Cal_physical_sha256=CAL_KEY,fingerprints=export['fingerprints'],source_evaluation_record=condition['source_evaluation_record'],
        evaluation_policy='all_IndependentTest_HistoricalReadout_ColdTargetReplay_v1')
    data=[dict(name='P8_export_manifest',**ref(CAL/'export-manifest.json')),
        dict(name='P8_external_freeze',**ref(CAL/'evaluation-freeze.json')),
        dict(name='P8_frozen_archive',**ref(CAL/'frozen-archive.json.zlib')),
        dict(name='P8_calibration_report',**ref(CAL/'frozen-calibration-report.json.zlib'))]
    return condition,parent,data,canonical_model_sha256(physical),manifest


def preparation_worker(p,current,runtime,policy,retained,binding,lifecycle,request):
    state=dict(complete=False,models_executed=False,Native_started=False,reservations_created=False,Train_executed=False,Cal_executed=False)
    try:
        wait_reader(p['maximum_parent_wait_seconds'])
        condition,parent,data,physical,manifest=frozen_inputs(current,runtime,policy,retained,binding,lifecycle,request)
        def exact_input(key):
            row=condition['input_records'][key];path=retained.OLD_INPUTS/row['workspace_path']
            need(record(path)=={k:row[k] for k in ('bytes','sha256')},'exact_Test_input_'+key)
            return path.read_bytes()
        evaluation,panel,corpus=[exact_input(k) for k in ('evaluation','panel','corpus')]
        freeze=(CAL/'evaluation-freeze.json').read_bytes();source=request.strict(evaluation);unique=source['unique_target_classes']
        need(unique==1 and source['receiver_count']==1,'first_frozen_r1_case')
        rows=[dict(kind='axone_p8_scientific_evaluation_phase_packet',schema_version=1,case_id=condition['id'],
            source_evaluation_record=condition['source_evaluation_record'],requests=2+unique,unique_targets=unique)]
        for phase in ('IndependentTest','HistoricalReadout'):
            rows.append(dict(request=request.build(evaluation,panel,corpus,freeze,phase)))
        for n in range(unique):rows.append(dict(request=request.build(evaluation,panel,corpus,freeze,'ColdTargetReplay',cold_index=n)))
        raw=b''.join((json.dumps(row,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode() for row in rows)
        need(len(raw)<=32*MIB and all(len(line)<=MIB for line in raw.splitlines()),'complete_bounded_phase_packet')
        packet=Path.cwd()/'evaluation-phase-packet.jsonl'
        with packet.open('xb') as stream:stream.write(raw)
        data.append(dict(name='P8_evaluation_phase_packet',**ref(packet)))
        state.update(complete=True,parent=parent,data_inputs=data,physical_execution_sha256=physical,
            runtime_fingerprint=manifest['runtime_fingerprint'],expected_windows=266,expected_fresh_imports=2,
            packet=ref(packet),independent_Test_admitted=False)
    except Exception:state['error']=traceback.format_exc()
    save(Path.cwd()/'verification.json',state);return 0 if state['complete'] else 1


def case_worker(own,p,current,runtime,policy,retained,binding,lifecycle,limits,request):
    OUT.mkdir(exist_ok=False);state=dict(kind='axone_server15_native_gate',schema_version=1,execution_scope='P8_frozen_post_Cal_Evaluation',
        complete=False,finished=False,native_launch_consumed=False,native_checks_passed=False,Train_executed=False,Cal_executed=False,
        independent_Test_requested=True,independent_Evaluation_reading_complete=False,classification_attested=False,full_P8_accepted=False)
    slot=monitor=None
    try:
        preparation=read(PREPARE/'verification.json');need(preparation['complete'] is True,'accepted_preparation')
        condition,parent,data,physical,manifest=frozen_inputs(current,runtime,policy,retained,binding,lifecycle,request)
        need(preparation['parent']==parent and preparation['data_inputs'][:4]==data and preparation['physical_execution_sha256']==physical,
            'same_actual_frozen_parent_and_physical_key')
        data=preparation['data_inputs'];need(len(data)==5 and data[-1]['name']=='P8_evaluation_phase_packet' and
            {k:data[-1][k] for k in ('path','bytes','sha256')}==preparation['packet'],'complete_prepared_phase_packet')
        for row in data:need(record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'unchanged_actual_input')
        claim=D/'PrimaryClaims/P8PostCalEvaluation'/physical/'first-native-claim.json'
        need(not claim.parent.exists(),'whole_physical_Evaluation_already_claimed_no_replay')
        lifecycle.OUT=OUT;lifecycle.CLAIM=claim
        save(OUT/'accepted-parent.json',parent);save(OUT/'preparation.json',preparation)
        slot=lifecycle.host_slot(limits,time.monotonic()+limits['maximum_host_wait_seconds']);runtime_ready(current,runtime,policy,binding)
        monitor=lifecycle.guard(limits);save(OUT/'resource-preflight.json',monitor.preflight())
        pool=lifecycle.DiskCapacity(limits['capacity_registry'])
        ticket=pool.reserve(ATTEMPT,CASE,limits['compiled_base_root'],p['reserved_bytes'],uuid.uuid4().hex);state['capacity_ticket']=ref(ticket)
        admitted=pool.admit(ticket,case_id=CASE,root_commit=limits['compiled_base_root'],storage_id=limits['archive_id'],minimum_bytes=p['reserved_bytes'])
        spec=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(runtime.OUT/'runtime.json'),source_root=str(SDK),
            expected_test_ids=[ID],maximum_wall_seconds=p['native_limits']['maximum_wall_seconds'],asan_options='',cooperative_runtime_capture=True,
            process_limits={k:p['native_limits'][k] for k in ('memory_bytes','maximum_processes')},worker_lock=str(D/'Locks/native-worker.lock'),
            artifact_directories={},data_inputs=data)
        need(lifecycle.supported_specification(spec),'supported_frozen_data_gate');lifecycle._filter_argument(spec);save(OUT/'gate-specification.json',spec)
        declaration=dict(kind='axone_P8_post_Cal_Evaluation_first_physical_claim',schema_version=1,physical_execution_sha256=physical,
            case_id=CASE,attempt_id=ATTEMPT,producer_root=own['root_commit'],runtime_fingerprint=manifest['runtime_fingerprint'],
            accepted_parent=parent,data_inputs=data,capacity_admission=admitted,Train_allowed=False,Cal_allowed=False,
            automatic_native_retry_allowed=False,classification_attested=False,full_P8_accepted=False)
        claim.parent.mkdir(parents=True,exist_ok=False);lifecycle.persist_claim(declaration);lifecycle.copy_new(claim,OUT/'first-native-claim.json')
        state.update(native_launch_consumed=True,first_claim_record=ref(claim),physical_execution_sha256=physical)
        gate=lifecycle.run_native_gate(OUT/'gate-specification.json',OUT/'native-gate',monitor=monitor,cancel_file=monitor.cancel)
        process=read(OUT/'native-gate/process/result.json');state.update(gate=gate,native_process=process)
        need(process['all_processes_closed'] is True and gate['validity']=='valid' and gate['assertion_status'] in ('passed','failed'),'actual_Native_closure')
        runtime_ready(current,runtime,policy,binding);need(record(claim)==record(OUT/'first-native-claim.json'),'immutable_physical_claim')
        state.update(complete=True,native_checks_passed=gate['assertion_status']=='passed',source_runtime_unchanged=True,
            actual_Evaluation_study_exists=(OUT/'native-gate/native/P8ScientificEvaluation').is_dir())
    except Exception:state['error']=traceback.format_exc()
    finally:
        if slot is not None:
            try:slot.__exit__(None,None,None)
            except Exception:state.update(complete=False,slot_release_error=traceback.format_exc())
        if monitor is not None:
            try:state['resource_report']=monitor.report()
            except Exception:state.update(complete=False,resource_report_error=traceback.format_exc())
        state['finished']=True;save(OUT/'result.json',state)
    return 0 if state['complete'] else 1


def seal_worker(lifecycle,limits):
    closed=read(OWNER/'native-job.json');need(closed['all_processes_closed'],'actual_case_worker_closed')
    save(OUT/'whole-worker-job.json',closed);lifecycle.copy_new(OWN/'source.json',OUT/'execution-source.json');lifecycle.copy_new(OWN/'protocol.json',OUT/'execution-protocol.json')
    for row in read(OWN/'source.json')['files']:lifecycle.copy_new(OWN/row['name'],OUT/('execution-'+row['name']))
    pointer=D/'Seals'/ATTEMPT/'pointer.archive.json'
    args=dict(data_root=D,archive_id=limits['archive_id'],maximum_bytes=limits['maximum_archive_bytes'],maximum_files=limits['maximum_archive_files'])
    with redirect_stdout(io.StringIO()):
        lifecycle.archive_sealer.seal(SimpleNamespace(**args,attempt=OUT,role='native',seal_id=ATTEMPT));lifecycle.archive_sealer.verify(SimpleNamespace(**args,verify_pointer=pointer))
    save(Path.cwd()/'verification.json',dict(complete=True,pointer=ref(pointer),independent_scientific_reading_complete=False));return 0


def main():
    own,p,current,runtime,policy,retained,binding,lifecycle,limits,request=declaration()
    if sys.argv[1:]==['--prepare-worker']:return preparation_worker(p,current,runtime,policy,retained,binding,lifecycle,request)
    if sys.argv[1:]==['--case-worker']:return case_worker(own,p,current,runtime,policy,retained,binding,lifecycle,limits,request)
    if sys.argv[1:]==['--seal']:return seal_worker(lifecycle,limits)
    need(not sys.argv[1:] and not OWNER.exists(),'first_frozen_Evaluation_controller');OWNER.mkdir()
    state=dict(complete=False,finished=False,Train_executed=False,Cal_executed=False,independent_Evaluation_reading_complete=False,full_P8_accepted=False)
    api=load('P8_evaluation522_bounded_query',OWN/'bounded_windows_job_membership.py')
    def run(arguments,output,memory_bytes,processes,seconds):
        observations=[]
        with lifecycle.OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=arguments,output=output,
            memory_bytes=memory_bytes,maximum_processes=processes,maximum_wall_seconds=seconds) as job:
            api.install(job,observations);closed=job.wait()
        save(output/'bounded-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False));return closed
    try:
        prepared=run(['--prepare-worker'],PREPARE,2*GIB,16,36000);state['preparation_job']=prepared
        need(natural(prepared) and read(PREPARE/'verification.json')['complete'] is True,'preparation_failed_no_Native_or_reservation')
        closed=run(['--case-worker'],JOB,p['outer_limits']['memory_bytes'],p['outer_limits']['maximum_processes'],p['outer_limits']['maximum_wall_seconds'])
        state['native_job']=closed;save(OWNER/'native-job.json',closed);need(closed['all_processes_closed'],'case_job_still_open')
        result=read(OUT/'result.json');state['native_checks_passed']=result.get('native_checks_passed',False)
        sealed=run(['--seal'],C/'p8-evaluation522-seal-01',2*GIB,16,1800);state['seal_job']=sealed;need(natural(sealed),'seal_failed_Evaluation_preserved')
        seal=read(C/'p8-evaluation522-seal-01/verification.json');state['pointer']=seal['pointer']
        if result.get('capacity_ticket') is not None:
            ticket=lifecycle.bound(result['capacity_ticket']);pointer=lifecycle.bound(seal['pointer'])
            state['capacity_settlement']=lifecycle.DiskCapacity(limits['capacity_registry']).commit_closed(ticket['token'],pointer['total_bytes'],pointer);state['quantity_settled']=True
        need(natural(closed) and result['complete'] and result.get('native_checks_passed',False),'Evaluation_failed_no_automatic_replay')
        state.update(complete=True,acquisition_and_sealing_complete=True,independent_reading_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
