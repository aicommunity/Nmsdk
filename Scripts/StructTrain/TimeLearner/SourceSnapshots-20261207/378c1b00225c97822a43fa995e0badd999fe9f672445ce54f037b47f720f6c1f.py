from tl_remote_api_20261130 import *
j='Elder-closed-quota-six-full-primary-audit-20261130';D=T/(j+'-controls');D.mkdir();old=json.loads((T/'timelearner-cold-mode-matrix-controls-fr1392/request.json').read_bytes());w=r'''from pathlib import Path
import json,os,sys,time,threading,traceback,hashlib,shutil,gc,datetime
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/timelearner-refactor');M=B/'readbacks'/q['job_id'];data=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');O=data/'experiments/timelearner'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
assert file_record(C/'worker.py')['sha256']==q['worker_sha256'];assert not M.exists()and not O.exists();assert data.resolve(strict=True)==data and load(data/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3';assert shutil.disk_usage(B).free>=2*1024**3 and shutil.disk_usage(data).free>=32*1024**3
matrix=load(Path(q['matrix_request']));source=Path(matrix['output']);oldM=Path(matrix['metadata']);terminal=load(oldM/'terminal.json');assert terminal['execution']=='completed'and terminal['all_owned_native_groups_closed']and terminal['source_namespaces_unchanged'];assert len(terminal['cases'])==6
oldowner=load(oldM/'owner.json');proc=Path('/proc')/str(oldowner['pid']);assert not proc.exists()or proc.joinpath('stat').read_text().rsplit(')',1)[1].split()[19]!=str(oldowner['start_ticks'])
pool=Reservations.open_existing(Path(matrix['registry']));volume=Reservations.open_existing(Path(matrix['volume_registry']));assert pool.inspect()['reserved']['slots']==0
lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(source,'read'),(oldM,'read'),(M,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=10*1024**3,disk_bytes=32*1024**2));vol=None;stop=threading.Event();errors=[];thread=None
try:
 vol=volume.reserve(q['job_id']+'-data',[dict(path=str(O),access='write')],ttl_seconds=600,demands=dict(disk_bytes=512*1024**2));M.mkdir();O.mkdir();write(M/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));write(M/'output.json',dict(path=str(O),source=str(source),new_native_model_calls=0));before=_source_snapshot(A,q['actor_commit']);original_terminal=file_record(oldM/'terminal.json');write(O/'original-matrix-terminal-binding.json',original_terminal)
 def guard():
  assert not errors and not(C/'cancel.request').exists();assert shutil.disk_usage(B).free>=2*1024**3 and shutil.disk_usage(data).free>=32*1024**3;assert _allocated_output_bytes(M)<=32*1024**2 and _allocated_output_bytes(O)<=512*1024**2;assert file_record(oldM/'terminal.json')==original_terminal;pool.heartbeat(lease['token'],ttl_seconds=600);volume.heartbeat(vol['token'],ttl_seconds=600)
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start();results=[]
 for row in terminal['cases']:
  name=row['case'];p=source/(name+'-train');N=p/'native';assert name in q['expected_cases'];closed=inspect(p/'process/contained');assert closed['all_processes_closed'];job=load(p/'job.json');assert job['sha256']==row['native_execution']['job_sha256'];files=[p/'job.json',N/'execution.json',N/'train_stopped_summary.json',N/'train_stopped_state.json'];bound={f.name:file_record(f)for f in files};pending=M/'progress.pending';write(pending,dict(stage='full-closed-primary-audit',case=name,completed=len(results),new_native_model_calls=0));os.replace(pending,M/'progress.json');result=audit_execution('train',N,job);assert result['training_outcome']==row['native_execution']['training_outcome'];write(O/(name+'-production-audit.json'),result);del result;gc.collect();s=load(N/'train_stopped_summary.json');h=s['historical_summary'];r=dict(case=name,training_outcome=s['outcome'],reason=s['reason'],model_revision=s['actual_model_revision'],model_epoch=s['model_epoch'],parameters=s['parameters'],counters=h.get('composite_counters'),source_files=bound,native_closure=closed,full_primary_data_audit_passed=True,training_certificate_verified=False,scientific_verdict=None);del s,h;gc.collect();write(O/(name+'-result.json'),r);assert bound=={f.name:file_record(f)for f in files};results.append(r);guard()
 assert set(x['case']for x in results)==set(q['expected_cases'])and _source_snapshot(A,q['actor_commit'])==before;write(O/'result.json',dict(execution='completed',cases=results,source_unchanged=True,original_training_outcomes_unchanged=True,new_native_model_calls=0,recognition_pending=True,scientific_verdict=None));write(M/'terminal.json',dict(execution='completed',cases=len(results),all_full_primary_audits_passed=True,result=file_record(O/'result.json'),output=str(O),new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),scientific_verdict=None))
except BaseException as e:
 target=M if M.exists()else C;write(target/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),source_retained=True,new_native_model_calls=0));raise
finally:
 stop.set()
 if thread:thread.join(15)
 if vol:volume.release(vol['token'],note='Closed immutable full-primary analysis; original six native models retained.')
 pool.release(lease['token'],note='Closed read-only six-case quota analysis; native jobs not repeated.')
''';ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=dict(kind='timelearner_six_closed_primary_data_audit',schema_version=1,job_id=j,unit='timelearner-'+j,actor=old['actor'],actor_commit=old['actor_commit'],matrix_request='/home/user/timelearner-refactor/requests/Cold-mode-matrix-Rs-quota-fr1392/request.json',expected_cases=[x['name']for x in old['cases']],worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),new_native_model_calls=0,minimum_root_free_bytes=2*1024**3,maximum_root_new_bytes=32*1024**2,outputs_on='disk2tb');(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print(control_dispatch('11','/home/user/timelearner-refactor',j,D,memory=10*1024**3,wall=14400))
