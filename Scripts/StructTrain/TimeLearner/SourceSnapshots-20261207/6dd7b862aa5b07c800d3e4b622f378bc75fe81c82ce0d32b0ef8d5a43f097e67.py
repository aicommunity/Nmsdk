"""Sequential independent production audits of two immutable closed search-factor studies."""
from pathlib import Path
import gc,hashlib,json,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks'/q['job_id']
assert C==B/'requests'/q['job_id']and not O.exists()
assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']and hashlib.sha256((C/'origin-closure.json').read_bytes()).hexdigest()==q['origins_sha256']
origins=json.loads((C/'origin-closure.json').read_bytes());assert len(origins)==2
sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file

def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
assert group.name==q['unit']+'.service'and(group/'memory.max').read_text().strip()==str(10*1024**3)
assert load('/mnt/disk2tb/Nmsdk-StructTrainExpData/data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3'
for origin in origins.values():
 assert origin['origin_host']=='10.245.1.17'and origin['native_closure']['all_processes_closed']and origin['controller_closure']['all_processes_closed']and origin['native_closure']['binding']==origin['native_binding']
 assert origin['training_outcome']in('budget_exhausted','invalid_observation')and origin['completed_boundary']is False and origin['baseline_only_runid_and_declared_factor_differ']
 for n in('job','execution','package'):assert file_record(Path(origin[n]['path']))==origin[n]
 assert origin['effective_factor']['tolerances_unchanged']and origin['effective_factor']['effective_value']==origin['effective_factor']['factor']['changed']
 assert file_record(Path(origin['effective_factor']['summary']['path']))==origin['effective_factor']['summary']
mem=int(next(l.split()[1]for l in Path('/proc/meminfo').read_text().splitlines()if l.startswith('MemAvailable:')))*1024
assert mem>=12*1024**3 and shutil.disk_usage(B).free>=20*1024**3
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');paths=[dict(path=str(p),access=a)for p,a in[(C,'read'),(Path(q['actor']),'read'),(O,'write')]]+[dict(path=v['source_case'],access='read')for v in origins.values()]
lease=pool.reserve(q['job_id'],paths,ttl_seconds=600,demands=dict(slots=1,memory_bytes=10*1024**3,disk_bytes=512*1024**2))
O.mkdir();write(O/'reservation.json',lease);write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit'],control_group=str(group)))
before=_source_snapshot(Path(q['actor']),q['actor_commit']);write(O/'source-before.json',before);stop=threading.Event();errors=[];begun=time.monotonic()
def guard():
 assert not errors and time.monotonic()-begun<14400 and not(C/'cancel.request').exists()
 assert shutil.disk_usage(B).free>=16*1024**3 and _allocated_output_bytes(O)<=512*1024**2
 pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start();results={}
try:
 for name,origin in origins.items():
  out=O/name;out.mkdir();source=Path(origin['source_case']);write(out/'phase-audit-start.json',dict(source=origin,new_native_model_calls=0,origin_kernel_reobserved_here=False))
  job=load(origin['job']['path']);execution=load(origin['execution']['path']);assert execution['training_outcome']==origin['training_outcome']and execution['model_revision']==origin['model_revision']
  summary=load(origin['effective_factor']['summary']['path']);assert summary['model_epoch']==origin['actual_model_epoch']and summary['actual_model_revision']==origin['model_revision']
  factor=origin['effective_factor']['factor'];key=factor['path'].split('.')[-1];assert summary['historical_summary']['runtime_plan']['search'][key]==factor['changed']
  del summary;gc.collect();guard()
  audit=audit_execution('train',source/'native',job);assert audit['training_outcome']==origin['training_outcome']and audit['completed_boundary']is False
  write(out/'production-training-audit.json',audit);del audit;gc.collect();guard()
  data=project_file(Path(origin['package']['path']),out/'actual-solo-DATA.json',expected_bytes=origin['package']['size'],expected_sha256=origin['package']['sha256'],maximum_source_bytes=1024**3,maximum_output_bytes=128*1024**2)
  assert data['model_revision']==origin['model_revision']and data['source_unchanged']
  write(out/'actual-DATA-projection.json',data)
  for n in('job','execution','package'):assert file_record(Path(origin[n]['path']))==origin[n]
  assert file_record(Path(origin['effective_factor']['summary']['path']))==origin['effective_factor']['summary']
  result=dict(execution='completed',full_primary_data_audit_passed=True,training_outcome=origin['training_outcome'],completed_boundary=False,model_revision=origin['model_revision'],actual_model_epoch=origin['actual_model_epoch'],expected_native_probes=origin['expected_probes'],expected_frames=origin['expected_frames'],effective_factor=origin['effective_factor'],DATA=data,source_unchanged=True,origin_kernel_reobserved_here=False,new_native_model_calls=0,classification_assessed=False,external_archival_pending=True,scientific_verdict=None)
  write(out/'terminal.json',result);results[name]=result;gc.collect();guard()
 assert _source_snapshot(Path(q['actor']),q['actor_commit'])==before;write(O/'source-after.json',before)
 write(O/'terminal.json',dict(execution='completed',results=results,MemoryPeak=(group/'memory.peak').read_text().strip(),new_native_model_calls=0,scientific_verdict=None))
except BaseException as e:
 write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),source_retained=True,completed_cases=list(results),new_native_model_calls=0,no_automatic_native_retry=True));raise
finally:
 stop.set();thread.join(15);pool.release(lease['token'],note='Closed sequential independent data audits; source Train/model/runtime untouched, derived output retained.')
