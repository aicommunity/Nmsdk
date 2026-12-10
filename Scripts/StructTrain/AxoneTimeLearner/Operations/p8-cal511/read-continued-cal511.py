"""Independently join closed Cal510 to accepted retained Train499.

No models, compiler, claim, reservation, Train or Test. A refusal here never
authorizes replay of physical Cal. Read all actual images and primary samples.
"""
import ast
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace
import xml.etree.ElementTree as ET

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=C.parent/'nmsdk-axone-timelearner'
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
OWN=C/'p8-cal511-source-01'
OUT=D/'Reviews/p8-continued-cal511-reading-01'
JOB=C/'p8-cal511-job-01'
ATTEMPT='p8-cal510-span25-r01-seq-01'
PRIMARY=D/'NativeChecks'/ATTEMPT
OWNER=C/'p8-cal510-owner-01'
WINDOW=PRIMARY/'native-gate/native/P8ScientificCalContinuation'
CASE='p8cal_span25_r01_same_o7_uniform_managed_seq'
ID='AxoneP8ScientificTrainCal.ContinuesCalibrationFromIndependentlyReadTrainingWithoutTrain'
PHYSICAL='621a326a3a03d365bb46f133bfe3d2a513d12fc8d81b0134066d5b2e252888f8'
SOURCE510='3eaad5de902e2fcc33b149fbf6229f2e43435b93'
RUNTIME='8ac2cb1013b10420c77243cd03cf9a247dc2a78023e245abd6a21c7956ddb610'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MIB,GIB=1024**2,1024**3


