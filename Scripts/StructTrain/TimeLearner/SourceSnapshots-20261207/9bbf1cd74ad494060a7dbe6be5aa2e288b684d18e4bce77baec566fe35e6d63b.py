from pathlib import Path
import os,sys,json,time,traceback,threading,shutil,gc
sys.dont_write_bytecode=True;C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B,A,D,AR=map(Path,[q[k]for k in('base','actor','data','archive')]);O=B/'readbacks'/q['job_id'];W=Path(q['local_output']);assert not O.exists()and not W.exists();O.mkdir();W.mkdir(parents=True)
log=(O/'reader.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,str(A));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(AR)
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,resolve,store_data2
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
pools=[];leases=[];thread=None;stop=threading.Event();errors=[];begun=time.monotonic()
def req(v,r):
 if not v:raise ValueError(r)
def load(p):return json.loads(Path(p).read_bytes())
def write(n,v):return write_json_record(O/n,v,output_root=O)
def guard():
 req(not errors and time.monotonic()-begun<q['maximum_wall_seconds']and not(C/'cancel.request').exists(),'independent9_cancel_wall_or_monitor');req(shutil.disk_usage(B).free>=q.get('minimum_metadata_free_bytes',8*1024**3)and _allocated_output_bytes(O)<=32*1024**2,'independent9_metadata_bounds');req(shutil.disk_usage(W).free>=32*1024**3 and _allocated_output_bytes(W)<=4*1024**3,'independent9_local_output_bounds')
 for pool,lease in zip(pools,leases):pool.heartbeat(lease['token'],ttl_seconds=1200)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:
   errors.append(repr(e));import _thread;_thread.interrupt_main();return
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'independent9_worker_changed');_data_root(D);before=_source_snapshot(A,q['actor_commit']);req(shutil.disk_usage(W).free>=36*1024**3,'independent9_local_disk_admission')
 specs=[('resource-reservations.sqlite3',[(A,'read'),(C,'read'),(AR,'read'),(O,'write')],dict(slots=1,memory_bytes=8*1024**3,disk_bytes=32*1024**2)),('resource-reservations-cadence-os.sqlite3',[(W,'write')],dict(disk_bytes=4*1024**3)),('resource-reservations-disk2tb.sqlite3',[(D/'archive','write')],dict(disk_bytes=128*1024**2))]
 if q.get('local_output_on_main_filesystem',False):
  req(W.stat().st_dev==B.stat().st_dev,'independent9_output_filesystem_mismatch');specs[0][1].append((W,'write'));specs[0][2]['disk_bytes']+=4*1024**3;specs.pop(1)
 for name,resources,demands in specs:
  pool=Reservations.open_existing(B/name);lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in resources],ttl_seconds=1200,demands=demands);pools.append(pool);leases.append(lease)
 write('reservations.json',dict(leases=leases));write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));thread=threading.Thread(target=watch,daemon=True);thread.start();guard()
 plan=dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=[]);expected={};count=0;catalogues=[]
 for spec in q['cases']:
  case=spec['case_id'];path=Path(spec['named_catalogue']['path']);req(file_record(path)==spec['named_catalogue'],'independent9_catalogue_changed');cat=load(path);req(cat['kind']=='timelearner_closed_Linux_recognition_complete_primary'and cat['case_id']==case and cat['members']==spec['members'],'independent9_catalogue_scope');P=W/case;P.mkdir()
  for name in('bundle.json','primary.tar.xz'):
   ref=cat['objects'][name];shutil.copyfile(resolve(ref,AR,data_root=D),P/name);rec=file_record(P/name);req((rec['size'],rec['sha256'])==(ref['bytes'],ref['sha256']),'independent9_local_packet_changed')
  restored=P/'restored';restoration=restore_native_bundle(P/'bundle.json',restored,compatibility='retain-regular-glog-aliases-v1');write(case+'-restoration.json',restoration);count+=cat['members'];t=cat['actual_terminal'];req(t['execution']=='completed'and t['all_owned_Native_groups_closed'],'independent9_original_not_closed')
  for phase,key in [('baseline','baseline')]+([('confirmation','confirmation')]if t['confirmation']else[])+[('frozen-test','Test')]:
   source=t[key];req(source['complete_observations']==8 and source['frozen_model_verified'],'independent9_source_phase');prefix=cat.get('phase_native_prefixes',{}).get(key,'recognition/'+phase+'/native');identity=(case+'-'+phase).replace('_','-').lower();expected[identity]=source
   topology='Classic'if case.startswith('Classic-')else'Branch';norm='Ns'if'-Ns-'in case else'Rs';profile='Preinh 2,5'if'-Preinh2_5-'in case else'Gen';mode='NextSeg'if case.endswith('next_segment')else'SegEI'if case.endswith('segment_ei')else'NextSeg + SegEI'if case.endswith('both')else'без торможения'
   plan['cases'].append(dict(id=identity,scale_group=identity,title_mode='pattern',context_title=topology+' · '+norm+' · '+profile+' · '+mode+' · '+phase+' · Same-Matrix; остановленное обучение',native_directory=str(restored/prefix),bundle=file_record(P/'bundle.json'),primary=cat['objects']['primary.tar.xz'],primary_member_prefix=prefix,source_catalog=dict(relative_path=path.relative_to(AR).as_posix(),bytes=spec['named_catalogue']['size'],sha256=spec['named_catalogue']['sha256'])))
  catalogues.append(dict(case_id=case,catalogue=spec['catalogue'],source_Train_included=False,source_training_outcome=t['source_training_outcome']));guard()
 req(count==q['expected_members']and len(plan['cases'])*8==q['expected_observations'],'independent9_exact_primary_population');write_json_record(W/'gallery-plan.json',plan,output_root=W);P=W/'report';P.mkdir();prepared=prepare(W/'gallery-plan.json',P/'prepared');req(prepared['observations']==q['expected_observations']and len(prepared['cases'])==len(plan['cases']),'independent9_all_observations')
 for row in prepared['cases']:
  source=expected[row['id']];req(all(row['counts'].get(k)==v for k,v in source['counts'].items())and row['model_revision']==source['model_revision']and row['frozen_model_verified'],'independent9_metrics_or_model_differ:'+row['id'])
 result=dict(execution='completed',validity='valid_independent_complete_recognition_readback',source_catalogues=catalogues,cases=prepared['cases'],restored_members=count,complete_observations=prepared['observations'],new_Native_calls=0,new_Train=False,source_runtime_not_reattested=True,figures_complete=False,scientific_verdict=None);write('independent-reader.json',result);ref=store_data2(O/'independent-reader.json',D);resolve(ref,AR,data_root=D);req(_source_snapshot(A,q['actor_commit'])==before,'independent9_actor_changed');guard();write('terminal.json',dict(execution='completed',validity=result['validity'],independent_reader=ref,restored_members=count,complete_observations=prepared['observations'],cases=len(q['cases']),figures_complete=False,new_Native_calls=0,new_Train=False,source_files_deleted=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0,no_automatic_retry=True));raise
finally:
 stop.set()
 if thread:thread.join(timeout=15)
 for pool,lease in reversed(list(zip(pools,leases))):pool.release(lease['token'],note='Independent closed recognition primary readback ended; no Native')
