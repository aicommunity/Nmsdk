import os,sys,json,shutil,threading,traceback
from pathlib import Path
os.environ.update(GIT_OPTIONAL_LOCKS='0',GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='core.preloadindex',GIT_CONFIG_VALUE_0='false',GIT_CONFIG_KEY_1='index.threads',GIT_CONFIG_VALUE_1='1')
control=Path(__file__).parent;q=json.loads((control/'request.json').read_bytes());actor=Path(q['helper']);sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
base=Path('/home/user/Nmsdk-experiments');out=base/'readbacks'/q['job_id'];target=Path(q['target']);assert not out.exists() and not target.exists()
for n,sha in q['controls'].items():assert file_record(control/n)['sha256']==sha
r=Reservations.open_existing(base/'resource-reservations.sqlite3');lease=r.reserve(q['job_id'],[dict(path=str(p),access=a) for p,a in [(control,'read'),(actor,'read'),(out,'write'),(target,'write')]],ttl_seconds=1800,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=512*1024**2))
end=threading.Event();errors=[];accepted=False

def write(n,v):
 with (out/n).open('x') as f:json.dump(v,f,indent=2);f.write('\n')
def guard():
 while not end.wait(5):
  try:
   r.heartbeat(lease['token'],ttl_seconds=1800)
   assert shutil.disk_usage(base).free>=16*1024**3
   assert _allocated_output_bytes(out)+(_allocated_output_bytes(target) if target.exists() else 0)<512*1024**2
  except BaseException as e:errors.append(str(e));return
try:
 out.mkdir();write('reservation.json',lease);thread=threading.Thread(target=guard,daemon=True);thread.start();before=_source_snapshot(actor,q['helper_commit'])
 result=restore_repository(target,json.loads((control/'source.json').read_bytes()),control);snapshot=_source_snapshot(target,q['source_commit']);assert _source_snapshot(actor,q['helper_commit'])==before and not errors
 write('restore.json',result);write('python-source-snapshot.json',snapshot)
 for n,sha in q['controls'].items():assert file_record(control/n)['sha256']==sha
 accepted=True
except BaseException as e:
 if out.exists():write('failure.json',dict(reason=str(e),traceback=traceback.format_exc()))
 raise
finally:
 end.set()
 if 'thread' in globals():thread.join(timeout=10)
 group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/');closed=set(map(int,(group/'cgroup.procs').read_text().split()))=={os.getpid()}
 if out.exists():write('terminal.json',dict(execution='completed' if accepted else 'failed',all_other_processes_closed=closed,testsRun=0,source_commit=q['source_commit'],scope='Frozen Python source restoration only; tests executed separately on Jump12',full_R1_R4_acceptance=False,scientific_verdict=None))
 if closed:r.release(lease['token'],note='Owned Python source restoration and synchronous Git children closed')
