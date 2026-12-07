from pathlib import Path
import sys,os,json,hashlib,ast,subprocess
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
job='m40-fast3-retained2-reader-receipt-20261203';D=T/(job+'-controls');assert not D.exists();D.mkdir();raw=(T/'tl-fast3-retained2-independent-reader-actual-20261203.json').read_bytes();assert hashlib.sha256(raw).hexdigest()=='4ccccc1203dbd2ed98095d3d81655c85aa07334dc99fce491ad0751d9412ed8e';(D/'reader.json').write_bytes(raw)
B='/media/user/Data/TimeLearnerRefactor';q=dict(kind='timelearner_closed_reader_receipt_publication',schema_version=1,job_id=job,unit='timelearner-'+job,base=B,actor=B+'/operators/split-output-archive-55405cc0632a-20261202-r2',actor_commit='55405cc0632a9158b67646716aba51eafe2717a5',reader_bytes=len(raw),reader_sha256=hashlib.sha256(raw).hexdigest(),source_record=json.loads((T/'tl-fast3-retained2-Win14-reader-current-20261203.json').read_bytes())['terminal']['reader'],minimum_base_free_bytes=8*1024**3,minimum_data_free_bytes=32*1024**3,new_Native_calls=0)
worker=r'''from pathlib import Path
import sys,json,os,datetime,traceback,shutil
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];assert not O.exists();O.mkdir()
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.dont_write_bytecode=True;A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.external_archive import store_data2,resolve
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
main=volume=lease=vlease=None
try:
 def write(n,v):return write_json_record(O/n,v,output_root=O)['file']
 source=file_record(C/'reader.json');assert(source['size'],source['sha256'])==(q['reader_bytes'],q['reader_sha256']);assert(source['size'],source['sha256'])==(q['source_record']['size'],q['source_record']['sha256'])
 assert shutil.disk_usage(B).free>=q['minimum_base_free_bytes']+1024**2
 data=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');assert shutil.disk_usage(data).free>=q['minimum_data_free_bytes']+4*1024**2
 write('owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 before=_source_snapshot(A,q['actor_commit']);main=Reservations.open_existing(B/'resource-reservations.sqlite3');volume=Reservations.open_existing(B/'Data2-gallery-volume-20261201.sqlite3');assert not main.disk_only and volume.disk_only
 lease=main.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(O,'write')]],ttl_seconds=300,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=1024**2))
 vlease=volume.reserve(q['job_id'],[dict(path=str(data/'archive'),access='write')],ttl_seconds=300,demands=dict(disk_bytes=4*1024**2));write('reservations.json',dict(main=lease,volume=vlease))
 ref=store_data2(C/'reader.json',data);verified=resolve(ref,data_root=data);assert file_record(verified)['sha256']==q['reader_sha256'];assert _source_snapshot(A,q['actor_commit'])==before
 write('terminal.json',dict(execution='completed',validity='valid',source_record=q['source_record'],reader_object=ref,source_bytes_unchanged=True,source_actor_unchanged=True,new_Native_calls=0,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
finally:
 if vlease is not None:volume.release(vlease['token'],note='reader metadata publication ended')
 if lease is not None:main.release(lease['token'],note='reader metadata publication ended')
''';ast.parse(worker);(D/'worker.py').write_text(worker,'utf8');q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');launch=control_dispatch('17',B,job,D,memory=2*1024**3,wall=1800,transport_timeout=55,cpu_quota_percent=100);(T/'tl-fast3-retained2-reader-receipt-publication-20261203.json').write_text(json.dumps(dict(request=q,launch=launch),indent=2)+'\n','utf8');print(json.dumps(launch))
