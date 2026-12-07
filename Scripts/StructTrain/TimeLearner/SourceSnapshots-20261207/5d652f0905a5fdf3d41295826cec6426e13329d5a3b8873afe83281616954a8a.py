from pathlib import Path
import os,sys,json,concurrent.futures,ast
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import os,json,time,shutil,datetime,subprocess
B=Path(BASE);J=JOB;O=B/'readbacks'/J
def proc(p):
 try:
  parts=(p/'stat').read_text().rsplit(') ',1)[1].split();status={l.split(':',1)[0]:l.split(':',1)[1].strip()for l in(p/'status').read_text().splitlines()};io=dict(l.split(': ',1)for l in(p/'io').read_text().splitlines())
  return dict(pid=int(p.name),start_ticks=parts[19],cpu_ticks=int(parts[11])+int(parts[12]),rss_bytes=int(status['VmRSS'].split()[0])*1024,VmHWM_bytes=int(status['VmHWM'].split()[0])*1024,threads=int(status['Threads']),read_bytes=int(io['read_bytes']),write_bytes=int(io['write_bytes']))
 except (OSError,ValueError,KeyError):return None
def size(root):
 n=logical=allocated=vanished=0;clipped=False
 for d,_,names in os.walk(root,followlinks=False):
  for name in names:
   p=Path(d)/name
   try:
    st=p.lstat();n+=1;logical+=st.st_size;allocated+=getattr(st,'st_blocks',0)*512
   except FileNotFoundError:vanished+=1
   if n>=100000:clipped=True;break
  if clipped:break
 return dict(path=str(root),files=n,logical_bytes=logical,allocated_bytes=allocated,vanished_during_live_read=vanished,clipped=clipped)
before={};roots=[]
for p in Path('/proc').glob('[0-9]*'):
 try:
  exe=(p/'exe').resolve(strict=True)
  if exe.name!='NeuroModelerConsole':continue
  args=(p/'cmdline').read_bytes().decode().split(chr(0));v=proc(p)
  if v is not None:
   before[p.name]=v
   if '--timelearner-output'in args:roots.append(Path(args[args.index('--timelearner-output')+1]))
 except (OSError,ValueError,UnicodeDecodeError):continue
cpu0=list(map(int,Path('/proc/stat').read_text().splitlines()[0].split()[1:]));t=time.monotonic();time.sleep(2);elapsed=time.monotonic()-t;cpu1=list(map(int,Path('/proc/stat').read_text().splitlines()[0].split()[1:]));rows=[]
for pid,a in before.items():
 b=proc(Path('/proc')/pid)
 if b is None or b['start_ticks']!=a['start_ticks']:continue
 b.update(cpu_percent_of_one_core=100*(b['cpu_ticks']-a['cpu_ticks'])/os.sysconf('SC_CLK_TCK')/elapsed,read_bytes_per_second=(b['read_bytes']-a['read_bytes'])/elapsed,write_bytes_per_second=(b['write_bytes']-a['write_bytes'])/elapsed);rows.append(b)
disks=[]
for p in [B,Path('/home/user'),Path('/mnt/disk2tb/Nmsdk-StructTrainExpData'),Path(ARCHIVE)]:
 if p.is_dir():
  d=shutil.disk_usage(p);disks.append(dict(path=str(p),free_bytes=d.free,total_bytes=d.total,device=os.stat(p).st_dev))
closed=[]
for p in sorted(O.glob('*-result.json'))[:1]:
 row=json.loads(p.read_bytes());closed.append(size(Path(row['native_manifest']['path']).parent))
files={}
for p in [O/'progress.json',O/'failure.json',O/'terminal.json']:
 if p.is_file():
  v=json.loads(p.read_bytes());files[p.name]={k:v[k]for k in v if k not in ['cases','trials','traceback','log','results']}
queued=None
if IP=='12':
 Q=B/'readbacks/branch-rs-balanced-short16-parallel4-jump12-20261201';queued={}
 for p in [Q/'owner.json',Q/'progress.json',Q/'failure.json',Q/'terminal.json',Q/'reservation.json']:
  if p.is_file():queued[p.name]=json.loads(p.read_bytes())
 queued['state']=subprocess.check_output(['systemctl','--user','show','timelearner-branch-rs-balanced-short16-parallel4-jump12-20261201.service','-p','MainPID','-p','Result','-p','ActiveState','-p','MemoryMax','-p','MemorySwapMax'],text=True)
physical={(p.read_text().strip(),(p.parent/'physical_package_id').read_text().strip())for p in Path('/sys/devices/system/cpu').glob('cpu[0-9]*/topology/core_id')}
delta=[b-a for a,b in zip(cpu0,cpu1)];total=sum(delta[:8]);print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),sample_seconds=elapsed,logical_cpus=os.cpu_count(),physical_cores=len(physical),cpu_iowait_percent=100*delta[4]/total,pressure={k:Path('/proc/pressure',k).read_text()for k in ['cpu','memory','io']},processes=rows,disks=disks,live_output_sizes=[size(p)for p in roots],first_closed_case=closed,current_job=files,queued_cohort=queued,source_jobs_modified=False)))
'''
tasks=[('Elder','11','/home/user/timelearner-refactor','Elder-ClassicNs-quarter-length8-pair-20261201-r2'),('M40','17','/media/user/Data/TimeLearnerRefactor','classic-rs-tau-cquarter-cadence32-m40-20261201'),('Jump12','12','/home/user/Nmsdk-experiments','branch-rs-tau-cquarter-cadence32-jump12-20261201'),('Worker4','4','/home/user/Nmsdk-experiments','classic-ns-tau-cquarter-cadence32-worker4-20261201')]
with concurrent.futures.ThreadPoolExecutor(4)as pool:
 fs={}
 for name,ip,b,j in tasks:
  a='/media/user/Data/Nmsdk-StructTrainExpArchive'if ip=='17'else'/mnt/disk4tb/Nmsdk-StructTrainExpArchive'
  script=s.replace('BASE',repr(b)).replace('JOB',repr(j)).replace('ARCHIVE',repr(a)).replace('IP',repr(ip));ast.parse(script)
  fs[pool.submit(remote,name+'-parallel-phase-resources-20261201',ip,script,timeout=60)]=name
 for f in concurrent.futures.as_completed(fs):
  n=fs[f]
  try:
   v=f.result();print(json.dumps(dict(worker=n,physical_cores=v['physical_cores'],iowait_percent=v['cpu_iowait_percent'],processes=v['processes'],disks=v['disks'],live_outputs=v['live_output_sizes'],first_closed_case=v['first_closed_case'],current_job=v['current_job'],queued_cohort=v['queued_cohort']),ensure_ascii=False))
  except Exception as e:print(n,repr(e))
