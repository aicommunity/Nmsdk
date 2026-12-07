"""Independent closed Classic Ns readback and portable DATA, no model execution."""
from pathlib import Path
import datetime,gc,hashlib,json,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks'/q['job_id'];A=Path(q['actor'])
assert C==B/'requests'/q['job_id'] and not O.exists()
sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.prepared_count_training import matched_count_job
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data

def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']
assert file_record(C/'origin-closure.json')['sha256']==q['origin_sha256']
origin=load(C/'origin-closure.json')
assert origin['native_closure']['all_processes_closed'] and origin['controller_closure']['all_processes_closed']
assert origin['training_outcome']=='budget_exhausted' and origin['completed_boundary'] is False
archive=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
assert hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189'
root=Path('/mnt/disk4tb/TimeLearnerRefactor');source=root/'readbacks/stockgen-ns-classic-m40-20261130';native=source/'train/native'
def mapped(record):
 p=Path(record['path']);rel=p.relative_to('/media/user/Data/TimeLearnerRefactor');target=root/rel
 assert target.resolve(strict=True)==target and file_record(target)==dict(record,path=str(target))
 return target
files={k:mapped(v)for k,v in origin['files'].items()}
job=load(files['job']);original=load(files['original_job']);initial=load(files['initial'])
assert matched_count_job(original,job['configuration']['run_id'],maximum_synapses=128)==job
assert initial['training_started'] is False and initial['dynamics_checkpoint'] is False and initial['identity']['valid']
summary=load(files['summary']);h=summary['historical_summary'];search=h['runtime_plan']['search']
assert summary['actual_model_revision']==origin['model_revision'] and summary['model_epoch']==origin['actual_model_epoch']
assert search['normalization']=='N0' and search['tolerances']==original['configuration']['search']['tolerances']
assert all(b['minimum_resistance']==b['maximum_resistance']==p['resistance']for b,p in zip(search['bounds'],original['configuration']['model']['inputs']))
del summary,h;gc.collect()
group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
assert group.name==q['unit']+'.service' and (group/'memory.max').read_text().strip()==str(10*1024**3)
mem=int(next(l.split()[1]for l in Path('/proc/meminfo').read_text().splitlines()if l.startswith('MemAvailable:')))*1024
assert mem>=12*1024**3 and shutil.disk_usage(B).free>=20*1024**3
pool=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(source,'read'),(root/'requests/stockgen-ns-classic-m40-20261130','read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=10*1024**3,disk_bytes=512*1024**2))
O.mkdir();write(O/'reservation.json',lease);write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit'],control_group=str(group)))
before=_source_snapshot(A,q['actor_commit']);write(O/'source-before.json',before)
controls={p.name:file_record(p)for p in [C/'worker.py',C/'request.json',C/'origin-closure.json']}
stop=threading.Event();errors=[];begun=time.monotonic()
def guard():
 assert not errors and time.monotonic()-begun<7200 and not(C/'cancel.request').exists()
 assert shutil.disk_usage(B).free>=16*1024**3 and _allocated_output_bytes(O)<=512*1024**2
 assert controls=={n:file_record(C/n)for n in controls}
 pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 write(O/'progress.json',dict(stage='full-native-primary-audit',new_native_model_calls=0))
 audit=audit_execution('train',native,job)
 assert audit['training_outcome']==origin['training_outcome'] and audit['completed_boundary'] is False
 write(O/'production-training-audit.json',audit);del audit;gc.collect();guard()
 data=project_file(files['package'],O/'actual-solo-DATA.json',expected_bytes=origin['files']['package']['size'],expected_sha256=origin['files']['package']['sha256'],maximum_source_bytes=1024**3,maximum_output_bytes=128*1024**2)
 assert data['model_revision']==origin['model_revision'] and data['source_unchanged']
 write(O/'actual-DATA-projection.json',data)
 model=load(O/'actual-solo-DATA.json');audit_physical_model_data(model);assert model['model_revision']==origin['model_revision'];del model;gc.collect()
 for k,v in origin['files'].items():assert mapped(v)==files[k]
 assert _source_snapshot(A,q['actor_commit'])==before;write(O/'source-after.json',before)
 result=dict(execution='completed',full_primary_data_audit_passed=True,training_outcome=origin['training_outcome'],completed_boundary=False,model_revision=origin['model_revision'],actual_model_epoch=origin['actual_model_epoch'],counters=origin['counters'],DATA=data,normalization='Ns',matched_resistance_source_verified=True,tolerances_unchanged=True,source_unchanged=True,origin_kernel_reobserved_here=False,new_native_model_calls=0,classification_assessed=False,training_certificate_verified=False,scientific_verdict=None)
 write(O/'audit-result.json',result)
 bundlefiles={n:O/n for n in ['actual-solo-DATA.json','actual-DATA-projection.json','production-training-audit.json','audit-result.json','source-before.json','source-after.json','owner.json']}
 bundlefiles.update({n:C/n for n in ['worker.py','request.json','origin-closure.json']})
 originals={n:file_record(p)for n,p in bundlefiles.items()}
 create_native_bundle(bundlefiles,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True)
 assert originals=={n:file_record(p)for n,p in bundlefiles.items()}
 bundle=store(O/'bundle/bundle.json',archive);primary=store(O/'bundle/primary.tar.xz',archive);resolve(bundle,archive);resolve(primary,archive)
 receipt=dict(kind='timelearner_actual_normalization_DATA_archive',schema_version=1,source_job='stockgen-ns-classic-m40-20261130',bundle=bundle,primary=primary,source_model_revision=origin['model_revision'],actual_model_epoch=origin['actual_model_epoch'],source_DATA_sha256=originals['actual-solo-DATA.json']['sha256'],source_training_outcome=origin['training_outcome'],source_completed_boundary=False,normalization='Ns',full_training_primary_archival_pending=True,full_training_source_retained=True,native_import_verified=False,classification_assessed=False,training_certificate_transferred=False,new_native_model_calls=0,scientific_verdict=None)
 friendly=archive/'experiments/2026-11-30/M40-ClassicNs-Gen-actual-DATA-20261130.json';write(friendly,receipt);assert load(friendly)==receipt
 guard();assert _source_snapshot(A,q['actor_commit'])==before
 write(O/'terminal.json',dict(result,receipt=receipt,friendly=file_record(friendly),MemoryPeak=(group/'memory.peak').read_text().strip(),UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),source_retained=True,new_native_model_calls=0,no_automatic_model_retry=True));raise
finally:
 stop.set();thread.join(15);pool.release(lease['token'],note='Independent immutable Ns history reader closed; model/source/runtime unchanged, derived DATA and primary retained.')
