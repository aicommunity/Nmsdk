import sys,os,json,shutil,threading,traceback,hashlib,struct
from pathlib import Path
os.environ.update(GIT_OPTIONAL_LOCKS='0',GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='core.preloadindex',GIT_CONFIG_VALUE_0='false',GIT_CONFIG_KEY_1='index.threads',GIT_CONFIG_VALUE_1='1')
control=Path(__file__).parent;q=json.loads((control/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
from Scripts.StructTrain.TimeLearner import external_archive,tree_primary_bundle
from Scripts.StructTrain.TimeLearner.native_evidence import load,audit_probe,EvidenceError
from Scripts.StructTrain.TimeLearner.trace_io import probe_rows
base=Path('/home/user/Nmsdk-experiments');inputs=Path(q['input_root']);archive=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');out=base/'readbacks'/q['job_id'];assert not out.exists()
assert file_record(Path(__file__))['sha256']==q['driver_sha256'] and os.sched_getaffinity(0)=={3} and os.getpriority(os.PRIO_PROCESS,0)==10
registry=Reservations.open_existing(base/'resource-reservations.sqlite3');volume=Reservations.open_existing(base/'resource-reservations-archive-publication.sqlite3')
lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a) for p,a in ((source,'read'),(control,'read'),(out,'write'))],ttl_seconds=7200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=q['maximum_new_bytes']))
stop=threading.Event();errors=[];vlease=None;accepted=False

def write(name,value):
 with (out/name).open('x') as data:json.dump(value,data,indent=2)
def budget():
 assert not errors,errors
 assert shutil.disk_usage(base).free>=16*1024**3 and shutil.disk_usage(archive).free>=32*1024**3
 assert _allocated_output_bytes(out)<q['maximum_new_bytes']
def guard():
 while not stop.wait(5):
  try:
   registry.heartbeat(lease['token'],ttl_seconds=7200)
   if vlease is not None:volume.heartbeat(vlease['token'],ttl_seconds=7200)
   budget()
  except BaseException as e:errors.append(str(e));return

def scorer(packet,path):
 try:return dict(result=audit_probe(packet,path))
 except EvidenceError as e:return dict(refused=str(e))
try:
 out.mkdir();write('reservation.json',lease);thread=threading.Thread(target=guard,daemon=True);thread.start();budget()
 before=source_closure(source);assert before['root']['head']==q['source_commit']
 for name,expected in q['input_hashes'].items():
  r=file_record(inputs/name);assert dict(bytes=r['size'],sha256=r['sha256'])==expected,name
 assert load(inputs/'terminal.json')['execution']=='completed' and load(inputs/'process-result.json')['all_processes_closed']
 captured=load(inputs/'validation.json');assert captured['conversions']==q['expected_conversions'] and captured['samples']==q['expected_samples'] and captured['original_bytes_preserved'] and captured['local_R0_restore_and_scoring_equal']
 mapping={'primary.tar.xz':inputs/'captured/bundle/primary.tar.xz','bundle.json':inputs/'captured/bundle/bundle.json','result.json':inputs/'captured/result.json','validation.json':inputs/'validation.json'}
 assert sum(p.stat().st_size for p in mapping.values())<q['maximum_archive_bytes']
 vlease=volume.reserve(q['job_id']+'-Data4',[dict(path=str(archive/'objects/sha256'),access='write')],ttl_seconds=7200,demands=dict(disk_bytes=q['maximum_archive_bytes']));write('archive-reservation.json',vlease)
 refs={name:external_archive.store(path,archive) for name,path in mapping.items()};write('Data4-references.json',refs)
 cache=out/'archive-cache';cache.mkdir()
 for name,ref in refs.items():
  target=cache/'bundle'/name if name in ('primary.tar.xz','bundle.json') else cache/name
  external_archive.materialize(ref,target,archive)
  r=file_record(target);assert r['sha256']==ref['sha256'] and r['size']==ref['bytes']
 volume.release(vlease['token'],note='Full600-probe corpus published and every object SHA read back');vlease=None
 tree_primary_bundle.restore(cache/'result.json',out/'restored')
 original=out/'restored/original';converted=out/'restored/converted';manifest=load(inputs/'corpus-manifest.json')
 for name,expected in manifest['members'].items():
  r=file_record(original/name);assert dict(bytes=r['size'],sha256=r['sha256'])==expected,name
 checks=[]
 for row in captured['conversions_detail']:
  packet=load((original/row['source']).with_suffix('.json'));container=converted/row['container'];assert file_record(container)['sha256']==row['container_sha256']
  assert scorer(packet,original/row['source'])==scorer(packet,container)==row['audit'],row['source']
  samples=iter(probe_rows(container,packet));header=next(samples);count=0;digest=hashlib.sha256()
  for values in samples:digest.update(struct.pack('<'+'d'*len(values),*[float(v) for v in values]));count+=1
  assert dict(header=header,samples=count,sha256=digest.hexdigest())==row['decoded'],row['source']
  checks.append(dict(source=row['source'],samples=count,scientific_audit_equal=True))
 assert len(checks)==q['expected_conversions'] and sum(r['samples'] for r in checks)==q['expected_samples']
 assert source_closure(source)==before;budget()
 write('validation.json',dict(execution='completed',Data4_publication_completed=True,restored_original_members=len(manifest['members']),conversions=len(checks),samples=sum(r['samples'] for r in checks),all_scientific_audits_and_decoded_bits_equal=True,original_lexical_bytes_preserved=True,plotting_completed=False,full_R1_R4_acceptance=False,scientific_verdict=None));accepted=True
except BaseException as e:
 if out.exists():write('failure.json',dict(reason=str(e),traceback=traceback.format_exc()))
 raise
finally:
 stop.set()
 if 'thread' in globals():thread.join(timeout=10)
 if vlease is not None:volume.release(vlease['token'],note='Failed attempt closed; original and archive objects retained')
 group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
 closed=set(map(int,(group/'cgroup.procs').read_text().split()))=={os.getpid()}
 if out.exists():write('terminal.json',dict(execution='completed' if accepted else 'failed',all_other_processes_closed=closed,full_R1_R4_acceptance=False,scientific_verdict=None))
 if closed:registry.release(lease['token'],note='Owned historical corpus publication and600audits closed')
