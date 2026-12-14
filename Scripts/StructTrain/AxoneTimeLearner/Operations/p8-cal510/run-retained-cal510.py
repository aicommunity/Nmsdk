"""Cal-only continuation of independently read495 training; never Train.

An explicit continuation of unstarted Cal and fresh admission precede one entry.
Original495 negative and499 rest physics remain immutable. Seal even a refused
continuation before final verdict; metadata failure never authorizes replay.
"""
import ast
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import socket
import sqlite3
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace
import uuid

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=C.parent/'nmsdk-axone-timelearner'
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
OWN=C/'p8-cal510-source-01'
OWNER=C/'p8-cal510-owner-01'
JOB=C/'p8-cal510-native-job-01'
ATTEMPT='p8-cal510-span25-r01-seq-01'
CASE='p8cal_span25_r01_same_o7_uniform_managed_seq'
OUT=D/'NativeChecks'/ATTEMPT
ORIGINAL=D/'NativeChecks/p8-scientific495-span25-r01-seq-01'
READING=D/'Reviews/p8-retained499-training-01'
ARTIFACT=D/'Reviews/p8-cal-runtime508-artifact-01'
ARTIFACT_JOB=C/'p8-artifact508-job-01'
CLAIM=None
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MIB,GIB=1024**2,1024**3
ID='AxoneP8ScientificTrainCal.ContinuesCalibrationFromIndependentlyReadTrainingWithoutTrain'


def need(condition,reason):
    if not condition:raise ValueError('P8_Cal510_'+reason)


def record(path):
    path=Path(path);before=path.stat()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path,*path.parents)),'regular_file')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'changed_file')
    return dict(bytes=before.st_size,sha256=sha)


def read(path,maximum=MIB):
    need(0<Path(path).stat().st_size<=maximum,'bounded_metadata');return json.loads(Path(path).read_bytes())


def ref(path):return dict(path=str(path),**record(path))


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=8*MIB,'bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)


def blob(commit,name,repo=CACHE):
    done=subprocess.run([str(GIT),'-C',str(repo),'show',commit+':'+name],capture_output=True,timeout=60,creationflags=0x08000000)
    need(done.returncode==0 and 0<len(done.stdout)<=MIB,'published_git_blob');return done.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and job['returncode']==0 and job['all_processes_closed'] is True and job['descendants_terminated'] is False


