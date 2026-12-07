from pathlib import Path
import os,sys,json,hashlib,ast,shutil
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
records=json.loads((T/'tl-archive-source-and-Win14-failure-20261202.json').read_bytes())
proof=next(r['observation']for r in records if r['name']=='split-archive26-proof')
source=next(r['observation']for r in records if r['name']=='split-archive-M40-source')
assert proof['tests_value']==dict(testsRun=26,expected_tests=26,skipped=0,failures=0,errors=0,new_Native_calls=0)
assert proof['contained']['all_processes_closed']and proof['limits']['memory.max']==str(512*1024**2)
assert proof['limits']['invocation_id']==proof['contained']['binding']['invocation_id']
assert proof['limits']['memory.swap.max']=='0'and proof['limits']['pids.max']=='64'
accepted=json.loads((T/'tl-split-archive-contract26-dispatch-20261202.json').read_bytes());head=accepted['request']['actor_commit']
job='M40-ClassicRs-balanced-short16-split-Data2-archive-20261202';D=T/(job+'-controls');D.mkdir()
P=T/'Jump12-split-output-archive-contract26-20261202-controls'
for name in ['projection.json','source.pack']:shutil.copyfile(P/name,D/name)
(D/'contract-acceptance.json').write_text(json.dumps(dict(declaration=accepted,acceptance=proof),indent=2)+'\n','utf8')
worker='''from pathlib import Path
import sys,os,json,time,traceback,hashlib,shutil
sys.dont_write_bytecode=True
request=Path(sys.argv[1]).resolve(strict=True);C=request.parent;q=json.loads(request.read_bytes());B=Path(q['base']);A=Path(q['actor'])
if len(sys.argv)==3 and sys.argv[2]=='--archive':
 sys.path.insert(0,str(A))
 from Scripts.StructTrain.TimeLearner.linux_closed_cadence_data2_archive import run
 run(request)
else:
 sys.path.insert(0,q['bootstrap_actor'])
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
 from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 def require(v,why):
  if not v:raise ValueError(why)
 def write(p,v):
  with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10));f.flush();os.fsync(f.fileno())
 P=B/'readbacks'/(q['job_id']+'-prepare');require(C==B/'requests'/q['job_id']and not A.exists()and not P.exists(),'split_archive_bootstrap_fresh_scope')
 P.mkdir();write(P/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 log=(P/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=None;started=time.monotonic()
 try:
  require(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'split_archive_bootstrap_worker_changed')
  raw=(C/'contract-acceptance.json').read_bytes();require(hashlib.sha256(raw).hexdigest()==q['contract_acceptance_sha256'],'split_archive_bootstrap_proof_changed')
  a=json.loads(raw);t=a['acceptance']['tests_value'];require(t['testsRun']==t['expected_tests']==26 and t['skipped']==t['failures']==t['errors']==0 and a['acceptance']['contained']['all_processes_closed']and a['declaration']['request']['actor_commit']==q['actor_commit'],'split_archive_bootstrap_contract_not_accepted')
  write(P/'progress.json',dict(phase='waiting-for-real-Main-slot',source_primary_unchanged=True,new_Native_calls=0))
  while True:
   require(time.monotonic()-started<q['maximum_wait_seconds']and not(C/'cancel.request').exists(),'split_archive_bootstrap_wait_or_cancel')
   limits=pool.inspect();require(limits['reserved']['memory_bytes']+q['memory_bytes']<=limits['capacity']['memory_bytes'],'split_archive_bootstrap_wait_memory')
   require(shutil.disk_usage(B).free>=q['minimum_local_free_bytes']+q['maximum_local_output_bytes'],'split_archive_bootstrap_local_disk')
   try:
    lease=pool.reserve(q['job_id']+'-source-preparation',[dict(path=str(p),access=a)for p,a in [(C,'read'),(A,'write'),(P,'write')]],demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_local_output_bytes']),ttl_seconds=1200);break
   except ReservationError as e:
    if str(e)not in ('reservation_capacity_exhausted','reservation_resource_conflict'):raise
   time.sleep(5)
  write(P/'reservation.json',lease);restored=restore_repository(A,json.loads((C/'projection.json').read_bytes()),C)
  require(restored['commit']==q['actor_commit'],'split_archive_bootstrap_actor_changed');write(P/'terminal.json',dict(execution='completed',source=restored,new_Native_calls=0,archive_pending=True))
 except BaseException as e:
  write(P/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
 finally:
  if lease is not None:pool.release(lease['token'],note='Exact archive source restored; no Native launched; archive acquires its own real Main slot.')
 os.execv(sys.executable,[sys.executable,'-B',str(C/'worker.py'),str(request),'--archive'])
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8')
B='/media/user/Data/TimeLearnerRefactor';source_job=Path(source['request']['path']).parent.name
q=dict(kind='timelearner_closed_cadence_Data2_archive',schema_version=3,base=B,job_id=job,unit='timelearner-'+job,
 actor=B+'/operators/split-output-archive-'+head[:12]+'-20261202',actor_commit=head,
 bootstrap_actor=B+'/operators/parallel-runtime-transition-adadefa6c125-20261202',
 worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),
 contract_acceptance_sha256=hashlib.sha256((D/'contract-acceptance.json').read_bytes()).hexdigest(),
 source=source['source_directories'][0],source_terminal=source['terminal'],source_unit=source['source_unit'],source_invocation_id='0fccf81170fc4dbd8313645aa9269aff',
 source_protocol='balanced_orders',expected_case_ids=source['expected_case_ids'],model_revision=source['model_revision'],threshold=source['threshold'],
 source_directories=source['source_directories'],split_output=dict(kind='closed_parallel_orders_split_output_v1',request=source['request'],terminal=source['terminal'],owner=source['owner'],unit=source['source_unit'],invocation_id='0fccf81170fc4dbd8313645aa9269aff'),
 control_repositories=[dict(path=B+'/requests/'+source_job,commit=source['control_commit'])],auxiliary_records=[source['runtime'],source['source_manifest']],
 data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive',
 archive_marker_sha256='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189',
 memory_bytes=2*1024**3,maximum_local_output_bytes=64*1024**2,minimum_local_free_bytes=8*1024**3,
 maximum_data_bytes=3*1024**3,maximum_source_bytes=16*1024**3,maximum_archive_bytes=1024**3,
 maximum_control_pack_bytes=8*1024**2,maximum_wait_seconds=172800,new_Native_calls=0,original_files_not_deleted=True)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
v=dict(request=q,launch=control_dispatch('17',B,job,D,memory=q['memory_bytes'],wall=173100,transport_timeout=55,cpu_quota_percent=100))
(T/'tl-M40-split-short16-archive-queued-20261202.json').write_text(json.dumps(v,indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,launch=v['launch'],waits_for_real_Main=True,new_Native_calls=0)))
