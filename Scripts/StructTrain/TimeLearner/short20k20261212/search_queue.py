"""Finite metadata supervisor: no DATA decoder, no model, at most6 signed jobs."""
import sys,os,time,json,hashlib,subprocess,sqlite3,shutil,traceback
from pathlib import Path
sys.dont_write_bytecode=True
C=Path(__file__).parent;q=json.loads((C/'request.json').read_bytes());J=q['job_id'];B=Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work');H=Path('/media/user/Data/TimeLearnerRefactor');P=Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data');O=B/'readbacks'/J
assert C==B/'controls'/J and not O.exists() and hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256'];O.mkdir();(O/'closures').mkdir()
sys.path.insert(0,str(B/'sdk/short20k-sdk-20261212-a1'))
from Scripts.StructTrain.TimeLearner.contained_process import inspect
def read(path):
 assert path.stat().st_size<=2*1024**2,'metadata_supervisor_must_not_read_scientific_DATA';return json.loads(path.read_bytes())
def write(path,value):
 with path.open('x',encoding='utf8',newline='\n') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
def progress(stage,**extra):
 p=O/'progress.pending.json';p.write_bytes((json.dumps(dict(stage=stage,**extra))+'\n').encode());os.replace(p,O/'progress.json')
def handle(job):
 r=subprocess.run(['systemctl','--user','show','dendr-timelearner2-'+job+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],capture_output=True,text=True,check=True,timeout=15);return dict(l.split('=',1) for l in r.stdout.splitlines() if '=' in l)
def wait_closed(job):
 while True:
  h=handle(job)
  if h['MainPID']=='0' and h['ActiveState'] not in ('active','activating','deactivating'):return h
  assert time.time()<q['stop_new_operations_unix'];progress('waiting_for_owned_controller',job=job);time.sleep(10)
def closure(job):
 h=handle(job);assert h['MainPID']=='0' and h['ActiveState'] not in ('active','activating','deactivating')
 with sqlite3.connect((H/'resource-reservations.sqlite3').as_uri()+'?mode=ro',uri=True) as db:states=db.execute('select state from leases where job_id=?',('dtl2-'+job,)).fetchall()
 assert not states or all(row[0]=='released' for row in states),'source_Main_not_released'
 groups=[];root=B/'readbacks'/job
 for pattern in ('case/*-process/contained/request.json','cases/*/*-process/contained/request.json'):
  for request in root.glob(pattern):
   state=inspect(request.parent);assert state['all_processes_closed'];groups.append(dict(directory=str(request.parent),closure=state))
 return dict(job=job,handle=h,Main_states=states,all_Native_closed=True,groups=groups)
try:
 reference_proofs=[]
 for job in q['reference_controllers']:wait_closed(job);reference_proofs.append(closure(job))
 write(O/'closures/reference-tail.json',dict(kind='dendr_timelearner2_closed_reference_tail',schema_version=1,request_id='reference-tail',source_jobs=q['reference_controllers'],original_host='M40',all_controllers_and_Native_closed=True,proofs=reference_proofs,recorded_unix=time.time(),maximum_archive_seconds=1800,maximum_source_bytes=8*1024**3,maximum_archive_bytes=4*1024**3))
 proof_root=P/'runs'/q['archive_bridge_id'];reference_archive=proof_root/'reference-tail.json'
 while not reference_archive.exists():
  assert time.time()+7200<q['stop_new_operations_unix'];progress('waiting_for_verified_reference_tail_archive');time.sleep(10)
 assert read(reference_archive)['replica_verified']
 results=[]
 for job in q['allowed_cases']:
  request=P/'incoming'/job/'request.json'
  while not request.exists():
   decision=P/'runs/short20k-study-control-20261212-a1/branch-search-decision.json'
   if '-branch-' in job and decision.exists() and read(decision)['status']=='no_four_reference_condition':break
   if time.time()+7200>=q['stop_new_operations_unix']:break
   progress('waiting_for_predeclared_selected_case',job=job);time.sleep(10)
  if not request.exists():
   row=dict(job=job,status='not_run_no_eligible_condition_or_global_headroom',Native_calls=0)
   write(O/'closures'/(job+'.json'),dict(request_id=job,skipped=True,source_jobs=[],reason=row['status'],recorded_unix=time.time()));results.append(row);continue
  assert time.time()+7200<q['stop_new_operations_unix'],'insufficient_original2h_case_headroom'
  document=read(request);assert document['job_id']==job and document['maximum_Train_CLI_calls']==1 and document['maximum_windows']==512 and document['automatic_retry'] is False
  assert document['Main_memory_bytes']==24*1024**3 and document['Native_memory_bytes']==16*1024**3
  selected=read(request.parent/'selected-condition.json');assert selected['reference_complete'] and selected['selection_closed_without_Test']
  target=B/'controls'/job;output=B/'readbacks'/job;assert not target.exists() and not output.exists()
  shutil.copytree(request.parent,target)
  for name,sha in document['files'].items():
   path=target/name;assert path.is_file() and path.stat().st_size<=16*1024**2 and hashlib.sha256(path.read_bytes()).hexdigest()==sha
  unit='dendr-timelearner2-'+job+'.service';progress('launching_one_preselected_search',job=job)
  subprocess.run(['systemd-run','--user','--unit='+unit,'--property=MemoryMax='+str(24*1024**3),'--property=MemorySwapMax=0','--property=TasksMax=512','--property=RuntimeMaxSec=32400','--property=KillMode=control-group','/usr/bin/python3','-B',str(target/'worker.py')],capture_output=True,text=True,check=True)
  launched=handle(job);assert int(launched['MainPID'])>0;write(O/(job+'-launch.json'),dict(job=job,handle=launched,request_sha256=hashlib.sha256(request.read_bytes()).hexdigest(),selected_condition=selected['case_id']))
  wait_closed(job);closed=closure(job);start_file=output/'case/case-start.json';start=read(start_file)['started_unix'] if start_file.exists() else None
  write(O/'closures'/(job+'.json'),dict(kind='dendr_timelearner2_closed_short_search_source',schema_version=1,request_id=job,source_jobs=[job],original_host='M40',all_controllers_and_Native_closed=True,proofs=[closed],recorded_unix=time.time(),case_started_unix=start,case_deadline_unix=None if start is None else start+7200,maximum_archive_seconds=600,maximum_source_bytes=8*1024**3,maximum_archive_bytes=4*1024**3))
  results.append(dict(job=job,status='closed_source_queued_for_archive',Native_closed=True,Train_CLI_calls_maximum=1))
  # Archive of this immutable closed source runs on Elder while the next
  # original case runs. No source tree is changed by the supervisor.
 assert len(results)==6
 write(O/'terminal.json',dict(execution='completed',validity='valid',source_operations='metadata_only',cases=results,maximum_Train_cases=6,scientific_DATA_decoders=0,Native_calls=0,automatic_retry=False,Test_launched=False))
 progress('closed_finite_six_case_search_queue')
except BaseException as error:write(O/'failure.json',dict(error=repr(error),traceback=traceback.format_exc(),automatic_retry=False,Native_calls=0,scientific_DATA_decoders=0));raise
