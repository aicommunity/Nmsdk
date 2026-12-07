"""Audit all four existing closed cold trains and project their actual eligible DATA; no model execution."""
from pathlib import Path
import sys,os,json,hashlib,subprocess,datetime,time,threading,traceback,gc,shutil,_thread
sys.dont_write_bytecode=True
q=json.loads(PAYLOAD['request.json']);b=Path(q['base']);C=Path(q['control']);O=Path(q['output']);S=Path(q['actor']);begun=time.monotonic();sys.path.insert(0,str(S))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.physical_data_projection import project_file
from Scripts.StructTrain.TimeLearner import contained_process
from Scripts.StructTrain.TimeLearner.native_evidence import load
assert q['native_model_calls_allowed']==0 and len(q['cases'])==4 and not C.exists()and not O.exists()
assert file_record(Path(q['source_seal']['path']))==q['source_seal']and file_record(Path(q['data_marker']['path']))==q['data_marker']
assert load(Path(q['data_marker']['path']))['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3'
before=_source_snapshot(S,q['actor_commit']);assert before==load(Path(q['source_seal']['path']))
for case in q['cases']:
 state=contained_process.inspect(Path(case['source_case'])/'process/contained');assert state['binding']==case['native_binding']and state['all_processes_closed']
 for k in('job','execution','package'):assert file_record(Path(case[k]['path']))==case[k]
cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
assert cg.name=='timelearner-'+q['job_id']+'.service'and(cg/'memory.max').read_text().strip()==str(q['memory_bytes'])and(cg/'memory.swap.max').read_text().strip()=='0'and(cg/'pids.max').read_text().strip()=='128'
pool=Reservations.open_existing(b/'resource-reservations.sqlite3');io=Reservations.open_existing(b/'report-reservations.sqlite3');assert pool.capacity==dict(memory_bytes=16*1024**3,disk_bytes=24*1024**3,slots=1)
assert not any(x['state']=='held'for x in pool.inspect()['leases'])and not any(x['state']=='held'for x in io.inspect()['leases'])
assert shutil.disk_usage(b).free>=q['minimum_free_bytes']+q['disk_bytes']
available=int(next(x.split()[1]for x in Path('/proc/meminfo').read_text().splitlines()if x.startswith('MemAvailable:')))*1024
assert available>=q['memory_bytes']+q['minimum_available_memory_bytes']
resources=[dict(path=str(C),access='write'),dict(path=str(O),access='write'),dict(path=str(S),access='read'),*[dict(path=x['source_case'],access='read')for x in q['cases']]]
lease=pool.reserve(q['job_id'],resources,ttl_seconds=600,demands={k:q[k]for k in('memory_bytes','disk_bytes','slots')});iol=None;thread=None;stop=threading.Event();errors=[];rows=[]
def write(p,v):
 encoded=(json.dumps(v,indent=2,allow_nan=False)+'\n').encode();assert len(encoded)<=128*1024**2
 with p.open('xb')as f:f.write(encoded);f.flush();os.fsync(f.fileno())
def guard():
 assert not errors,json.dumps(errors)
 assert time.monotonic()-begun<q['maximum_seconds']-60
 assert shutil.disk_usage(b).free>=q['minimum_free_bytes']
 assert int(next(x.split()[1]for x in Path('/proc/meminfo').read_text().splitlines()if x.startswith('MemAvailable:')))*1024>=q['minimum_available_memory_bytes']
 assert sum(_allocated_output_bytes(p)for p in(C,O)if p.exists())<=q['maximum_output_bytes']
 pool.heartbeat(lease['token'],ttl_seconds=600)
 if iol:io.heartbeat(iol['token'],ttl_seconds=600)
try:
 iol=io.reserve(q['job_id'],resources+[dict(path=str(b/'bounded-primary-io'),access='write')],ttl_seconds=600)
 C.mkdir();O.mkdir()
 for n,raw in PAYLOAD.items():(C/n).write_bytes(raw)
 write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=cg.name,invocation_id=os.environ['INVOCATION_ID'],cgroup=str(cg)))
 write(O/'quantity-reservation.json',lease);write(O/'IO-reservation.json',iol);write(O/'source-before.json',before)
 for args in [['init','-q'],['config','core.autocrlf','false'],['add','.'],['-c','user.name=TimeLearner Operator','-c','user.email=operator@localhost','commit','-qm','Seal full primary audit and actual DATA projection of four closed frequency trains']]:subprocess.run(['git','-C',str(C),*args],check=True,capture_output=True)
 def watch():
  while not stop.wait(5):
   try:guard()
   except BaseException as e:
    errors.append(dict(type=type(e).__name__,reason=str(e),traceback=traceback.format_exc()))
    try:write(O/'first-monitor-failure.json',errors[0])
    finally:_thread.interrupt_main()
    return
 thread=threading.Thread(target=watch,daemon=True);thread.start()
 for case in q['cases']:
  out=O/case['case'];out.mkdir();native=Path(case['source_case'])/'native'
  write(out/'phase-start.json',dict(phase='full-production-Train-audit',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),source=case))
  try:
   guard();job=load(Path(case['job']['path']));execution=load(Path(case['execution']['path']));assert execution['training_outcome']==case['outcome']and execution['completed_boundary']==case['completed_boundary']
   audit=audit_execution('train',native,job)
   assert audit['training_outcome']==case['outcome']and audit['completed_boundary']==case['completed_boundary']
   write(out/'production-training-audit.json',audit)
   data=None;del audit;gc.collect();guard()
   if case['outcome']in('exact','budget_exhausted','search_unresolved'):
    data=project_file(Path(case['package']['path']),out/'actual-solo-DATA.json',expected_bytes=case['package']['size'],expected_sha256=case['package']['sha256'],maximum_source_bytes=1024**3,maximum_output_bytes=128*1024**2)
    write(out/'actual-DATA-projection.json',data)
   for k in('job','execution','package'):assert file_record(Path(case[k]['path']))==case[k]
   row=dict(case=case['case'],status='full_primary_audit_passed',training_outcome=case['outcome'],completed_boundary=case['completed_boundary'],audit=file_record(out/'production-training-audit.json'),DATA=data,native_model_calls=0,classification_assessed=False,scientific_verdict=None)
  except Exception as e:
   row=dict(case=case['case'],status='audit_or_projection_failed',reason=str(e),traceback=traceback.format_exc(),original_source_retained=True,native_model_calls=0,scientific_verdict=None)
  write(out/'terminal.json',row);rows.append(row);gc.collect();guard()
 after=_source_snapshot(S,q['actor_commit']);assert before==after;write(O/'source-after.json',after)
 write(O/'terminal.json',dict(execution='completed',all_four_attempted=True,cases=rows,all_audits_and_eligible_projections_passed=all(x['status']=='full_primary_audit_passed'for x in rows),source_unchanged=True,native_model_calls=0,external_archival_pending=True,MemoryPeak=(cg/'memory.peak').read_text().strip(),scientific_verdict=None))
except BaseException as e:
 if O.is_dir():write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),monitor_errors=errors,original_sources_preserved=True,no_automatic_native_retry=True))
 raise
finally:
 stop.set()
 if thread:thread.join(15)
 if iol:io.release(iol['token'],note='Closed4 primary audit/DATA reader ended; no model was run and original source files retained.')
 pool.release(lease['token'],note='Owned bounded reader ended; all output retained, no model calculation, capacities unchanged.')
