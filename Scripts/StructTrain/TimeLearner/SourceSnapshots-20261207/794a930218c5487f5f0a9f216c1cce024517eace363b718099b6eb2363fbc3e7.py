from pathlib import Path
import os,sys,json,hashlib,ast,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
e=json.loads((T/'tl-cycle-Jump12-Branch32-Data2-archive-current-20261201-20261130.json').read_bytes());assert e['rc']==0;t=json.loads(e['stdout'])['files']['terminal.json']
j='M40-Branch32-catalogue-exact-byte-index-20261201-r2';D=T/(j+'-controls');assert not D.exists();D.mkdir()
w=r'''from pathlib import Path
import sys,os,json,hashlib,traceback,shutil
sys.dont_write_bytecode=True;C=Path(sys.argv[1]).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path.insert(0,str(A));O.mkdir()
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.generated_metadata import _write_new_encoded_json_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write(chr(10))
lease=None
try:
 assert hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256'];before=_source_snapshot(A,q['actor_commit'])
 nas=Path(q['archive_root']);source=resolve(q['catalogue'],nas);raw=source.read_bytes();assert len(raw)<=1024**2
 old=nas/q['old_named_relative_path'];old_record=file_record(old);assert json.loads(old.read_bytes())==json.loads(raw)
 assert shutil.disk_usage(B).free>=8*1024**3+1024**2
 main=Reservations.open_existing(B/'resource-reservations.sqlite3');budget=main.inspect();assert budget['reserved']['memory_bytes']+4*1024**3+256*1024**2<=budget['capacity']['memory_bytes']
 pool=Reservations(B/'catalogue-publication-io-20261201.sqlite3',capacity=dict(slots=1,memory_bytes=256*1024**2,disk_bytes=1024**2))
 target=nas/q['new_named_relative_path'];assert target.parent==old.parent and not target.exists()
 lease=pool.reserve(q['job_id'],[dict(path=str(O),access='write'),dict(path=str(C),access='read'),dict(path=str(source.parent),access='read'),dict(path=str(target.parent),access='write')],ttl_seconds=300,demands=dict(slots=1,memory_bytes=256*1024**2,disk_bytes=1024**2))
 new_record=_write_new_encoded_json_record(target,raw,output_root=nas)['file'];assert new_record['sha256']==q['catalogue']['sha256']and new_record['size']==q['catalogue']['bytes'];assert file_record(old)==old_record and _source_snapshot(A,q['actor_commit'])==before
 write(O/'terminal.json',dict(execution='completed',catalogue=q['catalogue'],exact_named_catalogue=new_record,catalogue_relative_path=q['new_named_relative_path'],old_named_catalogue=old_record,old_named_bytes_match_object=old_record['sha256']==q['catalogue']['sha256'],old_named_semantics_equal=True,old_named_file_retained=True,primary_objects_changed=False,new_Native_calls=0,source_root_commit=q['source_root_commit'],scientific_verdict=None))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
finally:
 if lease is not None:pool.release(lease['token'],note='Only a new exact-byte named JSON index created; original index and objects preserved.')
'''
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf-8')
q=dict(kind='timelearner_catalogue_exact_byte_index',schema_version=1,job_id=j,unit='timelearner-'+j,base='/media/user/Data/TimeLearnerRefactor',actor='/media/user/Data/TimeLearnerRefactor/operators/report-cache-timing-4188fa7749db-20261201',actor_commit='4188fa7749dbce937ebaa18597cb5c1df4e27d3e',archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive',catalogue=t['catalogue'],old_named_relative_path=t['catalogue_relative_path'],new_named_relative_path=t['catalogue_relative_path'][:-5]+'-reference-bytes-r2.json',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip())
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf-8');print(json.dumps(control_dispatch('17',q['base'],j,D,memory=256*1024**2,wall=600),ensure_ascii=False))
