from pathlib import Path
import datetime,json,sys,time,traceback,os,shutil
c=Path(sys.argv[1]);q=json.loads((c/'queue.json').read_bytes());b=Path(q['base']);source=Path(q['source']);out=Path(q['output']);sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.owned_native_job import _identity,_same_process,_run_owned
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',_identity());registry=Reservations.open_existing(b/'resource-reservations.sqlite3');start=time.monotonic();records={n:file_record(c/n)for n in('worker.py','supervisor.py','queue.json')}
def guard():
 for n,v in records.items():assert file_record(c/n)==v,'audit_controls_changed'
 assert file_record(Path(q['request']['path']))==q['request'],'original_request_changed'
try:
 while True:
  guard();assert time.monotonic()-start<50000 and not(c/'cancel.request').exists(),'audit_wait_budget_or_cancel';identity=load(Path(q['controller'])/'supervisor-identity.json');assert identity==q['predecessor_owner'],'predecessor_identity_changed';live=_same_process(identity)
  if not live and registry.inspect()['reserved']['slots']==0:break
  p=c/'waiting.pending';p.write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),predecessor_live=live,waiting_for='exact_Train_supervisor_and_all_children_closed_then_free_slot'))+'\n');os.replace(p,c/'waiting.json');time.sleep(30)
 units=[]
 for p in [Path(q['controller'])/'process/contained',*[Path(q['native'])/n/'process/contained'for n in('preflight','factor-preflight','train')]]:
  v=inspect(p);assert v['all_processes_closed'];units.append(dict(directory=str(p),binding=v['binding']))
 write(c/'predecessor-closure.json',dict(owner=q['predecessor_owner'],units=units));_source_snapshot(source,q['commit']);available=int(next(t.split()[1]for t in Path('/proc/meminfo').read_text().splitlines()if t.startswith('MemAvailable:')))*1024;assert available>=26*1024**3 and registry.inspect()['capacity']['memory_bytes']>=24*1024**3 and shutil.disk_usage(b).free>=10*1024**3,'audit_capacity_not_ready'
 runtime=dict(schema_version=2,source_closure=dict(kind='closed_q3_primary_audit_and_physical_projection',tool_root=q['commit']),executable=file_record(Path(sys.executable)),app_ini=records['queue.json'],compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='production_full_audit_actual_q3_train_then_DATA_projection'));runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(out/'runtime.json',runtime)
 code=_run_owned(runtime,['-B',str(c/'worker.py'),str(c)],source,out,out,[],registry,q['job'],dict(memory_bytes=24*1024**3,tasks=64,maximum_wall_seconds=7200),dict(minimum_free_bytes=8*1024**3,maximum_increment_bytes=2*1024**3),[out],control_guard=guard);terminal=load(out/'worker-terminal.json')if(out/'worker-terminal.json').exists()else None;write(c/'terminal.json',dict(returncode=code,analysis=terminal,no_native_Train_started_or_restarted=True,classification_performed=False,scientific_verdict=None));assert code==0 and terminal['validity']=='valid','q3_audit_failed_preserved'
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),no_native_restart=True,scientific_verdict=None));raise
