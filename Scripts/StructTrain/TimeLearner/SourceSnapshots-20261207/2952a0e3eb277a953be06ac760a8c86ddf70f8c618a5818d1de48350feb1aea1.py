from tl_remote_api_20261130 import *
import concurrent.futures
s17=r'''from pathlib import Path
import json,subprocess,sys
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/matrix-python-guard89-0a0d-20261129';sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.runtime import file_record
j='stockgen-ns-classic-roundrobin1-m40-20261130';O=B/'readbacks'/j;r={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','preflight-accepted.json']if(O/n).is_file()};r['closures']={k:inspect(p)for k,p in [('controller',B/'readbacks'/(j+'-controller')/'process/contained'),('preflight',O/'preflight/process/contained'),('factor-preflight',O/'factor-preflight/process/contained'),('train',O/'train/process/contained')]};p=O/'train/native/train_stopped_summary.json';s=json.loads(p.read_bytes());r['summary']={k:s[k]for k in ['parameters','reason','model_epoch','model_revision','composite_counters']if k in s};r['summary_record']=file_record(p);r['controls']=dict(commit=subprocess.check_output(['git','-C',str(B/'requests'/j),'rev-parse','HEAD'],text=True).strip(),request=file_record(B/'requests'/j/'request.json'));q=B/'requests/stockgen-ns-classic-geometry2-m40-20261130/request.json';r['next_request']=json.loads(q.read_bytes())if q.is_file()else None;r['next_request_path']=str(q);print(json.dumps(r))
'''
s14=r'''from pathlib import Path
import json,sys
B=Path('C:/Projects/TimeLearnerWorker');O=B/'controls/Win14-NsGen-cap8-cap32-four-full-Train-audits-20261130';sys.path.insert(0,str(B/'source-generated-catalogue-20261130'));from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();r={n:json.loads((O/n).read_bytes())for n in ['owner.json','terminal.json','failure.json']if(O/n).is_file()};r['live']=live(api,k,r['owner.json'])if'owner.json'in r else False;out=B/'jobs'/O.name;r['completed_cases']=[p.name for p in out.glob('*-result.json')];print(json.dumps(r))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'M40-RR-terminal-and-next-declaration','17',s17):'M40',e.submit(remote,'Win14-four-audits-current','14',s14,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'):'Win14'}
 for f in concurrent.futures.as_completed(fs):
  k=fs[f];v=f.result();print(k,json.dumps({a:b for a,b in v.items()if a not in ['closures','next_request']})[:3000]);print(k,'closed?',{n:x['all_processes_closed']for n,x in v.get('closures',{}).items()},'next exists',v.get('next_request')is not None)
