from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,sys,json,datetime
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote

LINUX=r'''from pathlib import Path
import json,os,shutil,time,subprocess,datetime
B=Path(BASE)
def read(p):
 try:return Path(p).read_text().strip()
 except OSError:return None
def cpu():return list(map(int,Path('/proc/stat').read_text().splitlines()[0].split()[1:9]))
def disks():
 out={}
 for line in Path('/proc/diskstats').read_text().splitlines():
  v=line.split();name=v[2]
  if name.startswith(('sd','nvme','dm-')):out[name]=list(map(int,v[3:]))
 return out
def net():
 out={}
 for line in Path('/proc/net/dev').read_text().splitlines()[2:]:
  name,v=line.split(':',1);v=list(map(int,v.split()))
  if name.strip()!='lo':out[name.strip()]=[v[0],v[8]]
 return out
def processes():
 out={}
 for p in Path('/proc').glob('[0-9]*'):
  try:
   exe=(p/'exe').resolve(strict=True);name=exe.name
   cmd=(p/'cmdline').read_bytes().replace(b'\x00',b' ').decode(errors='replace')
   if not(name.startswith('NeuroModelerCon') or name.startswith('python')and str(B)in cmd):continue
   v=(p/'stat').read_text().rsplit(') ',1)[1].split();g=Path('/sys/fs/cgroup')/(p/'cgroup').read_text().strip().split(':',2)[2].lstrip('/')
   out[p.name]=dict(name=name,start=v[19],cpu=(int(v[11])+int(v[12]))/os.sysconf('SC_CLK_TCK'),rss=int(v[21])*os.sysconf('SC_PAGE_SIZE'),
    cgroup=str(g),limits={k:read(g/k)for k in ['memory.current','memory.peak','memory.max','memory.events','cpu.max','cpu.stat','io.stat']})
  except(OSError,ValueError,IndexError):pass
 return out
a=cpu();d0=disks();n0=net();p0=processes();t=time.monotonic();time.sleep(4);dt=time.monotonic()-t;b=cpu();d1=disks();n1=net();p1=processes()
for pid,r in p1.items():
 old=p0.get(pid);r['one_core_percent']=100*(r['cpu']-old['cpu'])/dt if old and old['start']==r['start'] else None
delta=[y-x for x,y in zip(a,b)];io=[]
for k,v in d1.items():
 if k not in d0:continue
 dv=[y-x for x,y in zip(d0[k],v)]
 io.append(dict(device=k,read_MiB_s=dv[2]*512/dt/1024**2,write_MiB_s=dv[6]*512/dt/1024**2,busy_percent=dv[9]/dt/10,weighted_queue_ms_per_second=dv[10]/dt))
usage=[]
for p in [B,Path('/home/user'),Path('/mnt/disk2tb/Nmsdk-StructTrainExpData'),Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')]:
 if not p.exists():continue
 u=shutil.disk_usage(p);f=subprocess.run(['findmnt','-T',str(p),'-n','-o','SOURCE,FSTYPE,TARGET'],capture_output=True,text=True,timeout=5)
 usage.append(dict(path=str(p),free_bytes=u.free,total_bytes=u.total,mount=f.stdout.strip()))
mem={k:int(v.split()[0])*1024 for k,v in [l.split(':',1)for l in Path('/proc/meminfo').read_text().splitlines()]}
physical=set()
for block in Path('/proc/cpuinfo').read_text().split('\n\n'):
 v=dict(l.split(':',1)for l in block.splitlines()if ':'in l)
 v={k.strip():x.strip()for k,x in v.items()}
 if 'physical id'in v and 'core id'in v:physical.add((v['physical id'],v['core id']))
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),sample_seconds=dt,logical_cpus=os.cpu_count(),physical_cores=len(physical)or None,
 cpu_busy_percent=100*(sum(delta)-delta[3]-delta[4])/sum(delta),cpu_iowait_percent=100*delta[4]/sum(delta),memory_available_bytes=mem['MemAvailable'],
 disks=usage,block_io=io,network=[dict(interface=k,receive_MiB_s=(v[0]-n0[k][0])/dt/1024**2,send_MiB_s=(v[1]-n0[k][1])/dt/1024**2)for k,v in n1.items()if k in n0],
 io_pressure=read('/proc/pressure/io'),memory_pressure=read('/proc/pressure/memory'),processes=p1,read_only=True)))
'''
WINDOWS=r'''from pathlib import Path
import json,subprocess,datetime
ps=r"""$cpu=@(Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors);
$disks=@(Get-CimInstance Win32_PerfFormattedData_PerfDisk_PhysicalDisk | Select-Object Name,DiskReadBytesPersec,DiskWriteBytesPersec,CurrentDiskQueueLength,PercentIdleTime,AvgDisksecPerRead,AvgDisksecPerWrite);
$mem=Get-CimInstance Win32_OperatingSystem | Select-Object FreePhysicalMemory,TotalVisibleMemorySize;
$vol=@(Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3' | Select-Object DeviceID,FreeSpace,Size);
$rows=@(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like 'NeuroModelerCon*' -or $_.ProcessName -like 'python*' } | ForEach-Object { [pscustomobject]@{pid=$_.Id;name=$_.ProcessName;resident_bytes=$_.WorkingSet64;private_bytes=$_.PrivateMemorySize64;peak_working_set_bytes=$_.PeakWorkingSet64;peak_paged_bytes=$_.PeakPagedMemorySize64;cpu_seconds=$_.CPU} });
$net=@(Get-CimInstance Win32_PerfFormattedData_Tcpip_NetworkInterface | Select-Object Name,BytesReceivedPersec,BytesSentPersec);
[pscustomobject]@{processors=$cpu;memory=$mem;disks=$disks;volumes=$vol;processes=$rows;network=$net} | ConvertTo-Json -Depth 6 -Compress"""
p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,text=True,timeout=35,creationflags=0x08000000)
if p.returncode:raise RuntimeError(p.stderr[-1500:])
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),read_only=True,counters=json.loads(p.stdout))))
'''
workers=[('Elder','11','/home/user/timelearner-refactor','python3'),('M40','17','/media/user/Data/TimeLearnerRefactor','python3'),
 ('Win14','14',None,'C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'),('Win8','8',None,'C:/Python313/python.exe'),
 ('Jump12','12','/home/user/Nmsdk-experiments','python3'),('Worker4','4','/home/user/Nmsdk-experiments','python3')]
