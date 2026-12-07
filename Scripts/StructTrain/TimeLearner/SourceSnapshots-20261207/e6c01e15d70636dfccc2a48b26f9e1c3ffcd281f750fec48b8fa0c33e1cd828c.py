from pathlib import Path
import os,sys,json,subprocess
sys.dont_write_bytecode=True;os.environ['PYTHONDONTWRITEBYTECODE']='1'
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-terminal-physical-data8-win-a4';sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution,_load_source_case
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation,score_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.collector_provenance import frozen_digest

def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
def git(p,*args):return subprocess.check_output(['git','-C',str(p),*args],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()

old=b/'jobs/windows-terminal-data8-console2-a4';declared=b/'controls/terminal-physical-data8-console2-win-a4'
old_controls=load(old/'controls.json');assert git(declared,'rev-parse','HEAD')==old_controls['commit'];assert not git(declared,'status','--porcelain')
manifest=load(declared/'runtime.json');assert source_closure(source)==manifest['source_closure'];assert manifest['source_closure']['root']['head']=='de5287ca0ae54dc1de9334992bec27c527543d6e'
assert load(b/'jobs/windows-terminal-physical-data8-native86-a4/terminal.json')['native_checks_passed'] is True
assert load(b/'jobs/windows-terminal-physical-data8-python3-a4/terminal.json')['python_checks_passed'] is True
assert load(old/'terminal.json')['console_DATA_checks_passed'] is False
inputs=load(declared/'inputs.json');assert {n:frozen_digest(Path(n),64*1024**2) for n in inputs}==inputs
expected=load(declared/'fixture-response-counts.json');runtime=Path(manifest['executable']['path']).parent
assert file_record(runtime/'NeuroModelerConsole.exe')==manifest['executable'];assert file_record(runtime/'NeuroModelerConsole.ini')==manifest['app_ini']
for k,v in manifest['loader_environment'].items():
 if v is None:os.environ.pop(k,None)
 else:os.environ[k]=v
name='windows-terminal-data8-console2-recovery-a5';out=b/'jobs'/name;controls=b/'controls/terminal-physical-data8-console2-recovery-win-a5'
assert not out.exists() and not controls.exists();out.mkdir();controls.mkdir();(controls/'producer.py').write_bytes(Path(__file__).read_bytes());(controls/'.gitattributes').write_text('* -text\n')
write(controls/'declaration.json',dict(original_controls=old_controls,original_terminal=load(old/'terminal.json'),reason='Original native Classic process completed; operator omitted required original primary source in audit_execution. Keep original failure unchanged, audit saved Classic with its declared source and execute Branch once.',source_case_files=inputs,scientific_verdict=None))
git(controls,'init','-q');git(controls,'config','user.name','TimeLearner Agent');git(controls,'config','user.email','timelearner@local');git(controls,'config','core.autocrlf','false');git(controls,'add','-f','.');git(controls,'commit','-qm','Recover original Console audit with original primary source without rerunning Classic')
rows=[];passed=False
try:
 for top in ('Classic','Branch'):
  job=load(declared/(top+'-job.json'));source_file=next(Path(n) for n in inputs if Path(n).name=='physical-data-frozen-'+top+'-model-data.json');source_case=_load_source_case('physical-model-evaluate',source_file)
  case=out/top.lower();case.mkdir()
  if top=='Classic':
   original_case=old/'classic';native=original_case/'native';result=load(original_case/'process-result.json');reused=True
   assert result['all_processes_closed'] and result['execution']=='completed' and result['validity']=='valid' and result['runtime_provenance']=='loaded_files_captured'
  else:
   assert not (old/'branch').exists();native=case/'native';reused=False
   result=execute(manifest,['--timelearner-physical-model-evaluate',str(declared/(top+'-job.json')),'--timelearner-output',str(native)],runtime,case/'process',memory_bytes=3*1024**3,maximum_processes=32,maximum_wall_seconds=900,lock_file=b/'locks/worker.lock',cooperative_capture=True)
  write(case/'process-result.json',result)
  assert result['execution']=='completed' and result['all_processes_closed'] and result['validity']=='valid' and result['runtime_provenance']=='loaded_files_captured',(top,result)
  audit=audit_execution('physical-model-evaluate',native,job,source_case)
  spec,observations=load_physical_model_data_evaluation(native/'evaluation.json');model=load(native/'model.json');metrics=score_physical_model_data_evaluation(spec,observations,model)
  assert len(observations)==2 and all(o['valid'] and o['complete'] for o in observations) and load(native/'model-after.json')==model
  assert [dict(label=o['label'],spike_count=o['spike_count']) for o in observations]==expected[top]
  write(case/'audit.json',audit);write(case/'metrics.json',metrics);rows.append(dict(topology=top,native_directory=str(native),original_native_execution_reused=reused,model_revision=model['model_revision'],metrics=metrics,execution=load(native/'execution.json')))
 after={n:frozen_digest(Path(n),64*1024**2) for n in inputs};assert after==inputs and source_closure(source)==manifest['source_closure'];assert not git(declared,'status','--porcelain');write(out/'inputs-after.json',after);passed=True
finally:write(out/'terminal.json',dict(console_DATA_checks_passed=passed,expected_processes=2,expected_observations=4,original_a4_failure_preserved=True,scientific_worker_admitted=False,scientific_verdict=None))
write(out/'result.json',dict(cases=rows,passed=passed,scientific_verdict=None));print(json.dumps(dict(job=name,passed=passed,controls=git(controls,'rev-parse','HEAD'),original_Classic_reused=True,processes=len(rows),observations=4,scientific_verdict=None)))
