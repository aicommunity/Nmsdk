from pathlib import Path
import os,sys,json,ast,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
producer='Elder-inhibition-ClassicNs-NextSeg-SegEI-Train-primaries-20261203-r2';state=json.loads((T/'tl-finite20-current-11-20261203.json').read_bytes())[producer];term=state['terminal.json'];assert term['execution']=='completed'and'MainPID=0\n'in state['unit']and len(term['cases'])==2
job='Worker4-ClassicNs-NextSeg-SegEI-Train-independent-reader-20261203-r1';D=T/(job+'-controls');D.mkdir()
w=r'''from pathlib import Path
import os,sys,json,time,traceback,shutil,gc,threading
sys.dont_write_bytecode=True;C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,D=map(Path,[q[k]for k in('base','actor','data')]);O=B/'readbacks'/q['job_id'];O.mkdir();log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,resolve,store_data2
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
pool=disk=lease=dl=thread=None;stop=threading.Event();errors=[];begun=time.monotonic()
def req(v,r):
 if not v:raise ValueError(r)
def write(n,v):return write_json_record(O/n,v,output_root=O)
def load(p):return json.loads(Path(p).read_bytes())
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'Train_reader_worker_changed');_data_root(D);before=_source_snapshot(A,q['actor_commit']);req(shutil.disk_usage(B).free>=40*1024**3,'Train_reader_disk_admission');pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3')
 lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=6*1024**3,disk_bytes=8*1024**3));dl=disk.reserve(q['job_id'],[dict(path=str(D/'archive'),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=64*1024**2));write('reservations.json',dict(main=lease,metadata_shared=dl));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 def guard():
  req(not errors and time.monotonic()-begun<7200 and not(C/'cancel.request').exists(),'Train_reader_cancel_wall_or_monitor');req(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=8*1024**3,'Train_reader_local_bounds');pool.heartbeat(lease['token'],ttl_seconds=1200);disk.heartbeat(dl['token'],ttl_seconds=1200)
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:
    errors.append(repr(e));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start();results=[]
 for spec in q['cases']:
  case=spec['case_id'];cat=load(resolve(spec['catalogue'],data_root=D));req(cat['kind']=='timelearner_closed_inhibition_Train_complete_primary'and cat['case_id']==case and cat['members']==spec['members'],'Train_reader_source_catalogue');P=O/case;P.mkdir()
  for name in('bundle.json','primary.tar.xz'):
   ref=cat['objects'][name];shutil.copyfile(resolve(ref,data_root=D),P/name);rec=file_record(P/name);req((rec['size'],rec['sha256'])==(ref['bytes'],ref['sha256']),'Train_reader_local_packet_copy_changed')
  restoration=restore_native_bundle(P/'bundle.json',P/'restored',compatibility='retain-regular-glog-aliases-v1');write(case+'-restoration.json',restoration);bundle=load(P/'bundle.json');req(len(bundle['members'])==spec['members'],'Train_reader_actual_inventory_count');S=P/'restored/source-train';job=load(S/'train-job.json');actual=audit_execution('train',S/'train/native',job);original=load(P/'restored/full-source-audit/full-primary-audit.json');req(actual==original,'Train_reader_production_audit_differs');req(actual['training_outcome']==cat['training_outcome']==spec['training_outcome']and actual['completed_boundary']==cat['completed_boundary']==spec['completed_boundary'],'Train_reader_source_outcome_changed');physical=load(S/'train/native/train_physical_model_data.json');pa=audit_physical_model_data(physical);req(pa['model_revision']==actual['training_audit']['model_revision']==cat['source_model_revision'],'Train_reader_physical_model_changed');del physical;gc.collect()
  row=dict(case_id=case,source_catalogue=spec['catalogue'],members_verified=spec['members'],expanded_bytes=cat['expanded_bytes'],full_production_Train_audit_matches=True,physical_audit=pa,source_training_outcome=actual['training_outcome'],completed_boundary=actual['completed_boundary'],original_Native_kernel_not_reattested=True,new_Native_calls=0,new_Train=False,recognition_included=False,scientific_verdict=None);write(case+'-independent-reader.json',row);results.append(row);guard()
 req(_source_snapshot(A,q['actor_commit'])==before,'Train_reader_actor_changed');write('independent-reader.json',dict(execution='completed',validity='valid',cases=results,new_Native_calls=0,recognition_included=False,scientific_verdict=None));ref=store_data2(O/'independent-reader.json',D);resolve(ref,data_root=D);write('terminal.json',dict(execution='completed',validity='valid_complete_archived_Train_primary',independent_reader=ref,cases=results,new_Native_calls=0,recognition_included=False,source_files_deleted=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True,new_Native_calls=0));raise
finally:
 stop.set()
 if thread is not None:thread.join(timeout=15)
 if dl is not None:disk.release(dl['token'],note='independent Train archive verification metadata stored')
 if lease is not None:pool.release(lease['token'],note='independent restored Train archive verification ended')
'''
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w.encode());q=dict(kind='timelearner_two_Train_archives_independent_restored_reader',schema_version=1,job_id=job,unit='tl-'+job,base='/home/user/Nmsdk-experiments',actor='/home/user/Nmsdk-experiments/operators/inhibition-science-a95ea782c641-20261203',actor_commit='a95ea782c641c5f39c886106b803f2b7fa33124d',data='/mnt/disk2tb/Nmsdk-StructTrainExpData',cases=term['cases'],worker_sha256=hashlib.sha256(w.encode()).hexdigest(),producer_control=json.loads((T/(producer+'-dispatch.json')).read_bytes()),purpose='Independently restore both complete Train archives and recompute their production audits. Recognition and model simulations are not repeated.')
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');r=control_dispatch('4',q['base'],job,D,memory=6*1024**3,wall=7800)
(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(dict(dispatch=r,archives=[dict(case_id=x['case_id'],members=x['members'],expanded_bytes=x['expanded_bytes'],compressed_bytes=x['compressed_bytes'])for x in term['cases']])))
