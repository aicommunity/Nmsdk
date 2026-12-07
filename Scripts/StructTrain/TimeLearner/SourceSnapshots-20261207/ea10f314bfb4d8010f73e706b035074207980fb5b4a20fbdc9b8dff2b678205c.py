from pathlib import Path
import os,sys,json,concurrent.futures,datetime
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote
cfg=[('12','python3','/home/user/Nmsdk-experiments','jump12-h1-native12-reader4-20261203-r1','/home/user/Nmsdk-builds/Jump12-H1-native-SDK-20261203-r2/native-checks/jump12-h1-native12-reader4-20261203-r1'),
 ('17','python3','/media/user/Data/TimeLearnerRefactor','M40-inhibition-Classic-Ns-Gen-segei-20261203-r1','/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/M40-structural-inhibition-20261203/M40-inhibition-Classic-Ns-Gen-segei-20261203-r1'),
 ('8','C:/Python313/python.exe -X utf8','D:/Projects/TimeLearnerWorker','Win8-inhibition-Branch-Rs-Gen-segei-20261203-r1',None),
 ('14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8','C:/Projects/TimeLearnerWorker','Win14-inhibition-Branch-Ns-Preinh2_5-both-20261203-r1',None)]
script=r'''from pathlib import Path
import os,json,datetime,subprocess
B=Path(CONFIG['base']);j=CONFIG['job'];out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
roots=[B/'readbacks'/j,B/'jobs'/j,B/'controls'/j]
if CONFIG['primary']:roots.append(Path(CONFIG['primary']))
for R in roots:
 if not R.is_dir():continue
 row={}
 for name in ['terminal.json','failure.json','progress.json','owner.json','audit-result.json','native-result.json','build-before-native.json']:
  p=R/name
  if p.is_file():row[name]=json.loads(p.read_bytes())
 for name in ['controller.log','worker.log']:
  p=R/name
  if p.is_file():row[name]=p.read_text('utf8',errors='replace')[-1600:]
 ex=list(R.glob('*/train/native/execution.json'))+list(R.glob('train/native/execution.json'))
 row['executions']={str(p):json.loads(p.read_bytes()) for p in ex}
 row['top']=[p.name for p in R.iterdir()][:30]
 out[str(R)]=row
if os.name!='nt':out['unit']=subprocess.check_output(['systemctl','--user','show','tl-'+j,'-p','MainPID','-p','ActiveState','-p','SubState','-p','MemoryCurrent'],text=True)
print(json.dumps(out))
'''
def one(c):
 ip,py,b,j,primary=c
 s='CONFIG='+repr(dict(base=b,job=j,primary=primary))+'\n'+script
 r=remote('accepted-order-state-'+ip,ip,s,py=py)
 (T/('tl-accepted-order-state-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2)+'\n','utf8')
 brief={'worker':ip,'unit':r.get('unit')}
 for key,v in r.items():
  if not isinstance(v,dict):continue
  brief[key]={k:(x if k not in ('terminal.json','native-result.json','build-before-native.json','executions') else
                  {a:b for a,b in x.items() if a not in ('source_closure','tests','run_manifest','analysis','prepared','package','manifests')})
              for k,x in v.items() if k not in ('top',)}
 return brief
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,c)for c in cfg]):
  try:print(json.dumps(f.result())[:6500],flush=True)
  except Exception as e:print(repr(e),flush=True)
