"""Finite Cal6 then locked Test<=4 supervisor; reads only small metadata."""
import sys,os,time,json,hashlib,subprocess,sqlite3,shutil,traceback
from pathlib import Path
sys.dont_write_bytecode=True
C=Path(__file__).parent;q=json.loads((C/'request.json').read_bytes());J=q['job_id'];G=1024**3;B=Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work');H=Path('/media/user/Data/TimeLearnerRefactor');S=B/'sdk/short20k-sdk-20261212-a1';P=Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data');R=Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Data');O=B/'readbacks'/J
assert C==B/'controls'/J and not O.exists() and hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256'];O.mkdir();(O/'closures').mkdir();(O/'prepared').mkdir()
sys.path.insert(0,str(S))
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext,replicate
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
primary=ArchiveContext(P,'dendr-timelearner2',q['archive_id'],q['primary_storage_id'],'primary');replica=ArchiveContext(R,'dendr-timelearner2',q['archive_id'],q['replica_storage_id'],'replica');primary.checked();replica.checked()
for name,sha in q['files'].items():assert hashlib.sha256((C/name).read_bytes()).hexdigest()==sha
def read(p):
 assert p.stat().st_size<=2*1024**2,'metadata_supervisor_must_not_read_scientific_DATA';return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def progress(stage,**extra):
 p=O/'progress.pending.json';p.write_bytes((json.dumps(dict(stage=stage,**extra))+'\n').encode());os.replace(p,O/'progress.json')
def handle(job):
 r=subprocess.run(['systemctl','--user','show','dendr-timelearner2-'+job+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],capture_output=True,text=True,check=True,timeout=15);return dict(l.split('=',1) for l in r.stdout.splitlines() if '=' in l)
def wait(path):
 while not path.exists():
  assert time.time()+7200<q['stop_new_operations_unix'],'insufficient_global_case_headroom';progress('waiting_for_closed_and_archived_source',path=str(path));time.sleep(10)
 return read(path)
def closure(job):
 h=handle(job);assert h['MainPID']=='0' and h['ActiveState'] not in ('active','activating','deactivating')
 with sqlite3.connect((H/'resource-reservations.sqlite3').as_uri()+'?mode=ro',uri=True) as db:states=db.execute('select state from leases where job_id=?',('dtl2-'+job,)).fetchall()
 assert not states or all(row[0]=='released' for row in states)
 groups=[]
 for request in (B/'readbacks'/job).glob('*/process/contained/request.json'):
  state=inspect(request.parent);assert state['all_processes_closed'];groups.append(dict(directory=str(request.parent),closure=state))
 return dict(job=job,handle=h,Main_states=states,all_Native_closed=True,groups=groups)
def skip(job,reason):
 v=dict(request_id=job,skipped=True,source_jobs=[],reason=reason,Native_calls=0,recorded_unix=time.time());write(O/'closures'/(job+'.json'),v);return v
