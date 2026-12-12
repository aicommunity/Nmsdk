import sys,os,json,shutil,threading,traceback
from pathlib import Path
os.environ.update(GIT_OPTIONAL_LOCKS='0',GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='core.preloadindex',GIT_CONFIG_VALUE_0='false',GIT_CONFIG_KEY_1='index.threads',GIT_CONFIG_VALUE_1='1')
control=Path(__file__).parent;q=json.loads((control/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
from Scripts.StructTrain.TimeLearner import external_archive
base=Path('/home/user/Nmsdk-experiments');archive=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');out=base/'readbacks'/q['job_id'];inputs=Path(q['input_root'])
assert not out.exists() and os.sched_getaffinity(0)=={3} and os.getpriority(os.PRIO_PROCESS,0)==10
assert file_record(Path(__file__))['sha256']==q['driver_sha256']
registry=Reservations.open_existing(base/'resource-reservations.sqlite3');volume=Reservations.open_existing(base/'resource-reservations-archive-publication.sqlite3')
lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a) for p,a in ((source,'read'),(control,'read'),(inputs,'read'),(out,'write'))],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=q['maximum_new_bytes']))
stop=threading.Event();errors=[];vlease=None;accepted=False

def write(name,value):
 with (out/name).open('x') as data:json.dump(value,data,indent=2)
def budget():
 assert not errors,errors
 assert shutil.disk_usage(base).free>=16*1024**3 and shutil.disk_usage(archive).free>=32*1024**3
 assert _allocated_output_bytes(out)<q['maximum_new_bytes']
def guard():
 while not stop.wait(3):
  try:
   registry.heartbeat(lease['token'],ttl_seconds=1200)
   if vlease is not None:volume.heartbeat(vlease['token'],ttl_seconds=1200)
   budget()
  except BaseException as e:errors.append(str(e));return
try:
 out.mkdir();write('reservation.json',lease);thread=threading.Thread(target=guard,daemon=True);thread.start();budget()
 before=source_closure(source);assert before['root']['head']==q['source_commit']
 for name,expected in q['records'].items():
  record=file_record(inputs/name);assert dict(bytes=record['size'],sha256=record['sha256'])==expected
 vlease=volume.reserve(q['job_id']+'-Data4',[dict(path=str(archive/'objects/sha256'),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=q['maximum_archive_bytes']));write('archive-reservation.json',vlease)
 refs={name:external_archive.store(inputs/name,archive) for name in q['records']};write('Data4-references.json',refs)
 for name,ref in refs.items():
  external_archive.materialize(ref,out/name,archive)
  record=file_record(out/name);assert dict(bytes=record['size'],sha256=record['sha256'])==q['records'][name]
 volume.release(vlease['token'],note='Four exact signed validation inputs published and independently read back');vlease=None
 assert source_closure(source)==before;budget();accepted=True
except BaseException as e:
 if out.exists():write('failure.json',dict(reason=str(e),traceback=traceback.format_exc()))
 raise
finally:
 stop.set()
 if 'thread' in globals():thread.join(timeout=10)
 if vlease is not None:volume.release(vlease['token'],note='Failed publication attempt closed; source bytes retained')
 group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
 closed=set(map(int,(group/'cgroup.procs').read_text().split()))=={os.getpid()}
 if out.exists():write('terminal.json',dict(execution='completed' if accepted else 'failed',all_other_processes_closed=closed,published_objects=len(q['records']) if accepted else None,full_R1_R4_acceptance=False,scientific_verdict=None))
 if closed:registry.release(lease['token'],note='Owned exact-byte validation input publication closed')
