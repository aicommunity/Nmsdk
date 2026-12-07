from pathlib import Path
import sys,json,traceback,shutil
sys.dont_write_bytecode=True
c=Path(sys.argv[1]);q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);out=Path(q['output']);sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.owned_native_job import _identity,_same_process,_run_owned
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def load(p):return json.loads(p.read_bytes())
try:
 write(c/'owner.json',_identity());records={name:file_record(c/name)for name in('worker.py','parent.py','request.json')}
 def guard():
  for name,r in records.items():assert file_record(c/name)==r
 registry=Reservations.open_existing(Path(q['base'])/'resource-reservations.sqlite3');assert registry.inspect()['reserved']['slots']==0
 assert not _same_process(load(Path(q['controller'])/'supervisor-identity.json'))
 closures=[]
 for p in[Path(q['controller'])/'process/contained',*[Path(q['native'])/name/'process/contained'for name in('preflight','factor-preflight','train')]]:
  observed=inspect(p);assert observed['all_processes_closed'];closures.append(dict(path=str(p),binding=observed['binding']))
 write(out/'predecessor-closures.json',closures)
 available=int(next(s.split()[1]for s in Path('/proc/meminfo').read_text().splitlines()if s.startswith('MemAvailable:')))*1024
 assert available>26*1024**3 and shutil.disk_usage(out).free>6*1024**3
 _source_snapshot(source,q['source_commit'])
 runtime=dict(schema_version=2,source_closure=dict(kind='closed_Branch_Count24_primary_audit_and_projection',tool_root=q['source_commit']),executable=file_record(Path(sys.executable)),app_ini=records['request.json'],compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='production_full_train_audit_and_physical_DATA_projection'))
 runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(out/'runtime.json',runtime)
 code=_run_owned(runtime,['-B',str(c/'worker.py'),str(c)],source,out,out,[],registry,q['job_id'],dict(memory_bytes=24*1024**3,tasks=64,maximum_wall_seconds=7200),dict(minimum_free_bytes=4*1024**3,maximum_increment_bytes=2*1024**3),[out],control_guard=guard)
 write(c/'terminal.json',dict(returncode=code,analysis=load(out/'worker-terminal.json')if(out/'worker-terminal.json').is_file()else None,native_Train_not_restarted=True,scientific_verdict=None));assert code==0
except BaseException as e:write(c/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