def publish_and_launch(job,worker,previous,archive,lock=None):
 assert time.time()+7200<q['stop_new_operations_unix'];target=O/'prepared'/job;target.mkdir();shutil.copyfile(C/worker,target/'worker.py');shutil.copyfile(C/'common.py',target/'common.py')
 if lock is None:
  selection=read(B/'controls'/previous/'selected-condition.json');duration=selection['duration_ms'];source_jobs=[previous];memory=12;native_memory=8
  proof=dict(archive,source_job=previous);write(target/'source-archive-verified.json',proof)
 else:
  cal=read(B/'readbacks'/previous/'result.json');duration=q['selected_durations'][cal['condition_id']] if cal['condition_id'] in q.get('selected_durations',{}) else int(cal['condition_id'].rsplit('-d',1)[1]);memory=24;native_memory=8;source_jobs=[entry['job'] for entry in lock['closed_sources']];write(target/'preTest-lock.json',lock)
 corpus=S/'Bin/Configs/SpikeSamples/StructTrain/DendrTimeLearner2/measured-corpus-v1'/('span'+str(duration)+'-f20000.json');assert corpus.stat().st_size<2*1024**2;shutil.copyfile(corpus,target/'corpus.json')
 request=dict(kind='dendr_timelearner2_short20k_fixed_Cal' if lock is None else 'dendr_timelearner2_short20k_locked_Test',schema_version=1,job_id=job,build_job='short20k-sdk-20261212-a1',dependencies=['short20k-sdk-20261212-a1',previous],technical_deadline_unix=q['stop_new_operations_unix'],Main_memory_bytes=memory*G,Native_memory_bytes=native_memory*G,maximum_windows=51 if lock is None else 266,maximum_whole_case_seconds=7200,automatic_retry=False,extra_read_paths=[str(B/'readbacks'/j) for j in source_jobs],files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in target.iterdir()})
 request['source_Train_job' if lock is None else 'source_Cal_job']=previous;write(target/'request.json',request)
 volume=Reservations.open_existing(H/'resource-reservations-disk2tb.sqlite3');disk=None
 while disk is None:
  assert time.time()+7200<q['stop_new_operations_unix']
  try:disk=volume.reserve('dtl2-'+job+'-declaration',[dict(path=str(P/'objects'),access='write'),dict(path=str(P/'runs'/(job+'-declaration')),access='write')],ttl_seconds=600,demands=dict(disk_bytes=64*1024**2))
  except ReservationError as error:
   assert str(error) in ('reservation_capacity_exhausted','reservation_resource_conflict');time.sleep(2)
 try:
  for context in (primary,replica):shutil.copytree(target,context.checked()/'incoming'/job)
  pub=P/'runs'/(job+'-declaration');pub.mkdir()
  for path in target.iterdir():
   assert path.stat().st_size<=2*1024**2;reference=store(path,primary);replicate(reference,primary,replica)
   for root in (P,R):sidecar=root/'runs'/pub.name/(path.name+'.archive.json');sidecar.parent.mkdir(parents=True,exist_ok=True);write(sidecar,reference)
 finally:volume.release(disk['token'],note='Exact finite evaluation controls retained E and Data4 before launch')
 controls=B/'controls'/job;assert not controls.exists() and not (B/'readbacks'/job).exists();shutil.copytree(target,controls)
 for name,sha in request['files'].items():assert hashlib.sha256((controls/name).read_bytes()).hexdigest()==sha
 progress('launching_one_fixed_evaluation',job=job,maximum_windows=request['maximum_windows'])
 subprocess.run(['systemd-run','--user','--unit=dendr-timelearner2-'+job+'.service','--property=MemoryMax='+str(memory*G),'--property=MemorySwapMax=0','--property=TasksMax=512','--property=RuntimeMaxSec=32400','--property=KillMode=control-group','/usr/bin/python3','-B',str(controls/'worker.py')],capture_output=True,text=True,check=True)
 write(O/(job+'-launch.json'),dict(job=job,handle=handle(job),request_sha256=hashlib.sha256((controls/'request.json').read_bytes()).hexdigest()))
 while True:
  h=handle(job)
  if h['MainPID']=='0' and h['ActiveState'] not in ('active','activating','deactivating'):break
  assert time.time()<q['stop_new_operations_unix'];time.sleep(10)
 closed=closure(job);start=B/'readbacks'/job/'case-start.json';origin=read(start)['started_unix'] if start.exists() else None
 write(O/'closures'/(job+'.json'),dict(kind='dendr_timelearner2_closed_short_evaluation_source',schema_version=1,request_id=job,source_jobs=[job],original_host='M40',all_controllers_and_Native_closed=True,proofs=[closed],recorded_unix=time.time(),case_started_unix=origin,case_deadline_unix=None if origin is None else origin+7200,maximum_archive_seconds=600,maximum_source_bytes=8*G,maximum_archive_bytes=4*G))
 return closed