def declaration():
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_cal510_source' and len(own['files'])==2,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        ast.parse(path.read_bytes(),filename=str(path))
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and p==dict(
        kind='axone_P8_retained510_Cal_only',schema_version=1,cases=[CASE],expected_test_ids=[ID],original_attempt='p8-scientific495-span25-r01-seq-01',
        original_training_physical_sha256='aa91496520451ad8e3741c35955429b1f7967cd5b33d8b8e3037608be5c4a20d',
        rest_physics_source=dict(bytes=537247,sha256='0d73a03e8d79f2275b9c27a412a1616fd744cee1187326a2607a8a0f483ebe69'),
        runtime_fingerprint='8ac2cb1013b10420c77243cd03cf9a247dc2a78023e245abd6a21c7956ddb610',
        artifact_proof=dict(bytes=1989,sha256='83d0fe0e389576f1e8ff493a2cbfdd90bdada7ae2980dc845e1f819f48686017'),
        compiler_allowed=False,Train_reexecution_allowed=False,Cal_execution_allowed=True,independent_Test_allowed=False,
        original_negative_preserved=True,full_P8_accepted=False,P7_results_required=False,automatic_native_retry_allowed=False,
        requires_previous503_504_nonexecution=True,
        explicit_unstarted_Cal_continuation=True,physical_Cal_sha256='621a326a3a03d365bb46f133bfe3d2a513d12fc8d81b0134066d5b2e252888f8',
        boundary506_proof=dict(bytes=2517,sha256='3a1afae927b3db0ee2a3b12fa8e4d7f6175e3c5fdb9095fc014578b9104bd735'),
        maximum_artifact_wait_seconds=3600,maximum_Cal_windows=51,maximum_Cal_root_samples=1530051,
        reserved_bytes=8*GIB,maximum_archive_bytes=8*GIB,maximum_archive_files=50000,
        native_limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=21600),
        primary_limits=dict(maximum_primary_bytes=6*GIB,maximum_log_bytes=64*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.)),
        'published_scope')
    entry=C/'p8-symmetric493-source-01/run-symmetric-native493.py'
    need(entry.read_bytes()==blob('9ef96f3613628b77903cb2b032f0034e4c5f8661',
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-symmetric493/run-symmetric-native493.py'),'qualified_native_lifecycle')
    constructor=load('P8_Cal510_retained493',entry);_,_,lifecycle,old=constructor.declaration()
    limits=dict(old);limits.update(native_limits=p['native_limits'],primary_limits=p['primary_limits'],reserved_bytes=p['reserved_bytes'],
        maximum_archive_bytes=p['maximum_archive_bytes'],maximum_archive_files=p['maximum_archive_files'])
    need(re.fullmatch('[a-z][a-z0-9-]{1,95}',ATTEMPT) and re.fullmatch('[a-z0-9_]+',CASE),'capacity_grammar')
    return own,p,lifecycle,limits


def previous_not_started(limits):
    observations=[]
    for number,error in [(503,'ImportError: attempted relative import with no known parent package'),
        (504,"ModuleNotFoundError: No module named 'Scripts.StructTrain.AxoneTimeLearner.durable_arbor_store_reading'")]:
        prior=C/('p8-cal'+str(number)+'-owner-01/result.json');result=read(prior)
        need(result['finished'] is True and result['complete'] is False and error in result['error'] and
            result['Train_reexecuted'] is result['independent_Test_executed'] is False,'original_loader_refusal')
        task_name='AX'+str(number)+'-P8-Retained-Cal-Only-n15-01'
        script="$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';$s=New-Object -ComObject 'Schedule.Service';$s.Connect();$t=$s.GetFolder('\\').GetTask('"+task_name+"');@{state=[int]$t.State;last_task_result=[int]$t.LastTaskResult;last_run_time=$t.LastRunTime.ToUniversalTime().ToString('o')}|ConvertTo-Json -Compress"
        done=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],capture_output=True,timeout=60,creationflags=0x08000000)
        need(done.returncode==0 and 0<len(done.stdout)<=16384,'actual_scheduler_terminal_query')
        task=json.loads(done.stdout);need(task['state']==3 and task['last_task_result']==1,'actual_task_ready_after_exit1')
        attempt='p8-cal'+str(number)+'-span25-r01-seq-01';uri=(Path(limits['capacity_registry'])/'capacity.sqlite3').resolve().as_uri()+'?mode=ro'
        with sqlite3.connect(uri,uri=True,timeout=10) as db:
            db.execute('PRAGMA query_only=ON')
            rows=db.execute('SELECT COUNT(*) FROM allocations WHERE attempt_id=?',(attempt,)).fetchone()[0]
        need(rows==0 and not (D/'NativeChecks'/attempt).exists() and not (C/('p8-cal'+str(number)+'-native-job-01')).exists() and
            not (D/'Reservations/MainDisk'/(attempt+'.json')).exists(),'affirmed_no_allocation_caseworker_or_Native')
        observations.append(dict(original_owner=ref(prior),actual_task_terminal=task,allocation_rows=rows))
    return dict(complete=True,attempts=observations,case_worker_created=False,Native_created=False,
        Train_or_Cal_performed=False,old_results_unchanged=True)


def artifact_ready(lifecycle):
    owner,result,identity,request=[read(path) for path in (ARTIFACT/'owner.json',ARTIFACT_JOB/'result.json',ARTIFACT_JOB/'owned-process.json',ARTIFACT_JOB/'request.json')]
    need(natural(owner) and owner==result and identity['pid']==11316 and
        identity['creation_filetime']==result['process_times']['creation_filetime']=='134413842152306607' and
        result['process_times']['exit_filetime']=='134413846191675599' and
        identity['job_name']==request['job_name']==result['job_name']=='Local\\AxoneWorker-168e6358-d8d0-494c-9704-c00e2ae4edbe',
        'closed508_runtime_admission')
    policy=read(OWN/'protocol.json');need(record(ARTIFACT/'verification.json')==policy['artifact_proof'],'exact_accepted508_proof')
    source=read(C/'p8-artifact508-source-01/source.json');proof=read(ARTIFACT/'verification.json')
    need(source['root_commit']=='2fe3ec73260418c213e7d806078882b7d5c9e7b6' and proof['producer_root']==source['root_commit'] and
        proof['producer_bin']==source['bin_commit'] and proof['complete'] is proof['finished'] is True and
        proof['materialized_git_blobs']==647 and proof['linked_objects']==96 and proof['new507_codegen_units']==1 and
        proof['reused_Evaluation489_objects']==1 and proof['repeated_codegen_units']==0 and ID in proof['required_linked_ids'] and
        proof['compiler_executed'] is proof['executable_invoked'] is proof['models_executed'] is proof['native_execution_allowed'] is False,
        'actual508_artifact_proof')
    manifest=lifecycle.bound(proof['runtime_manifest']);lifecycle.verify_runtime(manifest)
    need(manifest['runtime_fingerprint']==proof['runtime_fingerprint']==policy['runtime_fingerprint'] and manifest['build_flags']['compiled_test_root']==
        '7b1fb7cf99e6b243780e16aa1d9d0dc284d788f3' and manifest['build_flags']['Cal_continuation_without_Train']=='true','new507_runtime')
    for path,row in lifecycle.bound(proof['protected_inputs']).items():need(record(path)==row,'immutable508_artifact_input')
    return manifest


