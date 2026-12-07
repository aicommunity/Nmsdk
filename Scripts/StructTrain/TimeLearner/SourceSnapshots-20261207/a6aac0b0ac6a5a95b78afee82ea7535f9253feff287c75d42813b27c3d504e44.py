
from pathlib import Path
import hashlib,json,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']='/mnt/disk4tb/Nmsdk-StructTrainExpArchive'
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks'/q['job_id'];assert not O.exists();A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES

def write(p,v):
 with Path(p).open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
assert file_record(C/'worker.py')['sha256']==q['worker_sha256'];arc=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189'
catpath=arc/q['catalogue'];cat=json.loads(catpath.read_bytes());assert cat.get('schema_version')==1;assert shutil.disk_usage(B).free>=36*1024**3
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(arc,'read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=4*1024**3));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));write(O/'reservation.json',lease);before=_source_snapshot(A,q['actor_commit']);stop=threading.Event();errors=[]
def watch():
 while not stop.wait(10):
  try:
   assert shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=4*1024**3;pool.heartbeat(lease['token'],ttl_seconds=600)
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 write(O/'source-catalogue.json',dict(record=file_record(catpath),content=cat));(O/'packet').mkdir();bundle=resolve(cat['bundle'],arc);shutil.copyfile(bundle,O/'packet/bundle.json');write(O/'packet/primary.tar.xz.archive.json',cat['primary']);result=restore_native_bundle(O/'packet/bundle.json',O/'restored',compatibility=RETAIN_ALIASES);write(O/'restoration.json',result)
 assert result['archive_members_verified']==cat['members']and not errors
 root=O/'restored';candidates=[]
 for p in root.rglob('*.json'):
  if 'runtime'not in p.name.lower()or p.stat().st_size>256*1024:continue
  try:r=json.loads(p.read_bytes())
  except Exception:continue
  if type(r)is dict and r.get('schema_version')==2 and type(r.get('executable'))is dict and r['executable']['path'].endswith('/NeuroModelerConsole')and type(r.get('source_closure'))is dict:
   candidates.append(dict(path=p.relative_to(root).as_posix(),record=file_record(p),source_head=r['source_closure']['root']['head'],Pulse_head=r['source_closure'].get('Libraries/Nmsdk-PulseLib',{}).get('head'),runtime_fingerprint=r['runtime_fingerprint'],executable=r['executable'],app_ini=r['app_ini'],compiler=r['compiler'],loader_environment=r['loader_environment'],resolved_libraries=r['resolved_libraries']))
 assert candidates and all(c['Pulse_head']=='0d001c5cd3d658bd96c6d49efc3bcda8d4fcfdb8'for c in candidates)
 members=json.loads((O/'packet/bundle.json').read_bytes())['members'];prefixes={}
 for n in members:prefixes[n.split('/')[0]]=prefixes.get(n.split('/')[0],0)+1
 elf=[dict(path=p.relative_to(root).as_posix(),record=file_record(p))for p in root.rglob('NeuroModelerConsole')if p.is_file()and p.open('rb').read(4)==b'\x7fELF']
 assert elf;write(O/'runtime-candidates.json',dict(candidates=candidates,ELF_executables=elf,prefixes=prefixes,source_checkout_changed=False,native_model_executed=False));assert _source_snapshot(A,q['actor_commit'])==before
 write(O/'terminal.json',dict(execution='completed',archive_members_verified=result['archive_members_verified'],runtime_candidates=len(candidates),ELF_executables=len(elf),native_model_executed=False,source_checkout_changed=False,scientific_worker_admitted=False,source_unchanged=True,scientific_verdict=None))
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),source_archive_retained=True,native_model_executed=False));raise
finally:
 stop.set();thread.join(15);pool.release(lease['token'],note='Closed full archive restoration and portable-runtime inventory; no model execution or source checkout yet.')
