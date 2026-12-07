from pathlib import Path,PurePosixPath
import hashlib,json,os,shutil,sys,time,traceback
sys.dont_write_bytecode=True
q=json.loads(Path(sys.argv[1]).read_bytes());b=Path('/home/user/Nmsdk-experiments')
assert q['kind']=='timelearner_Gen54_independent_restore' and q['schema_version']==1
c=b/'requests'/q['job_id'];out=b/'readbacks'/q['job_id'];archive=Path(q['archive_root'])
assert Path(sys.argv[1]).resolve(strict=True)==c/'request.json' and not out.exists()
assert archive==Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']
group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
assert group.name==q['unit']+'.service' and (group/'memory.max').read_text().strip()==str(1024**3)
sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
registry=Reservations.open_existing(b/'resource-reservations.sqlite3')
assert registry.capacity==dict(slots=1,memory_bytes=16*1024**3,disk_bytes=24*1024**3)
assert shutil.disk_usage(b).free>=18*1024**3
before=_source_snapshot(Path(q['actor']),q['actor_commit'])
lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in
 [(Path(q['actor']),'read'),(c,'read'),(archive,'read'),(out,'write')]],
 ttl_seconds=600,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=2*1024**3))
def write(path,value):
 with Path(path).open('x',encoding='utf8')as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
out.mkdir();write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],
 unit=q['unit'],control_group=str(group),boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
write(out/'reservation.json',lease);write(out/'source-before.json',before)
begun=time.monotonic();resolved={};files={};native_audits={}
def guard():
 assert time.monotonic()-begun<1800 and not(c/'cancel.request').exists()
 assert shutil.disk_usage(b).free>=16*1024**3 and _allocated_output_bytes(out)<=2*1024**3
 registry.heartbeat(lease['token'],ttl_seconds=600)
def get(ref):
 key=ref['sha256']
 if key not in resolved:
  p=resolve(ref,archive);resolved[key]=file_record(p)
 else:
  assert resolved[key]['size']==ref['bytes'];p=Path(resolved[key]['path'])
 return p
def copy_catalogue(catalogue,label):
 assert type(catalogue.get('files'))is dict and catalogue['files']
 if 'sha256'in catalogue:assert catalogue['sha256']==sha({k:v for k,v in catalogue.items()if k!='sha256'})
 for name,row in catalogue['files'].items():
  guard();rel=PurePosixPath(name)
  assert str(rel)==name and not rel.is_absolute()and not'..'in rel.parts and '\\'not in name
  ref=row['archive_reference'];source=row['source']
  assert (ref['sha256'],ref['bytes'])==(source['sha256'],source['size'])
  origin=get(ref);target=out/'restored'/label/name
  target.parent.mkdir(parents=True,exist_ok=True)
  with origin.open('rb')as f,target.open('xb')as g:shutil.copyfileobj(f,g,1024**2)
  rec=file_record(target);assert (rec['sha256'],rec['size'])==(ref['sha256'],ref['bytes'])
  files[label+'/'+name]=dict(source_reference=ref,restored=rec,alias_representation=row.get('alias_representation'))
try:
 primary=load(get(q['primary_catalogue']));assert primary['kind']=='timelearner_stock_psi_primary_placement'
 copy_catalogue(primary,'science')
 for i,ref in enumerate(q['root_catalogues']):copy_catalogue(load(get(ref)),'root'+str(i))
 stages=list((out/'restored/science/primary').glob('*/native/job.json'))
 assert len(stages)==54
 modes=[]
 for jobfile in stages:
  guard();native=jobfile.parent;manifest=load(native.parent/'run-manifest.json');mode=manifest['operation']
  assert mode in ['probe','preflight'] and manifest['execution']=='completed' and manifest['validity']=='valid'
  native_audits[native.parent.name]=audit_execution(mode,native,load(jobfile))
  modes.append(mode)
 assert modes.count('preflight')==6 and modes.count('probe')==48
 write(out/'restored-files.json',files);write(out/'native-data-audits.json',native_audits)
 after=_source_snapshot(Path(q['actor']),q['actor_commit']);assert after==before
 write(out/'source-after.json',after);guard()
 write(out/'terminal.json',dict(execution='completed',validity='independent_primary_bytes_and_native_data_checked',
  restored_files=len(files),restored_bytes=sum(r['restored']['size']for r in files.values()),unique_archive_objects=len(resolved),
  preflight_data_audits=6,probe_data_audits=48,all_declared_primary_files_restored=True,source_unchanged=True,
  original_paths_or_manifests_rewritten=False,original_native_ownership_reattested=False,
  full_runtime_source_archival_confirmed=False,new_Train=False,new_model_calls=0,scientific_verdict=None))
except BaseException as e:
 write(out/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),restored_files=len(files),new_model_calls=0));raise
finally:registry.release(lease['token'],note='Independent archive reader completed or failed; this owner launched no child or native process.')
