"""Read all retained495 Train/fresh joint after its Cal-boundary refusal.

No compiler, Native, retraining, thresholds or Test. Preserve original sealed
failure; produce rest-physics source only after independent primary reading.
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
import traceback
from types import SimpleNamespace

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=C.parent/'nmsdk-axone-timelearner'
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
OWN=C/'p8-retained499-source-01'
OUT=D/'Reviews/p8-retained499-training-01'
JOB=C/'p8-retained499-job-01'
ATTEMPT='p8-scientific495-span25-r01-seq-01'
PRIMARY=D/'NativeChecks'/ATTEMPT
WINDOW=PRIMARY/'native-gate/native/P8ScientificTrainCal'
CLAIM=D/'PrimaryClaims/P8PrivateTrainCal/aa91496520451ad8e3741c35955429b1f7967cd5b33d8b8e3037608be5c4a20d/first-native-claim.json'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MIB,GIB=1024**2,1024**3


def need(condition,reason):
    if not condition:raise ValueError('P8_retained499_'+reason)


def record(path):
    path=Path(path);before=path.stat()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path,*path.parents)),'regular_file')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'changed_file')
    return dict(bytes=before.st_size,sha256=sha)


def read(path,maximum=MIB):
    need(0<Path(path).stat().st_size<=maximum,'bounded_metadata');return json.loads(Path(path).read_bytes())


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=8*MIB and Path(path).parent==OUT,'own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)


def blob(commit,name,repo=CACHE):
    done=subprocess.run([str(GIT),'-C',str(repo),'show',commit+':'+name],capture_output=True,timeout=60,creationflags=0x08000000)
    need(done.returncode==0 and 0<len(done.stdout)<=MIB,'published_git_blob');return done.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job,code=0):
    return job['execution']==('completed' if code==0 else 'process_error') and job['validity']=='valid' and type(job['returncode']) is int and job['returncode']==code and job['all_processes_closed'] is True and job['descendants_terminated'] is False


def declaration():
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_retained499_source' and len(own['files'])==17,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        ast.parse(path.read_bytes(),filename=str(path))
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    link=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(link.returncode==0 and link.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and p==dict(
        kind='axone_P8_retained499_training_reading',schema_version=1,actual_parent_attempt=ATTEMPT,
        expected_train_windows=14,expected_fresh_joint_windows=1,expected_original_Native_returncode=1,
        expected_original_failure='invalid_axone_arbor_source: explicit quiescent Reset required',
        original_negative_preserved=True,Train_reexecution_allowed=False,Cal_execution_allowed=False,
        native_cold_reconstruction_allowed=False,independent_Test_allowed=False,models_allowed=False,
        compiler_allowed=False,full_P8_accepted=False,maximum_output_bytes=256*MIB,
        limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)),'published_scope')
    return own,p


def provenance(sealer):
    own=read(C/'p8-scientific495-owner-01/result.json');case=read(PRIMARY/'result.json')
    need(own['finished'] is True and own['complete'] is False and own['native_checks_passed'] is False and
        own['quantity_settled'] is True and own['capacity_settlement']['exceeded_reservation'] is False and
        own['capacity_settlement']['over_capacity'] is False and case['complete'] is True and case['native_checks_passed'] is False,
        'original_negative_and_closed_quantity')
    need(natural(own['native_job']) and natural(own['seal_job']),'original_closed_case_and_seal_jobs')
    actors=[(C/'p8-scientific495-native-job-01',17904,'134413740624010379','134413789059116968',
        'Local\\AxoneWorker-6cf81661-1c72-4504-8912-7f4568e75989',0),
        (PRIMARY/'native-gate/process',4892,'134413740863653511','134413788832430468',
        'Local\\TimeLearner-032222ab-043a-44f9-97fa-0cc4be785c55',1)]
    for root,pid,created,exited,job,code in actors:
        closed,identity,request=[read(root/member) for member in ('result.json','owned-process.json','request.json')]
        need(natural(closed,code) and identity['pid']==pid and identity['creation_filetime']==closed['process_times']['creation_filetime']==created and
            closed['process_times']['exit_filetime']==exited and identity['job_name']==closed['job_name']==request['job_name']==job,
            'exact_original_actor_closed')
    need(case['native_process']==read(PRIMARY/'native-gate/process/result.json') and case['gate']['assertion_status']=='failed' and
        case['gate']['validity']=='valid','actual_native_assertion_refusal')
    condition=read(PRIMARY/'runtime-case.json');need(record(PRIMARY/'runtime-case.json')==dict(bytes=36034,
        sha256='7f59257d3c537c1b59ef84d9e7c46fb16e2421786fc020ddb8daf628078440a9'),'actual_condition')
    claim=read(CLAIM);spec=read(PRIMARY/'gate-specification.json');need(record(CLAIM)==record(PRIMARY/'first-native-claim.json') and
        claim['physical_execution_sha256']=='aa91496520451ad8e3741c35955429b1f7967cd5b33d8b8e3037608be5c4a20d' and
        claim['case_id']==condition['id'] and claim['attempt_id']==ATTEMPT and claim['automatic_native_retry_allowed'] is False and
        claim['runtime_fingerprint']==read(PRIMARY/'native-gate/process/owned-process.json')['runtime_fingerprint']==
        '7378aa812719cf1d0f5346555c9ed8b24eb86dd5fa53d591e283b66aabd5c18c' and
        claim['data_inputs']==spec['data_inputs'] and type(spec['data_inputs']) is list and
        [r['name'] for r in spec['data_inputs']]==['P8_private_train_cal_case','P8_receiver_reference'],
        'permanent_claim_runtime_and_no_Test_to_Train')
    for row in spec['data_inputs']:need(record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'actual_immutable_native_input')
    need(Path(spec['data_inputs'][0]['path']).read_bytes()==(PRIMARY/'runtime-case.json').read_bytes(),
        'native_consumed_exact_case')
    path=D/'Seals'/ATTEMPT/'pointer.archive.json';need(own['pointer']==dict(path=str(path),**record(path)),'actual_sealed_pointer')
    args=SimpleNamespace(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=path,
        maximum_bytes=8*GIB,maximum_files=50000)
    with redirect_stdout(io.StringIO()):sealer.verify(args)
    return condition,args,dict(complete=True,original_Native_natural_exit_code=1,original_Native_seconds=case['native_process']['wall_seconds'],
        exact_closed_actors=2,seal_and_capacity_settlement_checked=True,original_case=dict(path=str(PRIMARY/'runtime-case.json'),**record(PRIMARY/'runtime-case.json')),
        pointer=dict(path=str(path),**record(path)),runtime_fingerprint=claim['runtime_fingerprint'],Train_replayed=False)


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,Train_replayed=False,
        original_TrainCal_negative_preserved=True,Cal_performed=False,independent_Test_performed=False,full_P8_accepted=False)
    try:
        own,p=declaration();sys.path.insert(0,str(SDK));sys.path.insert(0,str(OWN))
        load('Scripts.StructTrain.TimeLearner.model_identity',OWN/'model_identity.py')
        for name in ('joint_calibration_observation','joint_calibration_series','framed_artifacts','durable_arbor_store_reading',
                     'native_threshold_proposal_reading','native23_calibration_reading','durable_store_case_reading'):
            load('Scripts.StructTrain.AxoneTimeLearner.'+name,OWN/(name+'.py'))
        for name in ('native_evidence','probe_diagnostics'):load('Scripts.StructTrain.TimeLearner.'+name,OWN/(name+'.py'))
        for name in ('p8_scientific_artifact_reading','p8_streaming_calibration_reading','p8_scientific_dense_reading'):load(name,OWN/(name+'.py'))
        parent=load('p8_scientific_parent_reading',OWN/'p8_scientific_parent_reading.py');sealer=load('P8_retained499_sealer',OWN/'Seal-Server15Attempt.py')
        condition,args,bound=provenance(sealer);save(OUT/'original-provenance.json',bound)
        reading,reconstruction=parent.read_retained_training(WINDOW,condition,OUT)
        need(reading['training']['windows']==14 and reading['fresh_joint']['windows']==1,'complete_retained_actual_capture')
        save(OUT/'training-reading.json',reading);reconstruction['independent_training_reading']=dict(path=str(OUT/'training-reading.json'),**record(OUT/'training-reading.json'))
        reconstruction['original_sealed_pointer']=bound['pointer'];reconstruction['original_case_record']=bound['original_case']
        reconstruction['P5_receiver_reference']=read(PRIMARY/'gate-specification.json')['data_inputs'][1]
        save(OUT/'rest-physics-source.json',reconstruction)
        with redirect_stdout(io.StringIO()):sealer.verify(args)
        need(sum(path.stat().st_size for path in OUT.rglob('*') if path.is_file())<=p['maximum_output_bytes'],'whole_output_budget')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            Train_independently_read=True,fresh_joint_independently_read=True,closed_native_provenance_checked=True,
            training_outcomes=reading['training']['receiver_outcomes'],dense_scalars=reading['training']['dense_scalars'],
            rest_physics_source=dict(path=str(OUT/'rest-physics-source.json'),**record(OUT/'rest-physics-source.json')),
            native_cold_reconstruction_performed=False,native_archive_export_performed=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_retained_training_reading');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_retained499_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
