from pathlib import Path
import json,os,sys,time,traceback,datetime
c=Path(sys.argv[1]);q=json.loads((c/'queue.json').read_bytes());root=Path(q['source']);out=Path(q['output']);sys.path.insert(0,str(root));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.owned_native_job import _identity,_same_process,_run_owned
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json

def write(f,v):
 with f.open('x',encoding='utf-8',newline='\n')as h:json.dump(v,h,indent=2,allow_nan=False);h.write('\n')
write(c/'owner.json',_identity());registry=Reservations.open_existing(Path(q['base'])/'resource-reservations.sqlite3');start=time.monotonic()
try:
 while True:
  assert time.monotonic()-start<10800 and not(c/'cancel.request').exists(),'cpp_gate_wait_or_cancel'
  owner=json.loads(Path(q['predecessor']).read_bytes())
  if not _same_process(owner)and registry.inspect()['reserved']['slots']==0:break
  t=c/'waiting.pending';t.write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),stage='waiting_for_closed_primary_archiver_and_free_slot'))+'\n');os.replace(t,c/'waiting.json');time.sleep(15)
 _source_snapshot(root,q['source_commit']);controls={n:file_record(c/n)for n in('worker.py','supervisor.py','queue.json','cpp-controls/declaration.json')}
 def guard():
  for n,v in controls.items():assert file_record(c/n)==v
 runtime=dict(schema_version=2,source_closure=dict(kind='traversal_codecs_complete_decision_gate',root=q['source_commit'],PulseLib=q['pulse_commit']),executable=file_record(Path(sys.executable)),app_ini=controls['queue.json'],compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='actual_Python11_and_complete_Cpp18'))
 runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(out/'runtime.json',runtime)
 code=_run_owned(runtime,['-B',str(c/'worker.py'),str(c)],root,out,out,[],registry,q['job'],dict(memory_bytes=4*1024**3,tasks=128,maximum_wall_seconds=3600),dict(minimum_free_bytes=4*1024**3,maximum_increment_bytes=3*1024**3),[out],control_guard=guard)
 write(c/'terminal.json',dict(returncode=code,result=json.loads((out/'test-result.json').read_bytes())if(out/'test-result.json').exists()else None,native_physics_executed=False,scientific_verdict=None));assert code==0
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
