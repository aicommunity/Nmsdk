import sys,os,json,shutil,threading,traceback,hashlib,statistics
from pathlib import Path
os.environ.update(GIT_OPTIONAL_LOCKS='0',GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='core.preloadindex',GIT_CONFIG_VALUE_0='false',GIT_CONFIG_KEY_1='index.threads',GIT_CONFIG_VALUE_1='1')
control=Path(__file__).parent;q=json.loads((control/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner import external_archive,tree_primary_bundle
base=Path('/home/user/Nmsdk-experiments');archive=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');out=base/'readbacks'/q['job_id'];assert not out.exists()
assert file_record(Path(__file__))['sha256']==q['driver_sha256'] and os.sched_getaffinity(0)=={3} and os.getpriority(os.PRIO_PROCESS,0)==10
r=Reservations.open_existing(base/'resource-reservations.sqlite3');v=Reservations.open_existing(base/'resource-reservations-archive-publication.sqlite3')
roots=[base/'readbacks'/n for n in q['profiles']]
for p in roots:assert inspect(base/'controls'/p.name/'process')['all_processes_closed'] and json.loads((p/'terminal.json').read_bytes())['execution']=='completed'
resources=[dict(path=str(p),access=a) for p,a in [(control,'read'),(source,'read'),(out,'write')]+[(p,'read') for p in roots]+[(Path(x['path']),'read') for x in q['native_roots'] if x['storage']=='local']]
lease=r.reserve(q['job_id'],resources,ttl_seconds=1800,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=q['maximum_new_bytes']))
stop=threading.Event();errors=[];vlease=None;accepted=False

def write(n,value):
 with (out/n).open('x') as f:json.dump(value,f,indent=2);f.write('\n')
def budget():
 assert not errors,errors
 assert shutil.disk_usage(base).free>=16*1024**3 and shutil.disk_usage(archive).free>=32*1024**3
 assert sum(p.stat().st_size for p in out.rglob('*') if p.is_file())<q['maximum_new_bytes']
def guard():
 while not stop.wait(5):
  try:
   r.heartbeat(lease['token'],ttl_seconds=1800)
   if vlease is not None:v.heartbeat(vlease['token'],ttl_seconds=1800)
   budget()
  except BaseException as e:errors.append(repr(e));return

def check(folder):
 result=[]
 for name in q['profiles']:
  d=folder/name;t=json.loads((d/'terminal.json').read_bytes());assert t['pairs']==5 and t['native_jobs']==10 and t['within_5_percent'] and t['execution']=='completed'
  pairs=[json.loads((d/('pair-'+str(i)+'.json')).read_bytes()) for i in range(1,6)]
  for i,p in enumerate(pairs):
   assert p['pair']==i+1 and p['order']==(['legacy','nmrec'] if i%2==0 else ['nmrec','legacy'])
   assert p['runs']['legacy']['primary']==p['runs']['nmrec']['primary']==pairs[0]['runs']['legacy']['primary']
  medians={k:statistics.median(p['runs'][k]['job_wall_seconds'] for p in pairs) for k in ['legacy','nmrec']};assert medians==t['median_full_job_seconds'] and medians['nmrec']/medians['legacy']==t['median_new_over_legacy']
  result.append(dict(job_id=name,profile=t['profile'],storage=t['storage'],ratio=t['median_new_over_legacy']))
 assert len(result)==16 and len({(p['storage'],p['profile']) for p in result})==16
 return result
try:
 out.mkdir();write('reservation.json',lease);thread=threading.Thread(target=guard,daemon=True);thread.start();before=source_closure(source);assert before['root']['head']==q['source_commit'];evidence=out/'source-evidence';evidence.mkdir();observations=[]
 ledger=r.inspect();volume=v.inspect()
 for p in roots:
  closure=inspect(base/'controls'/p.name/'process');assert closure['all_processes_closed']
  leases=[dict(job_id=a['job_id'],state=a['state']) for a in ledger['leases'] if a['job_id']==p.name];assert leases and all(a['state']=='released' for a in leases)
  t=json.loads((p/'terminal.json').read_bytes())
  if t['storage']=='SMB':assert all(a['state']=='released' for a in volume['leases'] if a['job_id']==p.name+'-volume')
  observations.append(dict(job_id=p.name,closure=closure,leases=leases));d=evidence/p.name;d.mkdir()
  for n in ['terminal.json','runtime.json','reservation.json']+['pair-'+str(i)+'.json' for i in range(1,6)]+(['storage-mount.json','volume-reservation.json'] if t['storage']=='SMB' else [])+(['prior-failure-reanalysis.json'] if (p/'prior-failure-reanalysis.json').is_file() else []):
   shutil.copyfile(p/n,d/n);assert file_record(p/n)['sha256']==file_record(d/n)['sha256']
 original=check(evidence);write('original-validation.json',original);write('kernel-observations.json',observations);budget()
 vlease=v.reserve(q['job_id']+'-Data4',[dict(path=str(archive/'objects/sha256'),access='write')]+[dict(path=x['path'],access='read') for x in q['native_roots'] if x['storage']=='SMB'],ttl_seconds=1800,demands=dict(disk_bytes=q['maximum_archive_bytes']));write('archive-reservation.json',vlease)
 category_rows=[];native_roots={x['job_id']:Path(x['path']) for x in q['native_roots']}
 for name in q['profiles']:
  for i in range(1,6):
   pair=json.loads((evidence/name/('pair-'+str(i)+'.json')).read_bytes())
   for protocol,run in pair['runs'].items():
    folder=Path(run['manifest']['path']).parent;assert folder.parent==native_roots[name]
    files=[p for p in folder.rglob('*') if p.is_file()];assert len(files)==run['physical_job_files'] and sum(p.stat().st_size for p in files)==run['physical_job_bytes']
    categories={k:0 for k in ['trace','model_snapshots_and_objects','events','component_state','metadata_and_inputs','messages']}
    for p in files:
     size=p.stat().st_size;relative=p.relative_to(folder).as_posix()
     if relative=='native/recording.nmrec':continue
     if relative.startswith('native/') and p.suffix=='.csv':key='trace'
     elif relative in ['native/initial-state.json','native/final-state.json']:key='model_snapshots_and_objects'
     elif not relative.startswith('native/') and (p.suffix in ['.log','.txt'] or p.name.startswith(('stdout','stderr'))):key='messages'
     else:key='metadata_and_inputs'
     categories[key]+=size
    if protocol=='nmrec':
     accounting=run['storage_accounting'];parts=accounting['categories'];assert sum(v['stored_bytes'] for v in parts.values())==accounting['container']['size']
     categories['trace']+=parts['trace']['stored_bytes'];categories['model_snapshots_and_objects']+=sum(parts[k]['stored_bytes'] for k in ['model_objects','snapshots']);categories['events']+=parts['events']['stored_bytes'];categories['metadata_and_inputs']+=sum(parts[k]['stored_bytes'] for k in ['metadata','container_framing'])
     policy=json.loads((folder/'input/recorded-job.json').read_bytes())['recording'];assert not policy['diagnostics']['components']
    assert sum(categories.values())==run['physical_job_bytes']
    category_rows.append(dict(job_id=name,pair=i,format=protocol,categories=categories,job_bytes=run['physical_job_bytes'],job_files=len(files)))
 assert len(category_rows)==160;(out/'accounting').mkdir();write('accounting/category-storage.json',dict(scope='Whole-job bytes; models means initial/final state documents plus model-object/snapshot frames; job/config carriers are metadata/inputs; diagnostic component state disabled',rows=category_rows))
 result=tree_primary_bundle.create({'profiles':evidence,'accounting':out/'accounting'},out/'packed',maximum_files=300,maximum_bytes=16*1024**2)
 assert result['verification']['all_original_bytes_verified'] and result['source_namespace_unchanged']
 mapping={'primary.tar.xz':out/'packed/bundle/primary.tar.xz','bundle.json':out/'packed/bundle/bundle.json','result.json':out/'packed/result.json'};assert sum(p.stat().st_size for p in mapping.values())<q['maximum_archive_bytes']
 refs={n:external_archive.store(p,archive) for n,p in mapping.items()};write('Data4-references.json',refs);cache=out/'archive-cache';(cache/'bundle').mkdir(parents=True)
 for n,ref in refs.items():
  target=cache/'bundle'/n if n in ['primary.tar.xz','bundle.json'] else cache/n
  external_archive.materialize(ref,target,archive);record=file_record(target);assert record['sha256']==ref['sha256'] and record['size']==ref['bytes']
 v.release(vlease['token'],note='Performance evidence published and all objects SHA read back');vlease=None
 restored=tree_primary_bundle.restore(cache/'result.json',out/'restored');write('restore.json',restored);assert check(out/'restored/profiles')==original;assert source_closure(source)==before;budget()
 write('validation.json',dict(kind='recording_performance_published_restore',schema_version=1,execution='completed',profiles=16,pairs=80,native_jobs=160,all_original_bytes_verified=True,all_pairs_revalidated_after_restore=True,rows=original,restored_files=restored['retained_regular_files'],scope='Auxiliary performance/capture/physical-digest metadata only; original native trace outputs retained separately',no_new_native_calculation=True,full_R1_R4_acceptance=False,scientific_verdict=None));accepted=True
except BaseException as e:
 if out.exists():write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc()))
 raise
finally:
 stop.set()
 if 'thread' in globals():thread.join(timeout=10)
 if vlease is not None:v.release(vlease['token'],note='Failed publication attempt closed; source preserved')
 group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/');closed=set(map(int,(group/'cgroup.procs').read_text().split()))=={os.getpid()}
 if out.exists():write('terminal.json',dict(execution='completed' if accepted else 'failed',all_other_processes_closed=closed,full_R1_R4_acceptance=False,scientific_verdict=None))
 if closed:r.release(lease['token'],note='Performance publication and restored metadata revalidation closed')
