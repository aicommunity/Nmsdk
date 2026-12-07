from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''
from pathlib import Path
import json,sys,datetime
B=Path('D:/Projects/TimeLearnerWorker');sys.path.insert(0,str(B/'source-report-cache-timing-4188fa7749db-20261201'))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
from Scripts.StructTrain.TimeLearner.runtime import file_record
api,k=_kernel();job='win8-fast3-retained2-recognition-primary-20261203';C=B/'controls'/job;O=B/'jobs'/job;r={'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'task':task('TimeLearner-'+job),'records':{}}
for key,p in [('declaration_tests',C/'declaration-tests.json'),('bootstrap_failure',C/'bootstrap-failure.json'),('owner',O/'owner.json'),('limits',O/'limits-readback.json'),('terminal',O/'terminal.json'),('failure',O/'failure.json'),('progress',O/'progress.json')]:
 if p.exists():r[key]=json.loads(p.read_bytes());r['records'][key]=file_record(p)
if 'owner'in r:r['owner_identity_live']=live(api,k,r['owner'])
r['retained_recognition_main_live']=live(api,k,{'pid':14600,'executable':'C:/Python313/pythonw.exe','creation_filetime':'134407236722087974'})
print(json.dumps(r))
'''
r=remote('fast3-retained2-primary-current-20261203','8',s,py='C:/Python313/python.exe -X utf8',timeout=50);(T/'tl-fast3-retained2-primary-current-20261203.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps({k:v for k,v in r.items()if k not in ['terminal','limits','task']},ensure_ascii=False));print(json.dumps(r.get('terminal',{}),ensure_ascii=False)[:900])
