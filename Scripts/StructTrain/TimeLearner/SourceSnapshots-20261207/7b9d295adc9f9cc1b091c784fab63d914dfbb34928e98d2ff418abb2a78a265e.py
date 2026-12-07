from pathlib import Path
import datetime,hashlib,json,sys,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data

def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and file_record(C/'origin-closure.json')['sha256']==q['origins_sha256']
assert file_record(Path(q['audit_terminal']['path']))==q['audit_terminal'];source=Path(q['audit_terminal']['path']).parent;queue=load(source/'terminal.json');assert queue['execution']=='completed'and len(queue['results'])==2
archive=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189'
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(C,'read'),(A,'read'),(source,'read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=64*1024**2));O.mkdir();write(O/'reservation.json',lease);before=_source_snapshot(A,q['actor_commit']);receipts={}
try:
 for name,t in queue['results'].items():
  case=source/name;assert t['full_primary_data_audit_passed']and not t['completed_boundary'];assert load(case/'terminal.json')==t
  data=case/'actual-solo-DATA.json';assert file_record(data)==t['DATA']['output'];model=load(data);audit_physical_model_data(model);assert model['model_revision']==t['model_revision']
  files={n:case/n for n in ['actual-solo-DATA.json','actual-DATA-projection.json','production-training-audit.json','terminal.json']}
  files.update({n:source/n for n in ['source-before.json','source-after.json','owner.json']});files.update({n:C/n for n in ['origin-closure.json','request.json','worker.py']});files['queue-terminal.json']=source/'terminal.json'
  (O/name).mkdir();assert (O/name).is_dir()
  original={n:file_record(p)for n,p in files.items()};create_native_bundle(files,O/name/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);assert original=={n:file_record(p)for n,p in files.items()}
  bundle=store(O/name/'bundle/bundle.json',archive);primary=store(O/name/'bundle/primary.tar.xz',archive);resolve(bundle,archive);resolve(primary,archive)
  receipt=dict(kind='timelearner_actual_search_factor_DATA_archive',schema_version=1,source_job=name,bundle=bundle,primary=primary,source_model_revision=t['model_revision'],actual_model_epoch=t['actual_model_epoch'],source_DATA_sha256=original['actual-solo-DATA.json']['sha256'],source_training_outcome=t['training_outcome'],source_completed_boundary=False,effective_search_factor=t['effective_factor']['factor'],full_training_primary_archival_pending=True,full_training_source_retained=True,native_import_verified=False,classification_assessed=False,training_certificate_transferred=False,new_native_model_calls=0,scientific_verdict=None)
  friendly=archive/('experiments/2026-11-30/'+name+'-actual-DATA.json');write(friendly,receipt);assert load(friendly)==receipt;receipts[name]=dict(receipt=receipt,friendly=file_record(friendly))
 assert file_record(Path(q['audit_terminal']['path']))==q['audit_terminal']and _source_snapshot(A,q['actor_commit'])==before
 write(O/'terminal.json',dict(execution='completed',results=receipts,source_unchanged=True,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),new_native_model_calls=0,no_model_retry=True));raise
finally:pool.release(lease['token'],note='Two tiny physical DATA archives completed; original primary/physical models unchanged, no native execution.')
