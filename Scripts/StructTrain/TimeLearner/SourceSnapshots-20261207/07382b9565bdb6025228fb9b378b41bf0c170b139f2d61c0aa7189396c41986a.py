from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,sys,json,datetime
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
COMMON=r"""from pathlib import Path
import os,time,json,datetime,shutil,subprocess,re
GiB=1024**3

def usage(root):
 root=Path(root);t=time.monotonic();n=b=allocated=0;errors=[];rows=[]
 if not root.is_dir():return dict(path=str(root),exists=False)
 for current,dirs,files in os.walk(root,followlinks=False):
  dirs[:]=[d for d in dirs if d!='.git' and not Path(current,d).is_symlink()]
  for name in files:
   q=Path(current,name)
   try:
    if q.is_symlink():continue
    st=q.stat();n+=1;b+=st.st_size;allocated+=getattr(st,'st_blocks',0)*512
   except OSError as e:errors.append(str(e));continue
   if n>=40000:return dict(path=str(root),files=n,logical_bytes=b,allocated_bytes=allocated or None,truncated=True,errors=errors[:5],elapsed_seconds=time.monotonic()-t)
 return dict(path=str(root),files=n,logical_bytes=b,allocated_bytes=allocated or None,truncated=False,errors=errors[:5],elapsed_seconds=time.monotonic()-t,may_be_growing=True)

def volumes():
 out=[]
 for name in p['volumes']:
  path=Path(name)
  if path.exists():
   d=shutil.disk_usage(path);out.append(dict(path=str(path),free_bytes=d.free,total_bytes=d.total))
 return out

def case_peaks():
 out=[]
 for file in Path(p['output']).glob('*-result.json'):
  if file.stat().st_size>8*1024**2:continue
  q=json.loads(file.read_bytes());out.append(dict(phase=q.get('phase'),Native_peak_bytes=q.get('Native_peak_bytes'),Native_wall_seconds=q.get('Native_wall_seconds')))
 return out
"""
LIN=r"""
def snap():
 c=list(map(int,Path('/proc/stat').read_text().splitlines()[0].split()[1:9]));d={};net={}
 for line in Path('/proc/diskstats').read_text().splitlines():
  z=line.split()
  if re.fullmatch(r'(sd[a-z]+|nvme\d+n\d+|vd[a-z]+)',z[2]):d[z[2]]=list(map(int,z[3:]))
 for line in Path('/proc/net/dev').read_text().splitlines()[2:]:
  name,rest=line.split(':',1);name=name.strip()
  if (Path('/sys/class/net')/name/'device').exists():net[name]=list(map(int,rest.split()))
 return c,d,net
start=snap();v0=volumes();u0=usage(p['output']);t=time.monotonic();time.sleep(12);dt=time.monotonic()-t;end=snap();u1=usage(p['output']);cpu=[b-a for a,b in zip(start[0],end[0])];disks=[];nets=[]
for name,a in start[1].items():
 b=end[1].get(name,a);d=[y-x for x,y in zip(a,b)];ops=d[0]+d[4]
 disks.append(dict(device=name,busy_percent=d[9]/dt/10,read_MiB_s=d[2]*512/dt/1024**2,write_MiB_s=d[6]*512/dt/1024**2,completed_ops=ops,mean_completed_IO_ms=(d[3]+d[7])/ops if ops else None))
for name,a in start[2].items():
 b=end[2].get(name,a);nets.append(dict(interface=name,receive_MiB_s=(b[0]-a[0])/dt/1024**2,send_MiB_s=(b[8]-a[8])/dt/1024**2))
process=[]
for proc in Path('/proc').glob('[0-9]*'):
 try:
  exe=str((proc/'exe').resolve(strict=True))
  if not Path(exe).name.startswith('NeuroModelerCon'):continue
  cg=(proc/'cgroup').read_text().strip().split(':',2)[-1];cgp=Path('/sys/fs/cgroup')/cg.lstrip('/');a={}
  for name in ['memory.current','memory.peak','memory.max','memory.events','cpu.max']:
   f=cgp/name
   if f.is_file():a[name]=f.read_text().strip()
  process.append(dict(pid=int(proc.name),executable=exe,cgroup=a))
 except(OSError,ValueError):pass
mem={k:int(v.split()[0])*1024 for k,v in [l.split(':',1)for l in Path('/proc/meminfo').read_text().splitlines()]}
result=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),sample_seconds=dt,cpu_busy_percent=100*(sum(cpu)-cpu[3]-cpu[4])/sum(cpu),cpu_iowait_percent=100*cpu[4]/sum(cpu),block_IO=disks,network=nets,pressure={n:Path('/proc/pressure',n).read_text().strip()for n in['io','memory','cpu']},memory=dict(total_bytes=mem['MemTotal'],available_bytes=mem['MemAvailable'],swap_used_bytes=mem['SwapTotal']-mem['SwapFree']),volumes=v0,output_before=u0,output_after=u1,output_size_growth_bytes=u1.get('logical_bytes',0)-u0.get('logical_bytes',0),closed_case_peaks=case_peaks(),Native=process)
print(json.dumps(result))
"""
WIN=r"""
def perf():
 ps="$d=@(Get-CimInstance Win32_PerfFormattedData_PerfDisk_PhysicalDisk | Select-Object Name,PercentIdleTime,CurrentDiskQueueLength,DiskReadBytesPersec,DiskWriteBytesPersec,AvgDisksecPerRead,AvgDisksecPerWrite);$p=@(Get-Process -Name NeuroModelerConsole -ErrorAction SilentlyContinue | Select-Object Id,WorkingSet64,PrivateMemorySize64,PeakWorkingSet64,PeakPagedMemorySize64);[pscustomobject]@{disks=$d;processes=$p}|ConvertTo-Json -Depth 4 -Compress"
 r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,text=True,encoding='utf8',timeout=15,creationflags=0x08000000)
 if r.returncode:raise RuntimeError(r.stderr[-1000:])
 return json.loads(r.stdout)
a=perf();u0=usage(p['output']);v=volumes();t=time.monotonic();samples=[a]
for i in range(3):time.sleep(4);samples.append(perf())
u1=usage(p['output'])
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),sample_seconds=time.monotonic()-t,Windows_samples=samples,volumes=v,output_before=u0,output_after=u1,output_size_growth_bytes=u1.get('logical_bytes',0)-u0.get('logical_bytes',0),closed_case_peaks=case_peaks())))
"""
tasks=[
 ('Elder','11','python3',dict(output='/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Elder-ClassicNs-quarter-length8-pair-20261201-r2',volumes=['/home/user','/mnt/disk2tb/Nmsdk-StructTrainExpData'])),
 ('M40','17','python3',dict(output='/home/user/TimeLearnerCadenceOutputs/classic-rs-balanced-long16-parallel4-refresh-m40-20261202',volumes=['/home/user','/media/user/Data','/mnt/disk2tb/Nmsdk-StructTrainExpData'])),
 ('Win14','14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8',dict(output='C:/Projects/TimeLearnerWorker/jobs/classic-rs-quarter-budget32-cold-win14-20261201',volumes=['C:/Projects/TimeLearnerWorker'])),
 ('Win8','8','C:/Python313/python.exe -X utf8',dict(output='D:/Projects/TimeLearnerWorker/jobs/classic-rs-quarter20k-group18000-cold-win8-20261202',volumes=['D:/Projects/TimeLearnerWorker'])),
 ('Jump12','12','python3',dict(output='/home/user/Nmsdk-experiments/readbacks/branch-rs-balanced-long16-parallel7-jump12-20261201',volumes=['/home/user','/mnt/disk2tb/Nmsdk-StructTrainExpData'])),
 ('Worker4','4','python3',dict(output='/home/user/Nmsdk-experiments/readbacks/classic-ns-tau-cquarter-cadence32-worker4-20261201',volumes=['/home/user','/mnt/disk2tb/Nmsdk-StructTrainExpData']))]
