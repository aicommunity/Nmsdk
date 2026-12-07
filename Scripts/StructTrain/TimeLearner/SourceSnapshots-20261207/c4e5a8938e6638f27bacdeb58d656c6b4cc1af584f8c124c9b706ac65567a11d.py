"""Independent data audit of one closed M40 train; original kernel proof stays origin evidence."""
from pathlib import Path
import gc,hashlib,json,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
q=json.loads(Path(sys.argv[1]).read_bytes());b=Path('/home/user/Nmsdk-experiments');c=b/'requests'/q['job_id'];out=b/'readbacks'/q['job_id']
assert not out.exists()and Path(sys.argv[1]).resolve(strict=True)==c/'request.json'
assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']and hashlib.sha256((c/'origin-closure.json').read_bytes()).hexdigest()==q['origin_closure_sha256']
origin=json.loads((c/'origin-closure.json').read_bytes());assert origin['origin_host']=='10.245.1.17'and origin['native_closure']['all_processes_closed']and origin['native_closure']['binding']==origin['native_binding']
assert origin['training_outcome']==q['expected_training_outcome']and origin['completed_boundary']is False
group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
assert group.name==q['unit']+'.service'and(group/'memory.max').read_text().strip()==str(10*1024**3)
sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file
def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
source=Path(origin['source_case']);assert source==Path(q['source_case'])
assert load(Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/data.root.json'))['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3'
for n in('job','execution','package'):assert file_record(Path(origin[n]['path']))==origin[n]
available=int(next(l.split()[1]for l in Path('/proc/meminfo').read_text().splitlines()if l.startswith('MemAvailable:')))*1024
assert available>=12*1024**3 and shutil.disk_usage(b).free>=20*1024**3
pool=Reservations.open_existing(b/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(c,'read'),(Path(q['actor']),'read'),(source,'read'),(out,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=10*1024**3,disk_bytes=512*1024**2))
out.mkdir();write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit'],control_group=str(group)))
write(out/'reservation.json',lease);before=_source_snapshot(Path(q['actor']),q['actor_commit']);write(out/'source-before.json',before)
stop=threading.Event();errors=[];begun=time.monotonic()
def guard():
 assert not errors and time.monotonic()-begun<10800 and not(c/'cancel.request').exists()
 assert shutil.disk_usage(b).free>=16*1024**3 and _allocated_output_bytes(out)<=512*1024**2
 pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 # Preserve the already audited Branch Ns actual model before a separate PSI audit.
 from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
 from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
 archive=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
 assert hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189'
 branch=b/'readbacks/M40-BranchNs-closed-audit4-20261130';branch_origin=c/'branch-origin-closure.json'
 assert load(branch/'terminal.json')['full_primary_data_audit_passed']
 assert file_record(branch/'actual-solo-DATA.json')['sha256']=='f52fe7c668ceec06d0a987fb7f2c8b0d88fc84fe0d4d35ab3bfd2596fe7e008e'
 branch_sources={name:branch/name for name in ['actual-solo-DATA.json','production-training-audit.json','actual-DATA-projection.json','terminal.json','source-before.json','source-after.json','owner.json']}
 branch_sources['origin-closure.json']=branch_origin
 create_native_bundle(branch_sources,out/'BranchNs-DATA-bundle',dictionary_bytes=8*1024**2)
 bundle_ref=store(out/'BranchNs-DATA-bundle/bundle.json',archive);primary_ref=store(out/'BranchNs-DATA-bundle/primary.tar.xz',archive)
 assert resolve(bundle_ref,archive).is_file()and resolve(primary_ref,archive).is_file()
 write(out/'BranchNs-DATA-archive.json',dict(kind='timelearner_audited_actual_DATA_archive',schema_version=1,bundle=bundle_ref,primary=primary_ref,source_model_revision=load(branch/'terminal.json')['model_revision'],training_outcome='budget_exhausted',source_full_Train_history_archived=False,full_Train_source_retained=True,classification_assessed=False))
 guard()
 write(out/'phase-audit-start.json',dict(phase='full_production_training_data_audit',source=origin,native_model_calls=0,origin_kernel_reobserved_here=False))
 job=load(Path(origin['job']['path']));execution=load(Path(origin['execution']['path']));assert execution['training_outcome']==origin['training_outcome']and execution['model_revision']==origin['model_revision']
 audit=audit_execution('train',source/'native',job);assert audit['training_outcome']==q['expected_training_outcome']and audit['completed_boundary']is False
 write(out/'production-training-audit.json',audit);del audit;gc.collect();guard()
 write(out/'phase-projection-start.json',dict(phase='project_actual_terminal_model',expected_revision=origin['model_revision'],actual_model_epoch=origin['actual_model_epoch']))
 data=project_file(Path(origin['package']['path']),out/'actual-solo-DATA.json',expected_bytes=origin['package']['size'],expected_sha256=origin['package']['sha256'],maximum_source_bytes=1024**3,maximum_output_bytes=128*1024**2)
 write(out/'actual-DATA-projection.json',data)
 for n in('job','execution','package'):assert file_record(Path(origin[n]['path']))==origin[n]
 assert _source_snapshot(Path(q['actor']),q['actor_commit'])==before;guard();write(out/'source-after.json',before)
 write(out/'terminal.json',dict(execution='completed',full_primary_data_audit_passed=True,training_outcome=origin['training_outcome'],completed_boundary=False,
  model_revision=origin['model_revision'],actual_model_epoch=origin['actual_model_epoch'],expected_native_probes=origin['expected_probes'],expected_frames=origin['expected_frames'],DATA=data,
  origin_closure_proof_sha256=q['origin_closure_sha256'],origin_kernel_reobserved_here=False,native_execution_verified=False,source_unchanged=True,
  MemoryPeak=(group/'memory.peak').read_text().strip(),new_native_model_calls=0,classification_assessed=False,external_archival_pending=True,scientific_verdict=None))
except BaseException as error:
 write(out/'failure.json',dict(reason=str(error),traceback=traceback.format_exc(),source_retained=True,new_native_model_calls=0,no_automatic_native_retry=True));raise
finally:
 stop.set();thread.join(15);pool.release(lease['token'],note='Independent closed M40 PSI2.5 data reader and projection ended; no native model execution or original-file changes.')