try:
 trainbridge=P/'runs'/q['search_archive_bridge'];evalbridge=P/'runs'/q['evaluation_archive_bridge'];closed_sources=[];cal_rows=[]
 for train,cal in q['Cal_pairs']:
  archived=wait(trainbridge/(train+'.json'))
  root=B/'readbacks'/train;result=root/'result.json'
  if archived.get('skipped') or not (archived.get('replica_verified') and archived.get('archive_within_original_case_budget')) or not result.exists():
   cal_rows.append(dict(job=cal,source_Train_job=train,status='not_run_source_not_admitted',Cal_passed=False));skip(cal,'source_Train_not_admitted');continue
  original=read(result)
  if original['validity']!='valid' or not original['cold_import_verified']:
   cal_rows.append(dict(job=cal,source_Train_job=train,status='not_run_no_verified_cold_model',Cal_passed=False));skip(cal,'no_verified_cold_model');continue
  publish_and_launch(cal,'cal-worker.py',train,archived)
  proof=wait(evalbridge/(cal+'.json'));cal_result=B/'readbacks'/cal/'result.json'
  good=proof.get('replica_verified') and proof.get('archive_within_original_case_budget') and cal_result.exists()
  value=read(cal_result) if cal_result.exists() else {};cal_rows.append(dict(job=cal,source_Train_job=train,status='closed_valid' if good else 'technical_incomplete',Cal_passed=bool(good and value.get('Cal_passed')),variant=original['variant'],condition_id=original['condition_id']))
  for source in (train,cal):
   metadata=[]
   for name in ('result.json','terminal.json','failure.json'):
    p=B/'readbacks'/source/name
    if p.exists():assert p.stat().st_size<2*1024**2;metadata.append(dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
   closed_sources.append(dict(job=source,metadata_files=metadata))
 # Lock the closure/archive witnesses for every declared source, including
 # scientific exclusions and technical failures, before creating any Test.
 witnesses=[]
 for train,cal in q['Cal_pairs']:
  for path in (trainbridge/(train+'.json'),evalbridge/(cal+'.json')):
   wait(path);witnesses.append(dict(path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
 # Selection reads only closed Train/Cal results. No Test job exists yet.
 admissions=[];choices=[]
 for method in ('classic','branch'):
  rows=[r for r in cal_rows if '-'+method+'-' in r['job']];variants={r.get('variant'):r for r in rows}
  chosen=next((variants[v] for v in ('F1','F5') if v in variants and variants[v]['Cal_passed']),None);choices.append(dict(topology=method,variant=None if chosen is None else chosen['variant']))
  selected=[] if chosen is None else [chosen]+([variants['F']] if variants.get('F',{}).get('Cal_passed') else [])
  for item in selected:
   value=read(B/'readbacks'/item['job']/'result.json');test='short20k-test-'+method+'-'+item['variant'].lower()+'-20261212-a1'
   admissions.append(dict(job=test,source_Cal_job=item['job'],source_model_path=value['selected_model_path'],model_sha256=value['selected_model_sha256'],model_revision=value['selected_model_revision'],threshold=value['threshold']))
 assert len(admissions)<=4
 lock=dict(kind='dendr_timelearner2_short20k_preTest_lock',schema_version=1,all_Train_and_Cal_closed=True,Test_calls_before_lock=0,selection_rule='F1_else_F5_else_none',choices=choices,Cal_rows=cal_rows,closed_sources=closed_sources,closed_source_witnesses=witnesses,Test_admissions=admissions,recorded_unix=time.time(),automatic_retry=False)
 write(O/'preTest-lock.json',lock)
 for context in (primary,replica):folder=context.checked()/'runs/short20k-study-control-20261212-a1';folder.mkdir(parents=True,exist_ok=True);write(folder/'preTest-lock.json',lock)
 admitted={a['job']:a for a in admissions}
 for test in q['possible_Test_jobs']:
  if test not in admitted:skip(test,'not_selected_before_Test');continue
  item=admitted[test];publish_and_launch(test,'test-worker.py',item['source_Cal_job'],None,lock);wait(evalbridge/(test+'.json'))
 write(O/'terminal.json',dict(execution='completed',validity='valid',Cal=cal_rows,choices=choices,Test_admissions=admissions,Native_calls=0,scientific_DATA_decoders=0,automatic_retry=False));progress('closed_finite_Cal_and_locked_Test')
except BaseException as error:write(O/'failure.json',dict(error=repr(error),traceback=traceback.format_exc(),automatic_retry=False,Native_calls=0,scientific_DATA_decoders=0));raise
