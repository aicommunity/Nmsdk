from tl_remote_api_20261130 import *
import concurrent.futures,shutil
s=r'''from pathlib import Path
import hashlib,json,sys
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/matrix-python-guard89-0a0d-20261129';sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner import linux_count_training as worker
old='stockgen-ns-classic-roundrobin1-m40-20261130'
for p in [B/'readbacks'/(old+'-controller')/'process/contained']+[B/'readbacks'/old/v/'process/contained'for v in ['preflight','factor-preflight','train']]:assert inspect(p)['all_processes_closed']
request=B/'requests/stockgen-ns-classic-geometry2-m40-20261130/request.json';q=json.loads(request.read_bytes());assert q['operation']=='train'and not(B/'readbacks'/q['job_id']).exists();print(json.dumps(dict(request_sha256=hashlib.sha256(request.read_bytes()).hexdigest(),result=worker.launch(request))))
'''
def win14():
 old=T/'Win14-NsGen-cap8-cap32-four-full-Train-audits-20261130-controls';j='Win14-NsGen-cap8-cap32-four-full-Train-audits-20261130-r2';D=T/(j+'-controls');D.mkdir();w=(old/'worker.py').read_text('utf8');assert w.count("job['configuration']['search']['normalization']")==1;w=w.replace("job['configuration']['search']['normalization']","job['configuration']['model']['normalization']");ast.parse(w,feature_version=(3,14));(D/'worker.py').write_text(w,'utf8');q=json.loads((old/'request.json').read_bytes());q.update(job_id=j,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');p=pack_controls(D,'Audit actual Win14 Ns normalization field in native ModelSpec; retain earlier pre-audit failure');p.update(q=q,sha256=p['pack_sha256']);prep=json.loads((T/'timelearner-Win8-full-primary-template-controls-20261130.json').read_bytes())['prepare.py'];prep=prep.replace("B=Path('D:/Projects/TimeLearnerWorker')","B=Path('C:/Projects/TimeLearnerWorker')").replace("C:\\\\Python313\\\\python.exe","C:\\\\Users\\\\User\\\\AppData\\\\Local\\\\Python\\\\pythoncore-3.14-64\\\\python.exe").replace("feature_version=(3,13)","feature_version=(3,14)");assert 'Python313'not in prep;return remote('Win14-four-Ns-actual-Train-audit-r2-dispatch','14',prep+'\nprepare('+repr(p)+')\n',py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe')
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'M40-Classic-geometry2-actual-dispatch','17',s):'M40',e.submit(win14):'Win14'}
 for f in concurrent.futures.as_completed(fs):print(fs[f],f.result())
