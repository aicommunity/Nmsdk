from pathlib import Path
import os,sys,json,concurrent.futures,ast
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
linux=r'''from pathlib import Path
import os,json,subprocess,shutil,datetime
B=Path(BASE)
units=json.loads(subprocess.check_output(['systemctl','--user','list-units','--all','--type=service','--output=json','timelearner-*'],text=True))
services=[]
for u in units:
 if u['active']!='active':continue
 props=subprocess.check_output(['systemctl','--user','show',u['unit'],'-p','MainPID','-p','ControlGroup','-p','MemoryCurrent','-p','MemoryPeak','-p','MemoryMax','-p','CPUUsageNSec'],text=True)
 d=dict(l.split('=',1)for l in props.splitlines());p=Path('/proc')/d['MainPID'];d['unit']=u['unit']
 if(p/'status').exists():d['proc']={l.split(':',1)[0]:l.split(':',1)[1].strip()for l in(p/'status').read_text().splitlines()if l.split(':',1)[0]in ['Name','VmRSS','VmHWM','VmSize','VmPeak','Threads']}
 cg=Path('/sys/fs/cgroup')/d.get('ControlGroup','').lstrip('/')
 d['cgroup']={n:(cg/n).read_text().strip()for n in ['memory.current','memory.peak','memory.events','cpu.stat','io.stat','memory.swap.current']if(cg/n).is_file()}
 services.append(d)
ds=[]
for p in [B,Path('/home/user'),Path('/mnt/disk2tb/Nmsdk-StructTrainExpData')]:
 if p.is_dir():
  d=shutil.disk_usage(p);ds.append(dict(path=str(p),free=d.free,total=d.total))
mem={k:int(v.split()[0])*1024 for k,v in(l.split(':',1)for l in Path('/proc/meminfo').read_text().splitlines())if k in ['MemTotal','MemAvailable','SwapTotal','SwapFree']}
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),worker=NAME,services=services,disks=ds,memory=mem,load=os.getloadavg())))
'''
windows=r'''from pathlib import Path
import sys,os,json,datetime
B=Path(BASE);S=B/'jobs'/JOB;C=B/'controls'/JOB;sys.path.insert(0,str(B/ACTOR))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
api,k=_kernel();m=api.Memory();import ctypes;m.length=ctypes.sizeof(m);api.check(api.memory_status(ctypes.byref(m)))
files={}
for p in list(S.glob('*/train/process-result.json'))+list(S.glob('*/train/process/result.json'))+list(S.glob('*/train/native/execution.json'))+[C/'failure.json',C/'terminal.json']:
 if p.is_file():
  v=json.loads(p.read_bytes());files[str(p.relative_to(B))]=({a:v[a]for a in v if a not in ['artifacts','traceback','final_state','initial_state','training_certificate','cases','events']}if p.name not in ['result.json','process-result.json']else v)
source_jobs={}
for p in C.glob('*-job.json'):
 v=json.loads(p.read_bytes());source_jobs[p.name]=dict(sha256=v.get('sha256'),model=v.get('configuration',{}).get('model',{}),keys=list(v))
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),worker=NAME,memory=dict(available=m.available_physical,total=m.total_physical),files=files,source_jobs=source_jobs)))
'''
tasks=[('Elder','11','/home/user/timelearner-refactor',None,None,'python3'),('M40','17','/media/user/Data/TimeLearnerRefactor',None,None,'python3'),('Jump12','12','/home/user/Nmsdk-experiments',None,None,'python3'),('Worker4','4','/home/user/Nmsdk-experiments',None,None,'python3'),('Win8','8','D:/Projects/TimeLearnerWorker','branch-ns-asymrm-C1nF-Cquarter-cold-pair-win8-20261201','source-report-cache-timing-4188fa7749db-20261201','C:/Python313/python.exe -X utf8'),('Win14','14','C:/Projects/TimeLearnerWorker','classic-rs-roundrobin-q4-cold-win14-20261201-r2','source-generated-catalogue-20261130','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8')]
results={}
with concurrent.futures.ThreadPoolExecutor(6) as pool:
 futures={}
 for name,ip,b,j,a,py in tasks:
  s=(linux if j is None else windows).replace('BASE',repr(b)).replace('NAME',repr(name)).replace('JOB',repr(j)).replace('ACTOR',repr(a));ast.parse(s)
  futures[pool.submit(remote,name+'-parallel-peak-followup-20261201',ip,s,py=py,timeout=60)]=name
 for f in concurrent.futures.as_completed(futures):
  n=futures[f]
  try:
   v=f.result();results[n]=v
   if 'services'in v:print(n,json.dumps(dict(memory=v['memory'],services=[{k:x.get(k)for k in ['unit','MainPID','MemoryPeak','MemoryCurrent','MemoryMax','proc']}for x in v['services']],disks=v['disks'],load=v['load'])))
   else:print(n,json.dumps(dict(memory=v['memory'],files={p:{k:x.get(k)for k in ['execution','training_outcome','completed_boundary','runtime_provenance','all_processes_closed','peak_job_memory_bytes','observed_limits','reason']}for p,x in v['files'].items()})))
  except Exception as e:results[n]=dict(error=repr(e));print(n,repr(e))
(T/'tl-parallel-peak-followup-20261201.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n','utf-8')
