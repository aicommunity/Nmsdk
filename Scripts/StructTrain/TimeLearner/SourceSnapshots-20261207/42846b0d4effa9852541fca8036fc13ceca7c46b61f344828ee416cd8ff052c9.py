from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import time,json,re,datetime
def read():
 v={k:int(x.split()[0])for k,x in(l.split(' ',1)for l in Path('/proc/vmstat').read_text().splitlines())if k in ['pswpin','pswpout','pgmajfault']};c=list(map(int,Path('/proc/stat').read_text().splitlines()[0].split()[1:]));d={}
 for line in Path('/proc/diskstats').read_text().splitlines():
  x=line.split()
  if re.fullmatch(r'sd[a-z]+|nvme[0-9]+n[0-9]+',x[2]):d[x[2]]=[int(x[i])for i in [5,9,12]]
 return v,c,d
a,ac,ad=read();t=time.monotonic();time.sleep(1);b,bc,bd=read();dt=time.monotonic()-t;ps={}
for n in ['memory','io','cpu']:
 p=Path('/proc/pressure')/n
 if p.is_file():ps[n]=p.read_text().strip()
total=sum(y-x for x,y in zip(ac,bc));print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),sample_seconds=dt,vm_delta={k:b[k]-a[k]for k in a},cpu_iowait_percent=100*(bc[4]-ac[4])/total if total else None,local_disks=[dict(device=k,read_MiB_s=(v[0]-ad[k][0])*512/1024**2/dt,write_MiB_s=(v[1]-ad[k][1])*512/1024**2/dt,busy_percent=(v[2]-ad[k][2])/10/dt)for k,v in bd.items()if k in ad],pressure=ps,parallel_throughput_benchmark=False)))
'''
with concurrent.futures.ThreadPoolExecutor(4)as pool:
 fs={pool.submit(remote,n+'-parallel-io-pressure-20261201',ip,s,timeout=45):n for n,ip in [('Elder','11'),('M40','17'),('Jump12','12'),('Worker4','4')]}
 for f in concurrent.futures.as_completed(fs):
  try:print(json.dumps(dict(worker=fs[f],result=f.result())))
  except Exception as e:print(json.dumps(dict(worker=fs[f],error=repr(e))))