def one(task):
 name,ip,py,p=task
 try:return dict(name=name,access='ok',observation=remote('parallel-increase-disk-'+name+'-20261202',ip,'p='+repr(p)+'\n'+COMMON+(WIN if name.startswith('Win') else LIN),py=py,timeout=60))
 except Exception as e:return dict(name=name,access='failed',reason=str(e))
with ThreadPoolExecutor(max_workers=6)as pool:rows=list(pool.map(one,tasks))
path=T/'tl-parallel-further-disk-20261202-d1.json';path.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
for r in rows:
 if r['access']!='ok':print(r);continue
 v=r['observation'];u=v['output_after'];peaks=v['closed_case_peaks']
 print(json.dumps(dict(name=r['name'],sample_seconds=v['sample_seconds'],cpu_busy_percent=v.get('cpu_busy_percent'),cpu_iowait_percent=v.get('cpu_iowait_percent'),block_IO=v.get('block_IO'),Windows_disks=[s['disks']for s in v.get('Windows_samples',[])],output=dict(files=u.get('files'),GiB=u.get('logical_bytes',0)/1024**3,truncated=u.get('truncated'),errors=u.get('errors')),closed_cases=len(peaks),max_closed_Native_peak_GiB=max([x.get('Native_peak_bytes')or 0 for x in peaks],default=0)/1024**3,volumes=v['volumes']),ensure_ascii=False))
print('saved',path)
