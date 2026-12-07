from tl_remote_api_20261130 import *
w=r'''from pathlib import Path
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
assert load(wait/'terminal.json')['execution']=='completed';arc=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');cat=arc/q['catalogue'];reader=arc/q['independent_catalogue'];cr=file_record(cat);rr=file_record(reader);assert cr['sha256']==q['catalogue_sha256']and rr['sha256']==q['independent_sha256'];assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189';meta=load(resolve(load(cat)['bundle'],arc));targets=[B/'readbacks'/name for name in q['directories']];assert all(p.parent==B/'readbacks'and p.resolve(strict=True)==p and p.name.startswith('rs-fourth-reset-baseline17-20261130-')for p in targets);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(arc,'read'),*[(t,'write')for t in targets],(O,'write')]]),ttl_seconds=900,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=8*1024**2));freed=[]
try:
 assert load(B/'readbacks/rs-fourth-reset-baseline17-20261130/terminal.json')['execution']=='completed'
 for index,target in enumerate(targets):
  expected={name[len('source-'+str(index+2)+'/'):]:r for name,r in meta['members'].items()if name.startswith('source-'+str(index+2)+'/')};assert expected and inspect(target/'process/contained')['all_processes_closed']and inventory(target)==expected;pool.heartbeat(lease['token'],ttl_seconds=900);record=dict(path=str(target),members=len(expected),bytes=sum(r['bytes']for r in expected.values()),canonical_catalogue=cr,independent_catalogue=rr,all_member_bytes_reverified=True,all_processes_closed=True,unique_primary_deleted=False);write(O/(str(index)+'-verified-before-removal.json'),record);free_before=shutil.disk_usage(B).free;assert target.resolve(strict=True)==B/'readbacks'/q['directories'][index]and target.parent==B/'readbacks';shutil.rmtree(target);record['actual_free_bytes_increase']=max(0,shutil.disk_usage(B).free-free_before);write(B/'readbacks'/(target.name+'.retired.json'),record);freed.append(record)
 assert file_record(cat)==cr and file_record(reader)==rr and _source_snapshot(A,q['actor_commit'])==before;write(O/'terminal.json',dict(execution='completed',retired=freed,free_bytes=shutil.disk_usage(B).free,canonical_primary_unchanged=True,active_SDK_and_runtime_unchanged=True,new_native_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),no_Native_retry=True));raise
finally:pool.release(lease['token'],note='Only closed byte-verified working duplicates of independently restored canonical primary retired.')
'''
j='M40-retire-verified-Rs-fourth-working-copies-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=dict(job_id=j,unit='timelearner-'+j,base='/media/user/Data/TimeLearnerRefactor',actor='/media/user/Data/TimeLearnerRefactor/operators/fourth-reset-78a95aff-20261130',actor_commit='78a95aff906d1099d9a02edab8f8a414a4e2a53c',wait_for_job='Rs-baseline-short-matched-reset-analysis-m40-20261130',directories=['rs-fourth-reset-baseline17-20261130-target-first','rs-fourth-reset-baseline17-20261130-foil-first'],catalogue='experiments/2026-11-30/ClassicRs-baseline-fourth-reset-full-primary-20261130.json',catalogue_sha256='a18afa18f837525a2101dc71b035d904fe76ac6d52c2fcb763e58fcc7e6b38a1',independent_catalogue='experiments/2026-11-30/ClassicRs-baseline-fourth-reset-independent-reader4-20261130.json',independent_sha256='56861da004aee5c1b007f047ae86b41b45d249bc97419e95b59b813e7214c941',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(control_dispatch('17',q['base'],j,D,memory=1024**3,wall=4000))
