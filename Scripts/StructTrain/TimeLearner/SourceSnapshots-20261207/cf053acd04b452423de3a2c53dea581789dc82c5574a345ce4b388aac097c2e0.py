from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess,datetime,hashlib,shutil
B=Path(p['base']);rows=[]
for path in p['paths']:
 d=Path(path);row=dict(path=path,exists=d.exists())
 if d.is_dir():
  row['selected_files']=[dict(name=x.name,size=x.stat().st_size)for x in d.iterdir()if x.is_file()and(x.name.endswith('.json')or x.name in ['CMakeCache.txt','Test_PulseLib_StorageComponents'])]
  for name in ['terminal.json','failure.json','sdk-source.json','build-runtime.json']:
   q=d/name
   if q.is_file()and q.stat().st_size<20000:
    row[name]=json.loads(q.read_bytes())
  cache=d/'CMakeCache.txt'
  if cache.is_file():row['cache']={l.split('=',1)[0]:l.split('=',1)[1]for l in cache.read_text(errors='replace').splitlines()if l.startswith(('CMAKE_HOME_DIRECTORY:','NMSDK_DEPLOY_ROOT:','NMSDK_RESOURCE_ROOT:'))and'='in l}
  f=d/'Tests/Integration/Libraries/Test_PulseLib_NativeObserverCost.cpp'
  if f.is_file():row['test_source']=dict(size=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest())
 rows.append(row)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),rows=rows,new_Native_calls=0)))
'''
tasks=[('Jump12','12',dict(base='/home/user/Nmsdk-experiments',paths=['/home/user/Nmsdk-operators/observer-recorded-phase-Pulse0d-20261130','/home/user/Nmsdk-builds/Jump12-observer-profiles-sdk-20261130/runtime','/home/user/timelearner-refactor/readbacks/Jump12-observer-profiles-sdk-20261130'])),
 ('M40','17',dict(base='/media/user/Data/TimeLearnerRefactor',paths=['/media/user/Data/TimeLearnerRefactor/runtime-Linux-window2-build-agent-20261129','/media/user/Data/TimeLearnerRefactor/build-Linux-window2-build-agent-20261129']))]
def get(t):
 name,ip,p=t
 try:return dict(name=name,access='ok',observation=remote('observer-baseline-readiness-'+name+'-20261202',ip,'p='+repr(p)+'\n'+s,timeout=60))
 except Exception as e:return dict(name=name,access='failed',reason=str(e))
with ThreadPoolExecutor(max_workers=2)as pool:rows=list(pool.map(get,tasks))
(T/'tl-observer-baseline-readiness-20261202.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
for r in rows:
 if r['access']!='ok':print(r);continue
 v=r['observation'];print(json.dumps(dict(name=r['name'],rows=[{k:x for k,x in row.items()if k not in ['sdk-source.json','build-runtime.json','terminal.json']}for row in v['rows']]),ensure_ascii=False))
