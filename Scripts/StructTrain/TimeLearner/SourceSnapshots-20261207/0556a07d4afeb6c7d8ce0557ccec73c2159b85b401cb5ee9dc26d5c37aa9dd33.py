from pathlib import Path
import sys,os,json,traceback
sys.dont_write_bytecode=True;base=Path('C:/Projects/TimeLearnerWorker');actor=base/'source-archived-repeat-fr283';sys.path.insert(0,str(actor));controls=base/'controls/classic-repaired-cap24-win14-fr395';log=(controls/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.prepared_count_training import run
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
try:
 api,k=_kernel();write(controls/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
 before=_source_snapshot(actor,'109c2ca194ce80df7d3bf8ffa0a156e9d6e29e52');write(controls/'source-before.json',before)
 for name in ['branch-frozen-followups-fr293','Branch-followups-primary-fr351']:
  assert not live(api,k,json.loads((base/'controls'/name/'owner.json').read_bytes()))
 run(controls)
 assert _source_snapshot(actor,'109c2ca194ce80df7d3bf8ffa0a156e9d6e29e52')==before
 write(controls/'controller-terminal.json',dict(execution='completed',native_training_closed=True,full_history_audit_pending=True,real_model_export_and_recognition_pending=True,scientific_verdict=None))
except BaseException as e:write(controls/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
