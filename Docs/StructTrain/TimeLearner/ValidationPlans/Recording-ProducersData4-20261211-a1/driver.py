import sys,os,json,shutil,threading,traceback,hashlib
from pathlib import Path
os.environ.update(GIT_OPTIONAL_LOCKS='0',GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='core.preloadindex',GIT_CONFIG_VALUE_0='false',GIT_CONFIG_KEY_1='index.threads',GIT_CONFIG_VALUE_1='1')
control=Path(__file__).parent;q=json.loads((control/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner import external_archive,tree_primary_bundle
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_run_manifest
from Scripts.StructTrain.TimeLearner.native_calibration_worker import audit_run_manifest as audit_calibration
from Scripts.StructTrain.TimeLearner.artifact_bundle import verify_packaged_run_inventory
base=Path('/home/user/Nmsdk-experiments');producer=base/'readbacks'/q['source_job'];portable=producer/'portable';archive=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');out=base/'readbacks'/q['job_id'];assert not out.exists()
assert file_record(Path(__file__))['sha256']==q['driver_sha256'] and os.sched_getaffinity(0)=={3} and os.getpriority(os.PRIO_PROCESS,0)==10
assert inspect(base/'controls'/q['source_job']/'process')['all_processes_closed']
assert load(producer/'terminal.json')['execution']=='completed'
r=Reservations.open_existing(base/'resource-reservations.sqlite3');v=Reservations.open_existing(base/'resource-reservations-archive-publication.sqlite3')
lease=r.reserve(q['job_id'],[dict(path=str(p),access=a) for p,a in [(control,'read'),(source,'read'),(producer,'read'),(out,'write')]],ttl_seconds=7200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=q['maximum_new_bytes']))
stop=threading.Event();errors=[];vlease=None;accepted=False

def write(n,value):
 with (out/n).open('x') as f:json.dump(value,f,indent=2);f.write('\n')
def budget():
 assert not errors,errors
 assert shutil.disk_usage(base).free>=16*1024**3 and shutil.disk_usage(archive).free>=32*1024**3
 assert _allocated_output_bytes(out)<q['maximum_new_bytes']
def guard():
 while not stop.wait(5):
  try:
   r.heartbeat(lease['token'],ttl_seconds=7200)
   if vlease is not None:v.heartbeat(vlease['token'],ttl_seconds=7200)
   budget()
  except BaseException as e:errors.append(str(e));return
try:
 out.mkdir();write('reservation.json',lease);thread=threading.Thread(target=guard,daemon=True);thread.start();budget();before=source_closure(source);assert before['root']['head']==q['source_commit']
 original=load(producer/'portable-audits.json');assert len(original['runs'])==8
 names={row['model']+'-'+row['mode']+'-'+row['format'] for row in original['runs']};assert names==set(q['runs'])
 files=[p for p in portable.rglob('*') if p.is_file()];assert len(files)==q['expected_source_files'] and sum(p.stat().st_size for p in files)==q['expected_source_bytes']
 for row in original['runs']:
  name=row['model']+'-'+row['mode']+'-'+row['format'];folder=portable/name
  audited=audit_run_manifest(folder/'run-manifest.json') if row['mode']=='Train' else audit_calibration(folder/'run-manifest.json',post_tune=True)
  assert audited==row['analysis'],'prepublication_audit_changed:'+name
 evidence=out/'source-evidence';evidence.mkdir()
 for n in ['ab-result.json','portable-audits.json','terminal.json']:shutil.copyfile(producer/n,evidence/n)
 result=tree_primary_bundle.create({'runs':portable,'evidence':evidence},out/'packed',maximum_files=1000,maximum_bytes=256*1024**2)
 assert result['verification']['all_original_bytes_verified'] and result['source_namespace_unchanged'] and result['source_files_deleted']==0
 mapping={'primary.tar.xz':out/'packed/bundle/primary.tar.xz','bundle.json':out/'packed/bundle/bundle.json','result.json':out/'packed/result.json'}
 assert sum(p.stat().st_size for p in mapping.values())<q['maximum_archive_bytes'];budget()
 vlease=v.reserve(q['job_id']+'-Data4',[dict(path=str(archive/'objects/sha256'),access='write')],ttl_seconds=7200,demands=dict(disk_bytes=q['maximum_archive_bytes']));write('archive-reservation.json',vlease)
 refs={n:external_archive.store(p,archive) for n,p in mapping.items()};write('Data4-references.json',refs)
 cache=out/'archive-cache';(cache/'bundle').mkdir(parents=True)
 for n,ref in refs.items():
  target=cache/'bundle'/n if n in ['primary.tar.xz','bundle.json'] else cache/n
  external_archive.materialize(ref,target,archive);record=file_record(target);assert record['sha256']==ref['sha256'] and record['size']==ref['bytes']
 v.release(vlease['token'],note='Closed producer bundle published and every object SHA read back');vlease=None
 restored=tree_primary_bundle.restore(cache/'result.json',out/'restored');write('restore.json',restored)
 assert restored['retained_regular_files']==q['expected_source_files']+3 and restored['archive_members_verified']==q['expected_source_files']+3
 inventory={};manifests={};audits=[];metrics=[]
 root=out/'restored/runs';expected={(r['model'],r['mode'],r['format']):r['analysis'] for r in original['runs']}
 for name in sorted(q['runs']):
  model,mode,fmt=name.split('-');folder=root/name
  actual=audit_run_manifest(folder/'run-manifest.json') if mode=='Train' else audit_calibration(folder/'run-manifest.json',post_tune=True)
  assert actual==expected[(model,mode,fmt)],name
  audits.append(dict(model=model,mode=mode,format=fmt,analysis=actual))
  items=[p for p in folder.rglob('*') if p.is_file()];metrics.append(dict(model=model,mode=mode,format=fmt,portable_files=len(items),portable_bytes=sum(p.stat().st_size for p in items)))
 for p in root.rglob('*'):
  if p.is_file():
   record=file_record(p);name=p.relative_to(root).as_posix();inventory[name]=dict(bytes=record['size'],sha256=record['sha256'])
   if p.name=='run-manifest.json':manifests[name]=p.read_bytes()
 inclusion=verify_packaged_run_inventory(inventory,manifests);assert inclusion==original['inclusion']
 write('restored-audits.json',dict(runs=audits,inclusion=inclusion));write('storage-metrics.json',metrics)
 assert source_closure(source)==before;budget()
 write('validation.json',dict(kind='recording_producers_published_restore',schema_version=1,execution='completed',Data4_publication_completed=True,source_job=q['source_job'],restored_files=q['expected_source_files']+3,portable_runs=8,all_original_bytes_verified=True,all_eight_audits_equal=True,packaged_run_inclusion_equal=True,restored_portable_bytes=q['expected_source_bytes'],no_new_native_calculation=True,full_R1_R4_acceptance=False,scientific_verdict=None));accepted=True
except BaseException as e:
 if out.exists():write('failure.json',dict(reason=str(e),traceback=traceback.format_exc()))
 raise
finally:
 stop.set()
 if 'thread' in globals():thread.join(timeout=10)
 if vlease is not None:v.release(vlease['token'],note='Failed attempt closed; source bytes and published objects retained')
 group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
 closed=set(map(int,(group/'cgroup.procs').read_text().split()))=={os.getpid()}
 if out.exists():write('terminal.json',dict(execution='completed' if accepted else 'failed',all_other_processes_closed=closed,full_R1_R4_acceptance=False,scientific_verdict=None))
 if closed:r.release(lease['token'],note='Owned producer publication, restore and eight auditors closed')
