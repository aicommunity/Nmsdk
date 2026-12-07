from tl_remote_api_20261130 import *
worker=r'''from pathlib import Path
import datetime,hashlib,json,os,shutil,sys,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);A=Path(q['actor']);O=B/'readbacks'/q['job_id'];D=B/'readbacks'/(q['job_id']+'-primary');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.prepared_physical_export import prepare_threshold,run as threshold_run
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job
from Scripts.StructTrain.TimeLearner.linux_physical_recognition_sequence import job_for
from Scripts.StructTrain.TimeLearner.physical_threshold_proposal import propose_physical_same_matrix_threshold
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.job_source_transport import TRANSPORT
from Scripts.StructTrain.TimeLearner.contained_process import inspect

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and hashlib.sha256((C/'patterns.json').read_bytes()).hexdigest()==q['patterns_sha256'];assert not O.exists()and not D.exists();patterns=load(C/'patterns.json');assert len(patterns)==8;started=time.monotonic();conversion=B/'readbacks'/q['source_conversion'];terminal=conversion/'terminal.json'
while not terminal.is_file():
 assert time.monotonic()-started<1800 and not(conversion/'failure.json').exists()and not(C/'cancel.request').exists();time.sleep(5)
source=load(terminal);assert source['execution']=='completed'and source['original_training_outcome']=='budget_exhausted'and source['native_conversion']['physical_roundtrip_verified'];source_record=file_record(terminal);base=Path(source['recognition_DATA']['path']);assert file_record(base)==source['recognition_DATA'];runtime=B/'requests'/q['source_Train']/'runtime.json';runtime_record=file_record(runtime);assert runtime_record['sha256']==q['runtime_sha256'];sdk=Path(q['sdk']);assert source_closure(sdk)==load(runtime)['source_closure'];before=_source_snapshot(A,q['actor_commit']);assert shutil.disk_usage(B).free>=q['minimum_free_bytes']+1024**3;O.mkdir();D.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));pool=Reservations.open_existing(B/'resource-reservations.sqlite3');phases=[];candidate=None
try:
 for phase in ['baseline','threshold','confirmation','frozen-test']:
  key=q['job_id']+'-'+phase;assert time.monotonic()-started<q['whole_wall_seconds']-4000 and shutil.disk_usage(B).free>=q['minimum_free_bytes'];write(O/(phase+'-started.json'),dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),phase=phase))
  if phase=='threshold':
   if candidate['status']!='candidate':break
   plan=dict(kind='timelearner_prepared_physical_threshold_plan',schema_version=1,source_data=file_record(base),runtime_manifest=runtime_record,sdk_source=str(sdk),python_source=str(A),controls=str(B/'requests'/key),inputs=str(B/'readbacks'/(key+'-inputs')),output=str(B/'readbacks'/key),job_id=key,threshold=candidate['threshold']);write(O/'threshold-plan.json',plan);prepare_threshold(O/'threshold-plan.json');K=Path(plan['controls']);spec=load(K/'specification.json');spec['disk']['minimum_free_bytes']=q['minimum_free_bytes'];(K/'specification.json').write_text(json.dumps(spec,indent=2)+chr(10));(K/'.gitattributes').write_bytes(b'* -text'+bytes([10]));import subprocess
   for args in [['init','-q'],['add','.'],['-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm','Actual stopped C-On model threshold candidate; native confirmation required']]:subprocess.run(['git','-C',str(K),*args],check=True,capture_output=True)
   threshold_run(K);t=load(Path(plan['output'])/'terminal.json');assert t['physical_roundtrip_verified']and not t['calibration_confirmed'];active=Path(plan['output'])/'native/model.json';phases.append(dict(phase=phase,native_terminal=t,physical_DATA=file_record(active)));continue
  data=base if phase=='baseline'else active;data_record=file_record(data);model=load(data);job=job_for(dict(q=dict(job_id=q['job_id'],patterns=patterns)),phase,model);jp=O/(phase+'-job.json');write(jp,job);out=D/phase;lease=pool.reserve(key,[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(sdk,'read'),(Path(load(runtime)['executable']['path']).parent,'read'),(data.parent,'read'),(O,'write'),(out,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=12*1024**3,disk_bytes=512*1024**2));write(O/(phase+'-reservation.json'),lease);last=[0.]
  def monitor(state=None):
   if time.monotonic()-last[0]<2:return
   last[0]=time.monotonic();assert time.monotonic()-started<q['whole_wall_seconds']-120 and not(C/'cancel.request').exists()and shutil.disk_usage(B).free>=q['minimum_free_bytes']and (0 if not out.exists()else _allocated_output_bytes(out))<=384*1024**2;pool.heartbeat(lease['token'],ttl_seconds=600)
  try:
   r=run_job('physical-model-evaluate',jp,data,runtime,out,3600,process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=8*1024**3,tasks=64,cooperative_capture=True),job_source_transport=TRANSPORT,monitor=monitor);assert r['execution']=='completed'and r['validity']=='valid'and r['analysis']['frozen_model_verified']and len(r['analysis']['metrics']['trials'])==8 and file_record(data)==data_record and inspect(out/'process/contained')['all_processes_closed'];phase_result=dict(phase=phase,execution='completed',counts=r['analysis']['metrics']['pooled_counts'],model_revision=model['model_revision'],threshold=audit_physical_model_data(model,frozen=True)['effective_threshold'],native_execution=file_record(out/'native/execution.json'),complete_windows=8,frozen_model_verified=True)
   if phase=='baseline':candidate=propose_physical_same_matrix_threshold(out/'native',job,model);write(O/'threshold-proposal.json',candidate);phase_result['proposal']=candidate
   write(O/(phase+'-result.json'),phase_result);phases.append(phase_result)
  finally:
   if not(out/'process/contained/request.json').exists()or inspect(out/'process/contained')['all_processes_closed']:pool.release(lease['token'],note='C-On actual recognition phase closed; original stopped training status retained.')
 assert file_record(terminal)==source_record and file_record(runtime)==runtime_record and _source_snapshot(A,q['actor_commit'])==before;write(O/'result.json',dict(source_conversion=source_record,source_model_data=source['recognition_DATA'],phases=phases,protocol='historical_same_matrix',independent_holdout=False,new_Train=False,training_certificate_transferred=False,scientific_verdict=None));write(O/'terminal.json',dict(execution='completed',result=file_record(O/'result.json'),original_training_outcome='budget_exhausted',same_matrix=True,independent_holdout=False,new_Train=False,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),new_Train=False,no_automatic_native_retry=True));raise
'''
for ip,b,src,sdk,floor in [('17','/media/user/Data/TimeLearnerRefactor','branch-nsgen-con-m40-20261130-r2','/media/user/Data/TimeLearnerRefactor/source-Linux-window2-build-agent-20261129',16),('12','/home/user/Nmsdk-experiments','classic-nsgen-con-jump12-20261130-r2','/home/user/Nmsdk-operators/observer-recorded-phase-Pulse0d-20261130',32)]:
 j='COn-same-matrix-recognition-'+ip+'-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();ast.parse(worker);(D/'worker.py').write_text(worker,'utf8');(D/'patterns.json').write_bytes((T/'jump12-gen-ns-pair-test-20261130-controls/patterns.json').read_bytes());read="from pathlib import Path\nimport json,hashlib\np=Path("+repr(b+'/requests/'+src+'/runtime.json')+");print(json.dumps(dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest())))";rr=remote('COn-runtime-test-read-'+ip,ip,read);q=dict(job_id=j,unit='timelearner-'+j,base=b,actor=b+'/operators/count-C-factor-87cb3f4e-20261130',actor_commit='87cb3f4e1d7f8286aa27229840fc3d11bac8b8c2',source_Train=src,source_conversion=f'COn-native-recognition-{ip}-20261130-r2',runtime_sha256=rr['sha256'],sdk=sdk,minimum_free_bytes=floor*1024**3,whole_wall_seconds=16000,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),patterns_sha256=hashlib.sha256((D/'patterns.json').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(ip,control_dispatch(ip,b,j,D,memory=2*1024**3,wall=16500))
