from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
win=r'''from pathlib import Path
import json,datetime,hashlib
B=Path(p['base']);O=B/'jobs'/p['job'];C=B/'controls'/p['job'];rows=[];files={}
for path in O.glob('*-result.json'):
 r=json.loads(path.read_bytes());rows.append(dict(phase=r['phase'],counts={k:r['counts'][k]for k in ['TP','FP','FN','TN']},Native_peak_bytes=r['Native_peak_bytes'],Native_wall_seconds=r['Native_wall_seconds']))
for path in [C/'progress.json',C/'failure.json',C/'startup-failure.json',O/'failure.json',O/'terminal.json']:
 if path.is_file():files[str(path.relative_to(B))]=dict(size=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),value={k:x for k,x in json.loads(path.read_bytes()).items()if k not in ['cases','trials','traceback','results']})
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),completed_cases=rows,files=files,new_Native_calls=0)))
'''
elder=r'''from pathlib import Path
import time,json,datetime
def cpu():return list(map(int,Path('/proc/stat').read_text().splitlines()[0].split()[1:9]))
def disk():
 return {v[2]:list(map(int,v[3:]))for v in [l.split()for l in Path('/proc/diskstats').read_text().splitlines()]if v[2]=='sda'}
def psi():return {kind:Path('/proc/pressure',kind).read_text().strip()for kind in ['io','memory']}
def native_io():
 p=Path('/proc/342762/io')
 return p.read_text().strip()if p.exists()else None
a=cpu();d0=disk();p0=psi();io0=native_io();t=time.monotonic();time.sleep(12);dt=time.monotonic()-t;b=cpu();d1=disk();io1=native_io();delta=[v-u for u,v in zip(a,b)];dv=[v-u for u,v in zip(d0['sda'],d1['sda'])]
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),sample_seconds=dt,cpu_iowait_percent=100*delta[4]/sum(delta),sda=dict(busy_percent=dv[9]/dt/10,write_MiB_s=dv[6]*512/dt/1024**2),pressure_before=p0,pressure_after=psi(),Native_io_before=io0,Native_io_after=io1,read_only=True,new_Native_calls=0)))
'''
tasks=[('Win8','8','C:/Python313/python.exe -X utf8','p='+repr(dict(base='D:/Projects/TimeLearnerWorker',job='branch-ns-quarter-cadence32-parallel4-win8-20261201'))+'\n'+win),
 ('Win14','14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8','p='+repr(dict(base='C:/Projects/TimeLearnerWorker',job='classic-rs-quarter-budget32-cold-win14-20261201'))+'\n'+win),
 ('Elder','11','python3',elder)]
def collect(t):
 name,ip,py,s=t
 try:return dict(name=name,access='ok',observation=remote('parallel-resource-followup-'+name+'-20261202',ip,s,py=py,timeout=60))
 except Exception as e:return dict(name=name,access='failed',reason=str(e))
with ThreadPoolExecutor(max_workers=3)as pool:rows=list(pool.map(collect,tasks))
(T/'tl-parallel-capacity-followup-20261202.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
for r in rows:
 if r['access']!='ok':print(r);continue
 v=r['observation']
 if r['name']=='Elder':print(json.dumps(dict(name=r['name'],**v),ensure_ascii=False))
 else:print(json.dumps(dict(name=r['name'],completed=len(v['completed_cases']),Native_peak_bytes=max([r['Native_peak_bytes']for r in v['completed_cases']],default=None),files=v['files']),ensure_ascii=False))
