from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import os,sys,json,subprocess,datetime,shutil,time
B=Path(BASE);sys.path.insert(0,str(B/ACTOR));from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
pool=Reservations.open_existing(B/'resource-reservations.sqlite3').inspect();held=[x for x in pool['leases']if x['state']=='held']
cpu=json.loads(subprocess.check_output(['lscpu','-J'],text=True))
disks=[]
for path in [B,Path('/home/user'),Path('/mnt/disk2tb/Nmsdk-StructTrainExpData'),Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')]:
 if path.exists():
  d=shutil.disk_usage(path);mount=json.loads(subprocess.check_output(['findmnt','-J','-T',str(path),'-o','TARGET,SOURCE,FSTYPE'],text=True));disks.append(dict(path=str(path),free=d.free,total=d.total,mount=mount))
mem={k:int(v.split()[0])*1024 for k,v in (l.split(':',1)for l in Path('/proc/meminfo').read_text().splitlines())if k in ['MemTotal','MemAvailable','SwapTotal','SwapFree']}
extra={}
if NAME=='Elder':
 O=B/'readbacks/Elder-ClassicNs-quarter-length8-pair-20261201';f=json.loads((O/'failure.json').read_bytes());extra=dict(failure=f,metadata_files=[p.name for p in O.glob('*.json')]);out=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Elder-ClassicNs-quarter-length8-pair-20261201');extra['output_phases']=[p.name for p in out.iterdir()];extra['process_results']={p.parent.parent.name:json.loads(p.read_bytes())for p in out.glob('*/process/result.json')}
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),worker=NAME,cpu=cpu,memory=mem,disks=disks,registry=dict(capacity=pool['capacity'],reserved=pool['reserved'],held=[{k:x[k]for k in ['job_id','demands','state']}for x in held]),extra=extra)))
'''
tasks=[('Elder','11','/home/user/timelearner-refactor','operators/generated-json-197819aee79e-20261201'),('M40','17','/media/user/Data/TimeLearnerRefactor','operators/report-cache-timing-4188fa7749db-20261201'),('Jump12','12','/home/user/Nmsdk-experiments','operators/frozen-cadence-91d2b4f25720-20261201'),('Worker4','4','/home/user/Nmsdk-experiments','operators/publication-LT-67050207245b-20261201')]
with concurrent.futures.ThreadPoolExecutor(4)as pool:
 fs={pool.submit(remote,n+'-parallel-capacity-20261201',ip,s.replace('BASE',repr(b)).replace('ACTOR',repr(a)).replace('NAME',repr(n)),timeout=60):n for n,ip,b,a in tasks}
 for f in concurrent.futures.as_completed(fs):
  n=fs[f]
  try:
   v=f.result();print(json.dumps(v,ensure_ascii=False))
  except Exception as e:print(json.dumps(dict(worker=n,error=repr(e))))
