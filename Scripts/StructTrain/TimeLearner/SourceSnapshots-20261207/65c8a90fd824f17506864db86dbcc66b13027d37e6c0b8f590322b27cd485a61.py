from pathlib import Path
import json,os,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-json-transport-a1';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True;c=b/'controls/windows-long-model-baseline-a2';out=b/'jobs/windows-long-model-baseline-a2';out.mkdir(exist_ok=False)
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_evidence import load

def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
try:
 runtime=load(c/'parent-runtime.json');result=execute(runtime,['-B','-X','utf8',str(c/'evaluate.py')],actor,out/'controller-process',memory_bytes=8*1024**3,maximum_processes=64,maximum_wall_seconds=3600,lock_file=b/'locks/python-controller.lock',cooperative_capture=False);write(out/'controller-result.json',result);assert result['execution']=='completed' and result['all_processes_closed'] and result['runtime_provenance']=='loaded_files_captured';assert load(out/'evaluation/terminal.json')['native_execution_and_observations_checked'];write(out/'terminal.json',dict(diagnostic_evaluation_checked=True,training_completed=False,scientific_verdict=None))
except BaseException as e:
 write(out/'exception.json',dict(reason=str(e),traceback=traceback.format_exc()));raise