def collect(w):
 name,ip,base,py=w
 try:return dict(name=name,access='ok',observation=remote('parallel-resource-io-'+name+'-20261201',ip,LINUX.replace('BASE',repr(base))if base else WINDOWS,py=py,timeout=65))
 except Exception as e:return dict(name=name,access='failed',reason=str(e))
with ThreadPoolExecutor(max_workers=6)as x:rows=list(x.map(collect,workers))
out=dict(kind='timelearner_parallel_capacity_io_readonly',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),workers=rows,new_native_calls=0)
P=T/'tl-parallel-capacity-io-readonly-20261201.json';P.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n','utf8')
for r in rows:
 if r['access']!='ok':print(r['name'],r['reason']);continue
 v=r['observation']
 if 'counters'in v:
  c=v['counters'];print(json.dumps(dict(name=r['name'],cores=c['processors'],disks=c['disks'],processes=c['processes']),ensure_ascii=False))
 else:print(json.dumps(dict(name=r['name'],cores=v['physical_cores'],logical=v['logical_cpus'],CPU=v['cpu_busy_percent'],IOwait=v['cpu_iowait_percent'],block_io=v['block_io'],processes=[dict(pid=k,name=p['name'],rss_GiB=p['rss']/1024**3,CPU=p['one_core_percent'],memory_peak=p['limits']['memory.peak'],memory_max=p['limits']['memory.max'])for k,p in v['processes'].items()]),ensure_ascii=False))
