from pathlib import Path
import datetime,hashlib,json,sys,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks'/q['job_id'];A=Path(q['actor'])
sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']
source=B/'readbacks/M40-PSI25-closed-audit4-20261130';terminal=load(source/'terminal.json')
assert terminal['full_primary_data_audit_passed']and terminal['training_outcome']=='invalid_observation'and not terminal['completed_boundary']
assert terminal['model_revision']=='c7f1a1ad1826d7da22651e96b2d259bf85e5d3daaeda912cf123f86f9fd54813'
data=source/'actual-solo-DATA.json';assert file_record(data)['sha256']=='73874243fa3ab0310f2db872f43e75c6510c6db5a7543298c7ac63405c5ba2b4'
model=load(data);audit_physical_model_data(model)
assert model['model_revision']==terminal['model_revision']
archive=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
assert hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189'
cat=q['full_training_primary_catalogue'];rec=file_record(archive/cat['relative_path']);assert rec['sha256']==cat['sha256']and rec['size']==cat['bytes'];full=load(archive/cat['relative_path']);assert full['original_Train_outcome']=='invalid_observation';resolve(full['bundle'],archive);resolve(full['primary'],archive)
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(C,'read'),(A,'read'),(source,'read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=64*1024**2))
O.mkdir();write(O/'reservation.json',lease);before=_source_snapshot(A,q['actor_commit'])
try:
 files={n:source/n for n in ['actual-solo-DATA.json','actual-DATA-projection.json','production-training-audit.json','terminal.json','source-before.json','source-after.json','owner.json']}
 files['origin-closure.json']=C/'origin-closure.json';files['request.json']=C/'request.json';files['worker.py']=C/'worker.py'
 original={n:file_record(p)for n,p in files.items()};create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True)
 assert original=={n:file_record(p)for n,p in files.items()}
 bundle=store(O/'bundle/bundle.json',archive);primary=store(O/'bundle/primary.tar.xz',archive)
 assert resolve(bundle,archive).is_file()and resolve(primary,archive).is_file()
 receipt=dict(kind='timelearner_actual_Classic_PSI25_DATA_archive',schema_version=1,bundle=bundle,primary=primary,source_model_revision=model['model_revision'],actual_model_epoch=12,source_DATA_sha256=original['actual-solo-DATA.json']['sha256'],source_training_outcome='invalid_observation',source_completed_boundary=False,full_training_primary_archival_pending=False,full_training_primary_catalogue=q['full_training_primary_catalogue'],full_training_source_retained=True,native_import_verified=False,classification_assessed=False,training_certificate_transferred=False,new_native_model_calls=0,scientific_verdict=None)
 friendly=archive/'experiments/2026-11-30/M40-ClassicRs-PSI25-actual-DATA-20261130.json';write(friendly,receipt);assert load(friendly)==receipt
 assert _source_snapshot(A,q['actor_commit'])==before
 write(O/'terminal.json',dict(execution='completed',receipt=receipt,friendly=file_record(friendly),source_unchanged=True,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),new_native_model_calls=0));raise
finally:pool.release(lease['token'],note='Tiny actual DATA archive ended; original full Train and physical model unchanged, no native execution.')
