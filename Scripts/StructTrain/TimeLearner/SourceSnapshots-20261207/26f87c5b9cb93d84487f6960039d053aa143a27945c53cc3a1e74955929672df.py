from pathlib import Path
import sys,json,traceback
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/Nmsdk-operators/primary-audit-fp37')
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.native_evidence import load
p=Path('/home/user/Nmsdk-experiments/Windows14-q3-full-primary-audit-fq66/restored/training-result/train/native');out=Path('/home/user/Nmsdk-experiments/Windows14-q3-full-primary-audit-fq66')
try:
 r=audit_execution('train',p,load(p/'job.json'));(out/'full-primary-audit.json').write_text(json.dumps(r,indent=2,allow_nan=False)+chr(10),encoding='utf-8')
except BaseException as e:
 (out/'audit-error.json').write_text(json.dumps(dict(error=str(e),traceback=traceback.format_exc()),indent=2)+chr(10),encoding='utf-8');raise
