from tl_remote_api_20261130 import *
worker=r'''from pathlib import Path
import datetime,hashlib,json,os,shutil,sys,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);A=Path(q['actor']);S=B/'readbacks'/q['source_gallery'];O=B/'readbacks'/q['job_id'];sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write(chr(10))
def settled(path,expected):
 previous=False
 for attempt in range(10):
  try:
   row=file_record(path);same=all(row[k]==expected[k]for k in ['size','sha256'])
   if same and previous:return row
   previous=same
  except(OSError,RuntimeError):previous=False
  time.sleep(.2)
 raise RuntimeError('owned_new_cache_copy_not_stable:'+str(path))
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();owner=load(S/'owner.json');stat=Path('/proc')/str(owner['pid'])/'stat';assert not stat.exists()or stat.read_text().rsplit(')',1)[1].split()[19]!=str(owner['start_ticks'])or stat.read_text().rsplit(')',1)[1].split()[0]in ['Z','X'];failure=load(S/'failure.json');assert q['expected_failure_fragment']in failure['reason'];mf=load(S/'figures/manifest.json');lt=load(S/'LT-report.json');assert len(mf['figures'])==8 and len(lt['trials'])==8 and lt['all_observations_complete'];assert(S/'index.html').is_file()
for row in mf['figures']:
 for file in row['files']+row['positive_full_view']['files']:
  r=file_record(S/'figures'/file['name']);assert r['size']==file['bytes']and r['sha256']==file['sha256']
for trial in lt['trials']:
 for view in trial['views']:
  for name in view['files']:assert(S/'LT'/trial['folder']/name).stat().st_size>0
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(S,'read'),(O,'write')]],ttl_seconds=3600,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=512*1024**2));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit'])
try:
 files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json'};copy_files=[]
 for folder,dirs,names in os.walk(S):
  dirs[:]=[x for x in dirs if x!='mpl-config']
  for name in names:
   path=Path(folder)/name;assert path.is_file()and not path.is_symlink();files['report/'+path.relative_to(S).as_posix()]=path;copy_files.append(path)
 assert sum(p.stat().st_size for p in files.values())<=256*1024**2;bundle=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);arc=Path(q['archive']);assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'];receipt=dict(kind='timelearner_COn_complete_frozen_Test_Soma_LT_report',schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=bundle['expanded_bytes'],original_gallery_failure=file_record(S/'failure.json'),figure_manifest=file_record(S/'figures/manifest.json'),actual_LT_report=file_record(S/'LT-report.json'),observations=8,all_somas_and_native_inputs=True,publication_metadata_recovery_only=True,figures_not_rebuilt=True,manual_visual_QA_pending=True,new_native_model_calls=0,scientific_verdict=None);cat=arc/'experiments/2026-11-30'/(q['job_id']+'.json');write(cat,receipt);raw=(json.dumps(receipt,ensure_ascii=False,indent=2,allow_nan=False)+chr(10)).encode();catrecord=settled(cat,dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest()));write(O/'archive-published.json',dict(catalogue=catrecord,receipt=receipt));target=None
 if q['copy_to_Data2']:
  data=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');assert load(data/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3';target=data/'cache/timelearner'/q['job_id'];assert not target.exists();volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');dlease=volume.reserve(q['job_id']+'-cache',[dict(path=str(target),access='write')],ttl_seconds=3600,demands=dict(disk_bytes=256*1024**2))
  try:
   target.mkdir()
   for src in copy_files:
    expected=file_record(src);dest=target/src.relative_to(S);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest);settled(dest,expected);assert file_record(src)==expected
  finally:volume.release(dlease['token'],note='Closed explicit figure-cache publication; see terminal for copy verification outcome.')
 assert _source_snapshot(A,q['actor_commit'])==before;write(O/'terminal.json',dict(execution='completed',catalogue=catrecord,shared_cache=str(target/'index.html')if target else None,source_cache=str(S/'index.html'),manual_visual_QA_pending=True,publication_metadata_recovered_without_render_or_Native_retry=True,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),source_figures_retained=True,new_native_model_calls=0));raise
finally:pool.release(lease['token'],note='Finite closed-figure publication ended; actual model and already rendered figures not repeated.')
'''
for ip,b,src,frag,copy in [('17','/media/user/Data/TimeLearnerRefactor','COn-frozen-Test-Soma-LT-gallery-17-20261130-r2','file changed during provenance capture',True),('12','/home/user/Nmsdk-experiments','COn-frozen-Test-Soma-LT-gallery-12-20261130','reservation_existing_database_required',False)]:
 j='COn-closed-figure-publication-'+ip+'-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();ast.parse(worker);(D/'worker.py').write_text(worker,'utf8');q=dict(job_id=j,unit='timelearner-'+j,base=b,actor=b+'/operators/count-C-factor-87cb3f4e-20261130',actor_commit='87cb3f4e1d7f8286aa27229840fc3d11bac8b8c2',source_gallery=src,expected_failure_fragment=frag,copy_to_Data2=copy,archive='/media/user/Data/Nmsdk-StructTrainExpArchive'if ip=='17'else'/mnt/disk4tb/Nmsdk-StructTrainExpArchive',archive_marker_sha256='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(ip,control_dispatch(ip,b,j,D,memory=3*1024**3,wall=3900))
