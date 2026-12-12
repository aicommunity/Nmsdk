import os,sys,json,time,threading,hashlib,shutil,subprocess,zipfile,traceback
from pathlib import Path
import reservations,resource
resource.setrlimit(resource.RLIMIT_CPU,(120,120))
control=Path(__file__).parent;q=json.loads((control/'request.json').read_bytes());base=Path('/home/user/timelearner-refactor');out=base/'readbacks'/q['job_id'];assert not out.exists()
os.environ.update(GIT_OPTIONAL_LOCKS='0',GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='core.preloadindex',GIT_CONFIG_VALUE_0='false',GIT_CONFIG_KEY_1='index.threads',GIT_CONFIG_VALUE_1='1')
def rec(p):
 raw=p.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
for n in ['driver.py','reservations.py','run-tests.py']:assert rec(control/n)==q['files'][n]
r=reservations.Reservations.open_existing(base/'resource-reservations.sqlite3')
lease=r.reserve(q['job_id'],[dict(path=str(control),access='write'),dict(path=str(out),access='write'),dict(path='/home/user/timelearner-refactor/readbacks/Recording-JumpPython-20261211-a2/source',access='read')],ttl_seconds=1800,demands=dict(slots=1,memory_bytes=3*1024**3,disk_bytes=1024**3))
stop=threading.Event();errors=[];accepted=False;child=None

def write(n,v):
 with (out/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2);f.write('\n')
def guard():
 while not stop.wait(5):
  try:
   r.heartbeat(lease['token'],ttl_seconds=1800)
   assert shutil.disk_usage(base).free>=16*1024**3
   total=sum(p.stat().st_size for root in [out,control] for p in root.rglob('*') if p.is_file())
   assert total<1024**3
  except BaseException as e:errors.append(str(e));return
try:
 out.mkdir();write('reservation.json',lease)
 group=next(s.split(':',2)[2] for s in Path('/proc/self/cgroup').read_text().splitlines() if s.startswith('0::'))
 cgroup=Path('/sys/fs/cgroup')/group.lstrip('/');assert (cgroup/'memory.max').read_text().strip()==str(2*1024**3);assert (cgroup/'pids.max').read_text().strip()=='32'
 cpu=(cgroup/'cpu.max').read_text().split() if (cgroup/'cpu.max').is_file() else None
 assert len(os.sched_getaffinity(0))==1 and os.getpriority(os.PRIO_PROCESS,0)==19
 write('owned-unit.json',dict(unit=q['unit'],pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],control_group=group,invocation_id=os.environ.get('INVOCATION_ID'),memory_max=2*1024**3,tasks_max=32,cpu_max=cpu,cpu_quota_enforced=False,cpu_time_limit_seconds=120,nice=os.getpriority(os.PRIO_PROCESS,0),cpu_affinity=sorted(os.sched_getaffinity(0))))
 thread=threading.Thread(target=guard,daemon=True);thread.start();deadline=time.monotonic()+300
 while not (control/'upload.ack').is_file():assert not errors and time.monotonic()<deadline;time.sleep(.5)
 for n,expected in q['files'].items():assert rec(control/n)==expected,n
 helper=out/'helper';helper.mkdir()
 with zipfile.ZipFile(control/'helper.zip') as z:
  assert all(not Path(n).is_absolute() and '..' not in Path(n).parts and n.startswith('Scripts/') for n in z.namelist());z.extractall(helper)
 sys.path.insert(0,str(helper))
 from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 source=out/'source';projection=json.loads((control/'source.json').read_bytes());restored=restore_repository(source,projection,control);write('restore.json',restored)
 (out/'tmp').mkdir();os.environ['TMPDIR']=str(out/'tmp');before=_source_snapshot(source,q['source_commit']);write('source-before.json',before)
 for n,expected in q['files'].items():assert rec(control/n)==expected,n
 with (out/'stdout.log').open('wb') as stdout,(out/'stderr.log').open('wb') as stderr:
  child=subprocess.Popen([sys.executable,'-I','-B',str(control/'run-tests.py'),str(source),str(out/'python-validation.json')],stdout=stdout,stderr=stderr,cwd=out)
  write('test-child.json',dict(pid=child.pid,start_ticks=Path('/proc/'+str(child.pid)+'/stat').read_text().rsplit(') ',1)[1].split()[19]))
  assert child.wait(timeout=1200)==0
 assert not errors and _source_snapshot(source,q['source_commit'])==before
 result=json.loads((out/'python-validation.json').read_bytes());assert result['testsRun']==161 and not result['skipped'] and not result['errors'] and not result['failures']
 assert (out/'stderr.log').read_bytes()==b''
 for n,expected in q['files'].items():assert rec(control/n)==expected,n
 assert {int(x) for x in (cgroup/'cgroup.procs').read_text().split()}=={os.getpid()}
 accepted=True
except BaseException as e:
 if out.exists():write('failure.json',dict(reason=str(e),traceback=traceback.format_exc()))
 raise
finally:
 stop.set()
 if 'thread' in globals():thread.join(timeout=10)
 closed=child is None or child.poll() is not None
 if out.exists():write('terminal.json',dict(execution='completed' if accepted else 'failed',testsRun=161 if accepted else None,test_child_closed=closed,full_R1_R4_acceptance=False,scientific_verdict=None))
 if closed:r.release(lease['token'],note='Owned Python qualification and synchronous restoration children closed')
