from pathlib import Path
import os,json,subprocess,concurrent.futures
T=Path(os.environ['TEMP'])
def run(name,ip,script,py='python3',timeout=55):
 cmd=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8']
 if ip!='12':cmd+=['-J','user@10.245.1.12']
 cmd+=['user@10.245.1.'+ip,py+' -B -']
 try:
  p=subprocess.run(cmd,input=script,text=True,encoding='utf8',capture_output=True,timeout=timeout);r=dict(rc=p.returncode,stdout=p.stdout,stderr=p.stderr)
 except Exception as e:r=dict(error=str(e))
 (T/('tl-cycle-'+name+'-20261130.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8');return name,r
scripts={
 'worker4-runtime':('4',r'''
from pathlib import Path
import json,subprocess
B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks/Jump12-Console0d-runtime-portability4-20261130-r2'
r={n:json.loads((O/n).read_bytes()) for n in ['owner.json','terminal.json','failure.json','runtime-candidates.json'] if(O/n).is_file()}
print(json.dumps(r));
'''),
 'jump12-runtime':('12',r'''
from pathlib import Path
import json
root=Path('/home/user/Nmsdk-operators');r=[]
for p in root.glob('**/*runtime*.json'):
 if len(p.relative_to(root).parts)>5 or p.stat().st_size>256*1024:continue
 try:v=json.loads(p.read_bytes())
 except Exception:continue
 if type(v)is dict and v.get('schema_version')==2 and str(v.get('executable',{}).get('path','')).endswith('/NeuroModelerConsole'):
  r.append(dict(path=str(p),executable=v['executable'],source_closure=v.get('source_closure'),runtime_fingerprint=v.get('runtime_fingerprint')))
print(json.dumps(r))
'''),
 'elder-capacity':('11',r'''
from pathlib import Path
import json,subprocess
B=Path('/home/user/timelearner-refactor');r={}
for name,path in [('builds',B),('home',Path('/home/user'))]:
 p=subprocess.run(['du','-x','-B1','--max-depth=1',str(path)],capture_output=True,text=True,timeout=45);r[name]=dict(rc=p.returncode,lines=p.stdout.splitlines(),stderr=p.stderr[-1000:])
print(json.dumps(r))
'''),
 'm40-classic11':('17',r'''
from pathlib import Path
import json,sys
A=Path('/media/user/Data/TimeLearnerRefactor/operators/matrix-python-guard89-0a0d-20261129');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
B=Path('/media/user/Data/TimeLearnerRefactor/readbacks');O=B/'stockpsi10-ns-classic-m40-20261130';r={}
for n in ['terminal.json','summary.json','job.json']:
 p=O/n
 if p.is_file():r[n]=dict(record=file_record(p),content=json.loads(p.read_bytes()))
for d in ['train','preflight','preflight-positive']:
 p=O/d
 r[d]=[str(f.relative_to(O)) for f in p.glob('*.json')]
print(json.dumps(r))
''')}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for name,r in pool.map(lambda kv:run(kv[0],*kv[1]),scripts.items()):
  print(name,json.dumps(r,ensure_ascii=True)[:1800])
