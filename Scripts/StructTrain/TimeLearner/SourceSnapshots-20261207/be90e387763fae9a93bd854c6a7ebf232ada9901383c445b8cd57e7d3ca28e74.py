from pathlib import Path
import sys,os,ast,json,hashlib,subprocess,shutil
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
accept=json.loads((T/'tl-runtime-transition16-acceptance-20261202.json').read_bytes());assert accept['tests.json']['value']['testsRun']==16 and accept['closed_and_kernel_limits_verified'] and 'MainPID=0'in accept['unit']
testdecl=json.loads((T/'tl-runtime-transition16-dispatch-20261202.json').read_bytes());head=testdecl['request']['actor_commit'];assert head==subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
root=json.loads((R/'Docs/StructTrain/TimeLearner/ClassicRsBalancedParallelQueued-20261202.json').read_bytes());q=root['stages']['scientific_study']['request'];old_runtime=q['runtime'];base=q['base'];job='classic-rs-balanced-short16-parallel4-refresh-m40-20261202';D=T/(job+'-controls');D.mkdir()
prev=T/'Jump12-runtime-transition-policy16-20261202-controls'
for n in ['projection.json','source.pack']:shutil.copyfile(prev/n,D/n)
(D/'policy-acceptance.json').write_text(json.dumps(accept,indent=2),'utf8')
refresh=json.loads((T/'tl-M40-platform-recovery-dispatch-20261202.json').read_bytes());proof=json.loads((T/'tl-M40-platform-recovery-acceptance-20261202.json').read_bytes());assert proof['tests']['testsRun']==30 and proof['Main_reserved']['slots']==0
q.update(job_id=job,unit='timelearner-'+job,schema_version=5,actor=base+'/operators/parallel-runtime-transition-'+head[:12]+'-20261202',actor_commit=head,source_root_commit=head,bootstrap_actor=base+'/operators/report-cache-timing-4188fa7749db-20261201',bootstrap_disk_bytes=64*1024**2,runtime=refresh['request']['new_runtime'],runtime_transition=dict(kind='verified_platform_baseline8',schema_version=1,old_runtime=old_runtime,acceptance_terminal=proof['terminal']),design_gate_request=dict(path=base+'/requests/'+refresh['request']['job_id']+'/request.json',sha256=refresh['launch']['request_sha256'],size=(T/(refresh['request']['job_id']+'-controls')/'request.json').stat().st_size),policy_acceptance_sha256=hashlib.sha256((D/'policy-acceptance.json').read_bytes()).hexdigest())
worker='''from pathlib import Path
import sys,os,json,time,traceback,hashlib,shutil
sys.dont_write_bytecode=True
request=Path(sys.argv[1]).resolve(strict=True);C=request.parent;q=json.loads(request.read_bytes());B=Path(q['base']);A=Path(q['actor'])
if len(sys.argv)>2:
 sys.path.insert(0,str(A))
 from Scripts.StructTrain.TimeLearner.linux_parallel_frozen_orders import main
 main(sys.argv[1:])
else:
 sys.path.insert(0,q['bootstrap_actor'])
 from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 def require(v,why):
  if not v:raise ValueError(why)
 def write(p,v):
  with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2);f.write(chr(10))
 lease=None;pool=Reservations.open_existing(B/'resource-reservations.sqlite3');start=time.monotonic()
 try:
  require(C==B/'requests'/q['job_id'] and not A.exists(),'parallel_bootstrap_fresh_owned_paths')
  require(hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256'],'parallel_bootstrap_worker_changed')
  raw=(C/'policy-acceptance.json').read_bytes();require(hashlib.sha256(raw).hexdigest()==q['policy_acceptance_sha256'],'parallel_bootstrap_policy_proof_changed')
  accepted=json.loads(raw);tests=accepted['tests.json']['value'];require(tests['testsRun']==tests['expected_tests']==16 and tests['errors']==tests['failures']==tests['skipped']==0 and accepted['closed_and_kernel_limits_verified'] and accepted['terminal.json']['value']['source_commit']==q['actor_commit'],'parallel_bootstrap_policy_gate_not_accepted')
  while True:
   require(time.monotonic()-start<q['maximum_wait_seconds'] and not(C/'cancel.request').exists(),'parallel_bootstrap_wait_or_cancel')
   require(shutil.disk_usage(B).free>=q['minimum_controller_free_bytes']+q['bootstrap_disk_bytes'],'parallel_bootstrap_source_disk_floor')
   try:
    lease=pool.reserve(q['job_id']+'-source-preparation',[dict(path=str(A),access='write'),dict(path=str(C),access='read')],demands=dict(slots=1,memory_bytes=q['controller_memory_bytes'],disk_bytes=q['bootstrap_disk_bytes']),ttl_seconds=1200);break
   except ReservationError as e:
    if str(e)not in ('reservation_capacity_exhausted','reservation_resource_conflict'):raise
   time.sleep(5)
  restored=restore_repository(A,json.loads((C/'projection.json').read_bytes()),C);require(restored['commit']==q['actor_commit'],'parallel_bootstrap_source_commit_changed');_source_snapshot(A,q['actor_commit'])
  write(C/'bootstrap-source.json',dict(restored=restored,source_root=str(A),new_Native_calls=0))
 except BaseException as e:
  write(C/'bootstrap-failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
 finally:
  if lease is not None:pool.release(lease['token'],note='Exact source preparation closed without child Native; scientific cohort will obtain its own full real Main lease')
 os.chdir(A);os.execv(sys.executable,[sys.executable,'-B','-m','Scripts.StructTrain.TimeLearner.linux_parallel_frozen_orders',str(request)])
'''
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8');q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2),'utf8')
v=dict(request=q,launch=control_dispatch('17',base,job,D,memory=q['controller_memory_bytes'],wall=176400,transport_timeout=55));(T/'tl-M40-runtime5-parallel4-dispatch-20261202.json').write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v,ensure_ascii=False))
