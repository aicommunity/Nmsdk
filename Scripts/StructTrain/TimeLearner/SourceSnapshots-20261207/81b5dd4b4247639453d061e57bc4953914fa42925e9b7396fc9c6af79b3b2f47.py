from pathlib import Path
import json,os,resource,subprocess,sys,traceback
resource.setrlimit(resource.RLIMIT_AS,(2*1024**3,2*1024**3));resource.setrlimit(resource.RLIMIT_CPU,(600,600));os.nice(10)
op=Path('/home/user/timelearner-refactor/requests/n0-length-full-source-preparation-ax22')
sys.path.insert(0,'/home/user/timelearner-refactor/source-n0-proposal-full-sdk-elder-aa10');sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.owned_native_job import _identity
def write(name,value):(op/name).write_text(json.dumps(value,indent=2)+'\n')
try:
 write('owner.json',_identity(os.getpid()))
 with(op/'prepare.stdout.log').open('xb')as out,(op/'prepare.stderr.log').open('xb')as err:p=subprocess.run([sys.executable,'-B',str(op/'prepare.py')],stdout=out,stderr=err,timeout=900)
 result=json.loads((op/'prepare.stdout.log').read_bytes());write('terminal.json',dict(returncode=p.returncode,source_prepared=result.get('kind')=='timelearner_n0_length_full_sdk_source_delivery',result=result))
 assert p.returncode==0 and result.get('kind')=='timelearner_n0_length_full_sdk_source_delivery','source_preparation_failed'
except BaseException as e:write('exception.json',dict(reason=str(e),traceback=traceback.format_exc()));raise