def continuation_boundary(lifecycle,limits,p,physical):
    base=D/'Reviews/p8-cal505-boundary506-01';verification=read(base/'verification.json');owner=read(base/'owner.json')
    need(record(base/'verification.json')==dict(bytes=641,sha256='384908b8bd8fa9b351eb9990b49852fb60974a377834640d67a13d565b2eaec9') and
        verification['complete'] is True and natural(owner) and owner==read(C/'p8-boundary506-job-01/result.json') and
        owner['process_times']['creation_filetime']=='134413833611163908' and owner['process_times']['exit_filetime']=='134413833639832226' and
        owner['job_name']=='Local\\AxoneWorker-dff21d67-4da3-4dec-ad05-c2bd3668a724','independently_closed506_zeroCal_reading')
    path=base/'unstarted-Cal505-proof.json';need(record(path)==p['boundary506_proof'] and verification['proof']==ref(path),'exact_zeroCal_proof')
    proof=read(path);need(proof['complete'] is proof['Cal_not_entered_proven'] is True and
        proof['Cal_windows']==proof['Cal_model_calculations']==0 and proof['original_first_claim_modified'] is False and
        proof['no_current_continuation_execution_authority'] is True and proof['actual_attempt']=='p8-cal505-span25-r01-seq-01' and
        proof['physical_Cal_sha256']==p['physical_Cal_sha256']==physical,'same_unstarted_physical_Cal_only')
    first=D/'PrimaryClaims/P8CalContinuations'/physical/'first-native-claim.json'
    need(proof['first_claim']==ref(first),'unchanged_original_first_Cal_claim');claim=read(first)
    need(claim['attempt_id']=='p8-cal505-span25-r01-seq-01' and claim['case_id']==CASE and
        claim['physical_execution_sha256']==physical and claim['automatic_native_retry_allowed'] is False,'original_no_automatic_retry_policy')
    old_pointer=proof['sealed_pointer'];need(record(old_pointer['path'])=={k:old_pointer[k] for k in ('bytes','sha256')},'unchanged_old_negative_pointer')
    with redirect_stdout(io.StringIO()):lifecycle.archive_sealer.verify(SimpleNamespace(data_root=D,archive_id=limits['archive_id'],
        maximum_bytes=limits['maximum_archive_bytes'],maximum_files=limits['maximum_archive_files'],verify_pointer=Path(old_pointer['path'])))
    for key in ('actual_Native_result','actual_case_owner','actual_failed_study','compiled_source'):
        row=proof[key];need(record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'unchanged_audited505_boundary_input')
    target=first.parent/'unstarted-cal-after505-continuation-01.json'
    need(not target.exists(),'explicit_continuation_already_consumed_no_replay')
    return ref(path),ref(first),target


