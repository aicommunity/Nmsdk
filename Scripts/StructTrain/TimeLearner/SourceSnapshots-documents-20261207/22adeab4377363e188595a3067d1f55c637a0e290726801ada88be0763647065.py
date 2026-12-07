from pathlib import Path
from datetime import datetime,timezone
import json,os,sys,time,traceback
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());b=Path(d['base']);actor=Path(d['actor']);out=Path(d['output']);sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.owned_native_job import _identity,_run_owned
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def state(value):
 temp=out/'state.new';temp.write_text(json.dumps(dict(observed_utc=datetime.now(timezone.utc).isoformat(),**value),indent=2)+'\n');os.replace(temp,out/'state.json')
def guard():
 _source_snapshot(actor,d['source_root']);assert all(file_record(Path(r['path']))==r for r in d['inputs']);assert file_record(c/'worker.py')['sha256']==d['worker_sha256']
try:
 write(out/'owner.json',_identity());begun=time.monotonic();results=[]
 for index,case in enumerate(d['cases']):
  guard();assert time.monotonic()-begun<18600 and not(out/'cancel.request').exists();registry=Reservations.open_existing(b/'resource-reservations.sqlite3');assert registry.inspect()['reserved']['slots']==0
  leaf=out/case['id'];leaf.mkdir();controller=leaf/'controller';controller.mkdir();state(dict(case=case['id'],stage='running_native_paired_cadence_control',native_trials=8,scientific_verdict=None))
  runtime=dict(schema_version=2,source_closure=dict(kind='frozen_Classic_count_short_cadence_control',tool_root=d['source_root'],worker_sha256=d['worker_sha256']),executable=file_record(Path(sys.executable)),app_ini=file_record(c/'specification.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='same fixed model and cadence, reset policy contrast'))
  runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(controller/'runtime.json',runtime)
  code=_run_owned(runtime,['-B',str(c/'worker.py'),str(c),str(index)],actor,controller,leaf/'measurement',[leaf/'measurement/run/process/contained'],registry,case['job_id'],dict(memory_bytes=2*1024**3,tasks=128,maximum_wall_seconds=9000),dict(minimum_free_bytes=8*1024**3,maximum_increment_bytes=2*1024**3),[leaf],control_guard=guard)
  assert code==0 and registry.inspect()['reserved']['slots']==0,'cadence_case_not_completed_or_not_closed'
  result=json.loads((leaf/'measurement/terminal.json').read_bytes());assert result['validity']=='valid'and result['complete_contiguous_observations_verified']and result['frozen_model_verified'];results.append(dict(id=case['id'],result=result))
 write(out/'terminal.json',dict(execution='completed',validity='valid',results=results,total_trials=16,rotation=1,target_position=7,cadence='short',model_revision=d['model_revision'],threshold=d['threshold'],training_performed=False,threshold_selected=False,all_target_positions_in_continuous_stream_verified=False,scientific_verdict=None));state(dict(stage='completed_paired_cadence_control',scientific_verdict=None))
except BaseException as e:
 write(out/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),restart_performed=False,scientific_verdict=None));raise