def need(condition,reason):
    if not condition:raise ValueError('P8_Cal511_'+reason)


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
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    need(len(raw)<=8*MIB and Path(path).parent==OUT,'own_bounded_metadata')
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
    need(own['kind']=='axone_P8_cal511_source' and len(own['files'])==17,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        ast.parse(path.read_bytes(),filename=str(path))
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    link=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(link.returncode==0 and link.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and p==dict(
        kind='axone_P8_continued_Cal511_independent_reading',schema_version=1,actual_parent_attempt=ATTEMPT,
        producer510_root=SOURCE510,physical_Cal_sha256=PHYSICAL,runtime_fingerprint=RUNTIME,
        requires_accepted_Train499=True,requires_accepted_zeroCal506=True,requires_explicit_continuation510=True,
        expected_native_pid=3808,expected_native_creation_filetime='134413856905328770',
        expected_native_job='Local\\TimeLearner-625d02b4-5f7f-46d6-8e63-dffd32b32e0b',
        maximum_Cal_windows=51,maximum_Cal_root_samples=1530051,maximum_wait_seconds=32400,
        models_allowed=False,compiler_allowed=False,new_claim_allowed=False,Train_reexecution_allowed=False,
        Cal_execution_allowed=False,independent_Test_allowed=False,full_P8_accepted=False,
        maximum_output_bytes=256*MIB,limits=dict(memory_bytes=4*GIB,maximum_processes=16,maximum_wall_seconds=36000)),
        'published_scope')
    entry=C/'p8-cal510-source-01/run-retained-cal510.py'
    need(entry.read_bytes()==blob(SOURCE510,'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-cal510/run-retained-cal510.py'),'actual510_controller')
    retained=load('P8_Cal511_qualified510',entry);_,policy,lifecycle,limits=retained.declaration()
    return own,p,retained,policy,lifecycle,limits


def wait_finished(seconds):
    deadline=time.monotonic()+seconds
    while True:
        path=OWNER/'result.json'
        if path.is_file():
            state=read(path)
            if state['finished'] is True:return state
        need(time.monotonic()<deadline,'closed_parent_wait_exhausted_no_replay_authority')
        time.sleep(2)


def actor(root,pid,created,job):
    result,identity,request=[read(root/name) for name in ('result.json','owned-process.json','request.json')]
    need(natural(result) and identity['pid']==pid and identity['creation_filetime']==result['process_times']['creation_filetime']==created and
        result['process_times']['exit_filetime'].isdigit() and int(result['process_times']['exit_filetime'])>int(created) and
        identity['job_name']==request['job_name']==result['job_name']==job,'actual_exact_actor_closed')
    return result


def provenance(retained,policy,lifecycle,limits,p):
    manifest=retained.artifact_ready(lifecycle)
    condition,rest,report,report_sha,physical,source=retained.retained_training(lifecycle,policy)
    need(physical==PHYSICAL,'same_retained_Train_Cal_physical_key')
    owner=read(OWNER/'result.json');case=read(PRIMARY/'result.json')
    need(owner['finished'] is owner['complete'] is owner['acquisition_and_sealing_complete'] is owner['native_checks_passed'] is True and
        owner['quantity_settled'] is True and owner['capacity_settlement']['exceeded_reservation'] is False and
        owner['capacity_settlement']['over_capacity'] is False and owner['Train_reexecuted'] is owner['independent_Test_executed'] is False and
        case['complete'] is case['finished'] is case['native_checks_passed'] is case['native_launch_consumed'] is True,
        'closed_acquisition_seal_and_quantity')
    need(natural(owner['preparation_job']) and natural(owner['seal_job']),'actual_preparation_and_seal_closure')
    preparation=lifecycle.bound(owner['preparation'])
    need(preparation['complete'] is True and preparation['models_executed'] is preparation['Native_started'] is
        preparation['reservations_created'] is preparation['Train_reexecuted'] is False,'preparation_without_execution')
    case_closed=actor(C/'p8-cal510-native-job-01',2972,'134413856766582452','Local\\AxoneWorker-e1647dc5-1ce4-4be6-82ad-8fd47be797eb')
    native=actor(PRIMARY/'native-gate/process',p['expected_native_pid'],p['expected_native_creation_filetime'],p['expected_native_job'])
    need(case_closed==owner['native_job']==read(PRIMARY/'whole-worker-job.json') and native==case['native_process'] and
        case['gate']['assertion_status']=='passed' and case['gate']['validity']=='valid','actual_Native_success_and_case_closure')
    xml=list(ET.parse(PRIMARY/'native-gate/native.xml').iter('testcase'))
    need(len(xml)==1 and xml[0].get('classname')+'.'+xml[0].get('name')==ID and
        not list(xml[0].iter('failure')) and not list(xml[0].iter('skipped')),'only_selected_actual_native_entry')
    first=D/'PrimaryClaims/P8CalContinuations'/physical/'first-native-claim.json'
    continuation=first.parent/'unstarted-cal-after505-continuation-01.json'
    need(ref(first)==case['first_claim_record'] and ref(continuation)==case['continuation_claim_record'] and
        record(first)==record(PRIMARY/'first-native-claim.json') and record(continuation)==record(PRIMARY/'continuation-claim.json'),
        'original_first_and_explicit_continuation_immutable')
    claim=read(continuation);grant=read(PRIMARY/'Cal-only-admission.json');spec=read(PRIMARY/'gate-specification.json')
    proof_path=D/'Reviews/p8-cal505-boundary506-01/unstarted-Cal505-proof.json'
    need(record(proof_path)==policy['boundary506_proof'] and claim['unstarted_Cal505_proof']==grant['unstarted_Cal505_proof']==ref(proof_path),
        'same_accepted_zeroCal_proof')
    proof=read(proof_path);verification=proof_path.parent/'verification.json';zero_owner=read(proof_path.parent/'owner.json')
    need(record(verification)==dict(bytes=641,sha256='384908b8bd8fa9b351eb9990b49852fb60974a377834640d67a13d565b2eaec9') and
        read(verification)['proof']==ref(proof_path) and natural(zero_owner) and zero_owner==read(C/'p8-boundary506-job-01/result.json') and
        zero_owner['process_times']['creation_filetime']=='134413833611163908' and zero_owner['process_times']['exit_filetime']=='134413833639832226' and
        zero_owner['job_name']=='Local\\AxoneWorker-dff21d67-4da3-4dec-ad05-c2bd3668a724' and
        proof['complete'] is proof['Cal_not_entered_proven'] is True and proof['Cal_windows']==proof['Cal_model_calculations']==0 and
        proof['physical_Cal_sha256']==physical and proof['first_claim']==ref(first) and proof['original_first_claim_modified'] is False,
        'independently_accepted_unstarted_original_Cal')
    for key in ('actual_Native_result','actual_case_owner','actual_failed_study','compiled_source'):
        row=proof[key];need(record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'unchanged_audited505_evidence')
    args=dict(data_root=D,archive_id=limits['archive_id'],maximum_bytes=limits['maximum_archive_bytes'],maximum_files=limits['maximum_archive_files'])
    need(record(proof['sealed_pointer']['path'])=={k:proof['sealed_pointer'][k] for k in ('bytes','sha256')},'unchanged505seal')
    with redirect_stdout(io.StringIO()):lifecycle.archive_sealer.verify(SimpleNamespace(**args,verify_pointer=Path(proof['sealed_pointer']['path'])))
    need(claim['kind']=='axone_P8_explicit_unstarted_Cal_continuation' and claim['schema_version']==1 and
        claim['producer_root']==SOURCE510 and claim['attempt_id']==ATTEMPT and claim['case_id']==CASE and
        claim['physical_execution_sha256']==case['physical_Cal_sha256']==grant['physical_Cal_sha256']==physical and
        claim['runtime_fingerprint']==grant['runtime_fingerprint']==manifest['runtime_fingerprint']==RUNTIME and
        claim['original_first_Cal_claim']==grant['original_first_Cal_claim']==ref(first) and
        claim['explicit_continuation_of_unstarted_Cal'] is grant['explicit_unstarted_Cal_continuation'] is True and
        claim['Train_reexecution_allowed'] is claim['automatic_native_retry_allowed'] is claim['independent_Test_allowed'] is False,
        'explicit_one_physical_Cal_authority_not_new_first_claim')
    need(claim['data_inputs']==spec['data_inputs'] and [r['name'] for r in spec['data_inputs']]==[
        'P8_private_train_cal_case','P8_receiver_reference','P8_retained_training_physics','P8_retained_training_report','P8_Cal_continuation_admission'],
        'only_published_five_inputs_no_Test')
    for row in spec['data_inputs']:need(record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'unchanged_native_data_input')
    need({k:spec['data_inputs'][0][k] for k in ('path','bytes','sha256')}==rest['original_case_record'] and
        {k:spec['data_inputs'][2][k] for k in ('path','bytes','sha256')}==source and
        read(spec['data_inputs'][3]['path'])==report and Path(spec['data_inputs'][4]['path'])==PRIMARY/'Cal-only-admission.json' and
        grant['training_report_sha256']==report_sha and grant['resource_admission']==claim['capacity_admission'] and
        grant['resource_admission']['ticket']==lifecycle.bound(case['capacity_ticket']) and
        case['actual_Cal_admission']==ref(PRIMARY/'Cal-only-admission.json'),'exact_Train_source_and_fresh_resource_ticket')
    need(spec['expected_test_ids']==[ID] and Path(spec['runtime_manifest'])==retained.ARTIFACT/'runtime.json' and
        read(PRIMARY/'native-gate/process/owned-process.json')['runtime_fingerprint']==RUNTIME,'native_consumed_accepted_runtime')
    execution=read(PRIMARY/'execution-source.json');need(execution==read(retained.OWN/'source.json') and execution['root_commit']==SOURCE510 and
        (PRIMARY/'execution-protocol.json').read_bytes()==(retained.OWN/'protocol.json').read_bytes(),'actual_published510_execution_source')
    for row in execution['files']:need(record(PRIMARY/('execution-'+row['name']))=={k:row[k] for k in ('bytes','sha256')},'actual_immutable510_entry_and_helper')
    pointer=D/'Seals'/ATTEMPT/'pointer.archive.json';need(owner['pointer']==ref(pointer),'actual_current_whole_sealed_pointer')
    with redirect_stdout(io.StringIO()):lifecycle.archive_sealer.verify(SimpleNamespace(**args,verify_pointer=pointer))
    return condition,rest,report,dict(complete=True,original_Train499_acceptance_reused=True,original495_and505_negatives_preserved=True,
        independent_zeroCal506_bound=True,original_first_claim=ref(first),explicit_continuation=ref(continuation),
        accepted_runtime_fingerprint=RUNTIME,exact_closed_actors=2,Native_seconds=native['wall_seconds'],
        whole_seal_and_quantity_settlement_checked=True,pointer=ref(pointer),Train_reexecuted=False,models_executed=False)


def reader_context():
    sys.path.insert(0,str(SDK));sys.path.insert(0,str(OWN))
    load('Scripts.StructTrain.TimeLearner.model_identity',OWN/'model_identity.py')
    for name in ('joint_calibration_observation','joint_calibration_series','framed_artifacts','durable_arbor_store_reading',
                 'native_threshold_proposal_reading','native23_calibration_reading','durable_store_case_reading'):
        load('Scripts.StructTrain.AxoneTimeLearner.'+name,OWN/(name+'.py'))
    for name in ('native_evidence','probe_diagnostics'):load('Scripts.StructTrain.TimeLearner.'+name,OWN/(name+'.py'))
    for name in ('p8_scientific_artifact_reading','p8_streaming_calibration_reading','p8_scientific_dense_reading'):load(name,OWN/(name+'.py'))
    return load('p8_scientific_parent_reading',OWN/'p8_scientific_parent_reading.py')


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,new_claim_created=False,
        Train_reexecuted=False,Cal_reexecuted=False,independent_Test_executed=False,full_P8_accepted=False)
    try:
        own,p,retained,policy,lifecycle,limits=declaration();wait_finished(p['maximum_wait_seconds'])
        condition,rest,report,bound=provenance(retained,policy,lifecycle,limits,p);save(OUT/'closed-provenance.json',bound)
        parent=reader_context();reading=parent.read_continued_cal(WINDOW,condition,rest,report)
        need(0<reading['calibration']['windows']<=p['maximum_Cal_windows'],'complete_declared_Cal_windows')
        save(OUT/'Cal-reading.json',reading)
        _,_,_,after=provenance(retained,policy,lifecycle,limits,p);need(after==bound,'unchanged_provenance_after_complete_reading')
        need(sum(path.stat().st_size for path in OUT.rglob('*') if path.is_file())<=p['maximum_output_bytes'],'whole_output_budget')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],closed_provenance_checked=True,
            actual_reconstruction_independently_read=True,all_Cal_primary_independently_read=True,
            calibration=reading['calibration'],Cal_dense_scalars=reading['Cal_dense_scalars'],actual_export_and_freeze_checked=True,
            reading=ref(OUT/'Cal-reading.json'),native_XML_roundtrip_attested=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_independent_reading');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    p=read(OWN/'protocol.json');limits=p['limits'];observations=[]
    api=load('P8_Cal511_bounded_query',OWN/'bounded_windows_job_membership.py')
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,**limits) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