def retained_training(lifecycle,p):
    entry=C/'p8-retained499-source-01/read-retained-training499.py'
    need(entry.read_bytes()==blob('df6f62d12387a08d412be85bdd1d75556ce70b5b',
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-retained499/read-retained-training499.py'),'qualified499_reader')
    reader=load('P8_Cal510_retained499',entry);condition,_,provenance=reader.provenance(lifecycle.archive_sealer)
    owner=read(READING/'owner.json');proof=read(READING/'verification.json')
    need(natural(owner) and owner==read(C/'p8-retained499-job-01/result.json') and owner['process_times']['creation_filetime']=='134413794592100992' and
        owner['process_times']['exit_filetime']=='134413794689019480' and owner['job_name']=='Local\\AxoneWorker-eb527752-1f82-4031-b1c3-b1b2de1492b2' and
        record(READING/'verification.json')==dict(bytes=1216,sha256='2f83b3cc0da0260748eaa58cc009a1f528cdf2b7b8bb411193c7bda53fc51a8a') and
        proof['complete'] is proof['Train_independently_read'] is proof['fresh_joint_independently_read'] is proof['closed_native_provenance_checked'] is True,
        'actual499_independent_Train_acceptance')
    source=READING/'rest-physics-source.json';need(record(source)==p['rest_physics_source'] and proof['rest_physics_source']==ref(source),'exact_rest_physics_source')
    saved=read(source);need(saved['original_case_id']==condition['id'] and saved['Train_reexecution_allowed'] is False and
        saved['Cal_continuation_execution_admitted'] is False and saved['original_sealed_pointer']==provenance['pointer'] and
        saved['original_case_record']==provenance['original_case'],'original_rest_lineage')
    base=C/'p8-retained499-source-01'
    for name in ('model_identity','framed_artifacts','joint_calibration_observation','durable_arbor_store_reading','p8_scientific_artifact_reading'):
        path=base/(name+'.py');workspace=('Scripts/StructTrain/TimeLearner/' if name=='model_identity' else 'Scripts/StructTrain/AxoneTimeLearner/')+name+'.py'
        need(path.read_bytes()==blob('df6f62d12387a08d412be85bdd1d75556ce70b5b',workspace),'qualified499_codec')
    identity=load('Scripts.StructTrain.TimeLearner.model_identity',base/'model_identity.py')
    for name in ('framed_artifacts','joint_calibration_observation','durable_arbor_store_reading'):
        load('Scripts.StructTrain.AxoneTimeLearner.'+name,base/(name+'.py'))
    artifact=load('P8_Cal510_actual_artifacts',base/'p8_scientific_artifact_reading.py')
    study=artifact.Study(ORIGINAL/'native-gate/native/P8ScientificTrainCal');report=study.json('training-report.json')
    need(report==study.summary['training_report'],'original_training_report')
    cal=condition['calibration_declaration']
    physical_cal={k:cal[k] for k in ('M','frequency_hz','end_tick','maximum_global_presentations','proposal_algorithm','response_algorithm','foil_sample_ids')}
    physical_cal['trials']=[{k:t[k] for k in ('sample_id','isi_s','source_ticks')} for t in cal['trials']]
    physical_cal['recipients']=[{k:r[k] for k in ('receiver_id','target_sample_id','minimum_threshold','maximum_threshold','response')} for r in cal['recipients']]
    physical=dict(kind='axone_p8_Cal_continuation_physical_case',schema_version=1,
        original_Train_physical_sha256=p['original_training_physical_sha256'],fingerprints=saved['fingerprints'],calibration=physical_cal)
    return condition,saved,report,identity.canonical_model_sha256(report),identity.canonical_model_sha256(physical),ref(source)


def case_worker(own,p,lifecycle,limits):
    global CLAIM
    OUT.mkdir(exist_ok=False);state=dict(kind='axone_server15_native_gate',schema_version=1,execution_scope='P8_retained_Train_Cal_only',
        expected_cases=1,selected_test_id=ID,execution_node='AQUA3060',complete=False,finished=False,native_launch_consumed=False,
        native_checks_passed=False,Train_reexecuted=False,calibration_requested=True,classification_requested=False,full_P8_accepted=False,scientific_verdict=None)
    slot=monitor=None
    try:
        save(OUT/'previous503-504-not-started.json',previous_not_started(limits))
        manifest=artifact_ready(lifecycle);condition,saved,report,report_sha,physical,source=retained_training(lifecycle,p)
        boundary,first,CLAIM=continuation_boundary(lifecycle,limits,p,physical);lifecycle.OUT=OUT;lifecycle.CLAIM=CLAIM
        slot=lifecycle.host_slot(limits,time.monotonic()+limits['maximum_host_wait_seconds']);artifact_ready(lifecycle)
        monitor=lifecycle.guard(limits);save(OUT/'resource-preflight.json',monitor.preflight())
        pool=lifecycle.DiskCapacity(limits['capacity_registry']);ticket=pool.reserve(ATTEMPT,CASE,limits['compiled_base_root'],p['reserved_bytes'],uuid.uuid4().hex)
        state['capacity_ticket']=ref(ticket);admitted=pool.admit(ticket,case_id=CASE,root_commit=limits['compiled_base_root'],storage_id=limits['archive_id'],minimum_bytes=p['reserved_bytes'])
        save(OUT/'original-training-report.json',report)
        grant=dict(kind='axone_p8_Cal_continuation_runtime_admission',schema_version=1,execution_case_id=CASE,original_case_id=condition['id'],
            original_case_record=saved['original_case_record'],independent_training_reading=saved['independent_training_reading'],original_sealed_pointer=saved['original_sealed_pointer'],
            rest_physics_source=source,training_report_sha256=report_sha,physical_Cal_sha256=physical,runtime_fingerprint=manifest['runtime_fingerprint'],
            resource_admission=admitted,Train_reexecution_allowed=False,Cal_execution_allowed=True,independent_Test_allowed=False,full_P8_accepted=False)
        grant.update(explicit_unstarted_Cal_continuation=True,unstarted_Cal505_proof=boundary,original_first_Cal_claim=first)
        save(OUT/'Cal-only-admission.json',grant)
        data=[dict(name='P8_private_train_cal_case',**saved['original_case_record']),dict(name='P8_receiver_reference',**{k:saved['P5_receiver_reference'][k] for k in ('path','bytes','sha256')}),
            dict(name='P8_retained_training_physics',**source),dict(name='P8_retained_training_report',**ref(OUT/'original-training-report.json')),
            dict(name='P8_Cal_continuation_admission',**ref(OUT/'Cal-only-admission.json'))]
        spec=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(ARTIFACT/'runtime.json'),source_root=str(SDK),expected_test_ids=[ID],
            maximum_wall_seconds=p['native_limits']['maximum_wall_seconds'],asan_options='',cooperative_runtime_capture=True,
            process_limits={k:p['native_limits'][k] for k in ('memory_bytes','maximum_processes')},worker_lock=str(D/'Locks/native-worker.lock'),artifact_directories={},data_inputs=data)
        need(lifecycle.supported_specification(spec),'supported_Cal_only_data_gate');lifecycle._filter_argument(spec);save(OUT/'gate-specification.json',spec)
        claim=dict(kind='axone_P8_explicit_unstarted_Cal_continuation',schema_version=1,physical_execution_sha256=physical,case_id=CASE,attempt_id=ATTEMPT,
            producer_root=own['root_commit'],runtime_fingerprint=manifest['runtime_fingerprint'],original_Train_attempt='p8-scientific495-span25-r01-seq-01',
            original_Train_negative_preserved=True,rest_physics_source=source,data_inputs=data,capacity_admission=admitted,
            Train_reexecution_allowed=False,automatic_native_retry_allowed=False,independent_Test_allowed=False,full_P8_accepted=False,
            original_first_Cal_claim=first,unstarted_Cal505_proof=boundary,explicit_continuation_of_unstarted_Cal=True)
        lifecycle.persist_claim(claim);lifecycle.copy_new(CLAIM,OUT/'continuation-claim.json');lifecycle.copy_new(first['path'],OUT/'first-native-claim.json')
        state.update(native_launch_consumed=True,first_claim_record=first,continuation_claim_record=ref(CLAIM),physical_Cal_sha256=physical,
            actual_Cal_admission=ref(OUT/'Cal-only-admission.json'),unstarted_Cal505_proof=boundary)
        gate=lifecycle.run_native_gate(OUT/'gate-specification.json',OUT/'native-gate',monitor=monitor,cancel_file=monitor.cancel)
        process=read(OUT/'native-gate/process/result.json');state.update(gate=gate,native_process=process)
        need(process['all_processes_closed'] is True and gate['validity']=='valid' and gate['assertion_status'] in ('passed','failed'),'actual_Native_closure')
        artifact_ready(lifecycle);retained_training(lifecycle,p)
        need(record(CLAIM)==record(OUT/'continuation-claim.json') and record(first['path'])==record(OUT/'first-native-claim.json'),'unchanged_first_and_continuation_claims')
        state.update(complete=True,native_checks_passed=gate['assertion_status']=='passed',source_runtime_unchanged=True,
            actual_post_Cal_export_exists=(OUT/'native-gate/native/P8ScientificCalContinuation/export-manifest.json').is_file(),independent_Cal_reading_complete=False)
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
    pointer=D/'Seals'/ATTEMPT/'pointer.archive.json';args=dict(data_root=D,archive_id=limits['archive_id'],maximum_bytes=limits['maximum_archive_bytes'],maximum_files=limits['maximum_archive_files'])
    with redirect_stdout(io.StringIO()):
        lifecycle.archive_sealer.seal(SimpleNamespace(**args,attempt=OUT,role='native',seal_id=ATTEMPT));lifecycle.archive_sealer.verify(SimpleNamespace(**args,verify_pointer=pointer))
    save(Path.cwd()/'verification.json',dict(complete=True,pointer=ref(pointer),independent_scientific_reading_complete=False));return 0


def preparation_worker(lifecycle,limits,p):
    state=dict(complete=False,models_executed=False,Native_started=False,reservations_created=False,Train_reexecuted=False)
    try:
        previous=previous_not_started(limits);manifest=artifact_ready(lifecycle)
        condition,saved,report,report_sha,physical,source=retained_training(lifecycle,p)
        boundary,first,target=continuation_boundary(lifecycle,limits,p,physical)
        state.update(complete=True,previous_unstarted_attempts=previous,original_case_id=condition['id'],runtime_fingerprint=manifest['runtime_fingerprint'],
            physical_Cal_sha256=physical,rest_physics_source=source,original_training_report_sha256=report_sha,
            full_reader_dependency_context_loaded=True,unstarted_Cal505_proof=boundary,original_first_Cal_claim=first,
            explicit_continuation_path=str(target))
    except Exception:state['error']=traceback.format_exc()
    save(Path.cwd()/'verification.json',state);return 0 if state['complete'] else 1


def main():
    own,p,lifecycle,limits=declaration()
    if sys.argv[1:]==['--case-worker']:return case_worker(own,p,lifecycle,limits)
    if sys.argv[1:]==['--seal']:return seal_worker(lifecycle,limits)
    if sys.argv[1:]==['--prepare-worker']:return preparation_worker(lifecycle,limits,p)
    need(not sys.argv[1:] and not OWNER.exists(),'first_Cal_only_controller');OWNER.mkdir()
    state=dict(complete=False,finished=False,Train_reexecuted=False,independent_Cal_reading_complete=False,independent_Test_executed=False,full_P8_accepted=False)
    api=load('P8_Cal510_bounded_query',OWN/'bounded_windows_job_membership.py')
    def run(arguments,output,memory_bytes,processes,seconds):
        observations=[]
        with lifecycle.OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=arguments,output=output,
            memory_bytes=memory_bytes,maximum_processes=processes,maximum_wall_seconds=seconds) as job:
            api.install(job,observations);closed=job.wait()
        save(output/'bounded-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False));return closed
    try:
        prepared=run(['--prepare-worker'],C/'p8-cal510-prepare-job-01',2*GIB,16,1800);state['preparation_job']=prepared
        preparation=read(C/'p8-cal510-prepare-job-01/verification.json')
        need(natural(prepared) and preparation['complete'] is True,'preparation_failed_before_reservation_or_Native')
        state['preparation']=ref(C/'p8-cal510-prepare-job-01/verification.json')
        closed=run(['--case-worker'],JOB,8*GIB,32,28800);state['native_job']=closed;save(OWNER/'native-job.json',closed)
        need(closed['all_processes_closed'],'case_job_still_open');result=read(OUT/'result.json');state['native_checks_passed']=result.get('native_checks_passed',False)
        sealed=run(['--seal'],C/'p8-cal510-seal-01',2*GIB,16,1800);state['seal_job']=sealed;need(natural(sealed),'seal_failed_Cal_preserved')
        seal=read(C/'p8-cal510-seal-01/verification.json');state['pointer']=seal['pointer']
        if result.get('capacity_ticket') is not None:
            ticket=lifecycle.bound(result['capacity_ticket']);pointer=lifecycle.bound(seal['pointer'])
            state['capacity_settlement']=lifecycle.DiskCapacity(limits['capacity_registry']).commit_closed(ticket['token'],pointer['total_bytes'],pointer);state['quantity_settled']=True
        need(natural(closed) and result['complete'] and result.get('native_checks_passed',False),'Cal_failed_no_automatic_replay')
        state.update(complete=True,acquisition_and_sealing_complete=True,actual_post_Cal_export_exists=result['actual_post_Cal_export_exists'],independent_reading_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
