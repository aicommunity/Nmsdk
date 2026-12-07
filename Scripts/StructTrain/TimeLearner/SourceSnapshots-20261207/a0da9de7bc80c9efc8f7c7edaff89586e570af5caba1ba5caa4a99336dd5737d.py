from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''
from pathlib import Path
import json,sys,datetime
B=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(B/'source-ps-r6-20261202-r2'))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
from Scripts.StructTrain.TimeLearner.runtime import file_record
api,k=_kernel();job='win14-fast3-retained2-reader-20261203';C=B/'controls'/job;O=B/'jobs'/job;r={'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'task':task('TimeLearner-'+job),'records':{}}
for key,p in [('declaration_tests',C/'declaration-tests.json'),('bootstrap_failure',C/'bootstrap-failure.json'),('owner',O/'owner.json'),('limits',O/'limits-readback.json'),('terminal',O/'terminal.json'),('failure',O/'failure.json'),('restore_progress',O/'progress-restore.json'),('restoration',O/'restoration.json')]:
 if p.exists():r[key]=json.loads(p.read_bytes());r['records'][key]=file_record(p)
if 'owner'in r:r['owner_identity_live']=live(api,k,r['owner'])
r['prepared_model_catalogues']=[p.parent.name for p in (O/'by-model').glob('*/catalogue.json')]
print(json.dumps(r))
'''
r=remote('fast3-retained2-Win14-reader-current-20261203','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8',timeout=50);(T/'tl-fast3-retained2-Win14-reader-current-20261203.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps({k:v for k,v in r.items()if k not in ('records','terminal','restoration')},ensure_ascii=False))
if 'terminal'in r:print(json.dumps({k:v for k,v in r['terminal'].items()if k!='prepared_model_packages'},ensure_ascii=False))
