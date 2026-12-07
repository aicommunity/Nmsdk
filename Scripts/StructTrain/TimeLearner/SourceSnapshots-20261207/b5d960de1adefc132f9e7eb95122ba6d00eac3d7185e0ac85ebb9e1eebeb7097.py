from pathlib import Path
import datetime,hashlib,json,os,shutil,sys,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);A=Path(q['actor']);O=B/'readbacks'/q['job_id'];sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.contained_process import inspect

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
def inventory(root):
 files={}
 for folder,dirs,names in os.walk(root,followlinks=False):
  assert all(not(Path(folder)/d).is_symlink()for d in dirs)
  for name in names:
   p=Path(folder)/name;assert p.is_file()and p.resolve(strict=True).is_relative_to(root);r=file_record(p);files[p.relative_to(root).as_posix()]=dict(bytes=r['size'],sha256=r['sha256'])
 return files
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);begun=time.monotonic();wait=B/'readbacks'/q['wait_for_job']
while not(wait/'terminal.json').is_file():
 if(wait/'failure.json').is_file():raise RuntimeError('paired_analysis_failed_before_retirement')
 if time.monotonic()-begun>3600 or(C/'cancel.request').exists():raise RuntimeError('retirement_wait_stopped')
 time.sleep(10)
assert load(wait/'terminal.json')['execution']=='completed'
while True:
 owner=load(wait/'owner.json');stat=Path('/proc')/str(owner['pid'])/'stat'
 if not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks'])or stat.read_text().rsplit(')',1)[1].split()[0]in ['Z','X']:break
 if time.monotonic()-begun>4000 or(C/'cancel.request').exists():raise RuntimeError('retirement_owner_close_wait_stopped')
 time.sleep(2)
arc=Path(q['archive']);cat=arc/q['catalogue'];reader=arc/q['independent_catalogue']
while not reader.is_file():
 if time.monotonic()-begun>14000 or(C/'cancel.request').exists():raise RuntimeError('independent_rotation_reader_not_completed')
 time.sleep(10)
cr=file_record(cat);rr=file_record(reader);proof=load(reader);assert cr['sha256']==q['catalogue_sha256']and proof['kind']=='timelearner_Classic_Rs_candidate_two_short_rotations_independent_reader'and proof['source_catalogue']['sha256']==cr['sha256']and proof['observations_reaudited']==16 and proof['control_Git_sets_verified']==2;
assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189';meta=load(resolve(load(cat)['bundle'],arc));targets=[B/'readbacks'/name for name in q['directories']];assert all(p.parent==B/'readbacks'and p.resolve(strict=True)==p and p.name in q['directories']for p in targets);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(arc,'read'),*[(t,'write')for t in targets],(O,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=8*1024**2));freed=[]
try:
 assert load(B/'readbacks/rs-candidate-short-reset-target-last-elder11-20261130/terminal.json')['execution']=='completed'
 for index,target in enumerate(targets):
  prefix=q['source_prefixes'][index];expected={name[len(prefix):]:r for name,r in meta['members'].items()if name.startswith(prefix)};assert expected and inspect(target/'process/contained')['all_processes_closed']and inventory(target)==expected;pool.heartbeat(lease['token'],ttl_seconds=900);record=dict(path=str(target),members=len(expected),bytes=sum(r['bytes']for r in expected.values()),canonical_catalogue=cr,independent_catalogue=rr,all_member_bytes_reverified=True,all_processes_closed=True,unique_primary_deleted=False);write(O/(str(index)+'-verified-before-removal.json'),record);free_before=shutil.disk_usage(B).free;assert target.resolve(strict=True)==B/'readbacks'/q['directories'][index]and target.parent==B/'readbacks';shutil.rmtree(target);record['actual_free_bytes_increase']=max(0,shutil.disk_usage(B).free-free_before);write(B/'readbacks'/(target.name+'.retired.json'),record);freed.append(record)
 assert file_record(cat)==cr and file_record(reader)==rr and _source_snapshot(A,q['actor_commit'])==before;write(O/'terminal.json',dict(execution='completed',retired=freed,free_bytes=shutil.disk_usage(B).free,canonical_primary_unchanged=True,active_SDK_and_runtime_unchanged=True,new_native_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),no_Native_retry=True));raise
finally:pool.release(lease['token'],note='Only closed byte-verified working duplicates of independently restored canonical primary retired.')
