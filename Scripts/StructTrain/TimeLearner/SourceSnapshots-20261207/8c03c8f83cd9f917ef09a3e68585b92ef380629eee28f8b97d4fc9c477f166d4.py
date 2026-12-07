from tl_data4_ops_20261206 import *
import argparse
p=argparse.ArgumentParser();p.add_argument('host',type=int);p.add_argument('--history',action='append',default=[]);p.add_argument('--local-publication');p.add_argument('--label',default='closed-result-pack-a1');a=p.parse_args()
packages=[]
for value in a.history:
 label,filename=value.split('=',1);h=json.loads((T/filename).read_bytes());assert h['complete'];objects={}
 for batch in h['batches']:
  for row in batch['result']['source_objects']:
   assert row['relative_path']not in objects;objects[row['relative_path']]=row['reference']
 packages.append(dict(label=label,objects=objects,source_root=h.get('source_root',h['source_manifest']['source_root']),batch_catalogues=[x['catalogue']for x in h['batches']]))
if a.local_publication:
 x=remote(17,'from pathlib import Path;import json;O=Path('+repr(a.local_publication)+');print(json.dumps(dict(result=json.loads((O/"result.json").read_bytes()),catalogue=json.loads((O/"catalogue-reference.json").read_bytes()))))')
 packages.append(dict(label='main',objects={r['relative_path']:r['reference']for r in x['result']['source_objects']},source_root=x['result']['source_root'],batch_catalogues=[x['catalogue']]))
cfg=dict(packages=packages,host=str(a.host),label=a.label,output=BASE[17]+'/maintenance/Data4Consolidation-20261206-a1/catalogue-host'+str(a.host)+'-'+a.label)
w=r'''
from pathlib import Path
import sys,json,time,traceback
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-ae918ee33d04-20261206';AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');O=Path(cfg['output']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.consolidation_catalogue import load_catalogue,_source_path
from Scripts.StructTrain.TimeLearner import external_archive as archive
reg=Reservations.open_existing(B/'resource-reservations.sqlite3')
deadline=time.monotonic()+1800
while True:
 try:
  lease=reg.reserve('Data4-host'+cfg['host']+'-catalogue-'+cfg['label'],[dict(path=str(O),access='write'),dict(path=str(AR),access='write'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=128*1024**2));break
 except ReservationError as e:
  if str(e)not in('reservation_resource_conflict','reservation_capacity_exhausted')or time.monotonic()>=deadline:raise
  time.sleep(5)

try:
 cases=[];source_files={};deferred=[];pending=[];loose=[];batches=[]
 for package in cfg['packages']:
  objects=package['objects'];label=package['label'];batches.extend(package['batch_catalogues'])
  source_files.update({label+'/'+name:ref for name,ref in objects.items()})
  found=0
  for name,ref in sorted(objects.items()):
   if name.startswith('case-')and name.endswith('/payload/result.json'):
    source=json.loads(archive.resolve(ref,AR).read_bytes());prefix=name[:-len('result.json')];files={n[len(prefix):]:r for n,r in objects.items()if n.startswith(prefix)}
    assert set(files)=={'result.json','bundle/bundle.json','bundle/primary.tar.xz'},(label,name,list(files))
    index=json.loads(archive.resolve(files['bundle/bundle.json'],AR).read_bytes())
    assert(index['archive_sha256'],index['archive_bytes'])==(files['bundle/primary.tar.xz']['sha256'],files['bundle/primary.tar.xz']['bytes'])
    cases.append(dict(original_source_roots=source['source_roots'],case=label+'/'+name.split('/')[0],package_files=files,expanded_bytes=source['source_expanded_bytes'],files=source['verification']['files'],filesystem_links=source.get('filesystem_links',{}),structured_filesystem_links=source.get('structured_filesystem_links',{}),restore_spec='result.json',scientific_verdict=None));found+=1
  producer=json.loads(archive.resolve(objects['result.json'],AR).read_bytes());assert found==len(producer['completed']),(found,len(producer['completed']))
  deferred.extend(dict(package=label,record=x)for x in producer.get('deferred',[]));pending.extend(dict(package=label,record=x)for x in producer.get('pending',[]));loose.extend(dict(package=label,record=x)for x in producer.get('loose_or_link_entries',producer.get('loose_job_root_files',[])))
 # Earlier producer snapshots retain their original refs; current coverage is reconciled by source path.
 completed_roots=[(_source_path(root),c['case'])for c in cases for root in c['original_source_roots'].values()]
 def root_paths(row):
  roots=row.get('roots',row.get('source_roots'));assert isinstance(roots,dict)and roots
  return tuple(_source_path(v)for v in roots.values())
 def key(paths):
  from pathlib import PureWindowsPath
  return tuple(sorted(p.as_posix().casefold()if isinstance(p,PureWindowsPath)else p.as_posix()for p in paths))
 def covering(paths):
  ids=set()
  for path in paths:
   matches={ident for root,ident in completed_roots if type(path)is type(root)and path.is_relative_to(root)}
   if not matches:return []
   ids.update(matches)
  return sorted(ids)
 unique_deferred={key(root_paths(r['record'])):r for r in deferred};resolved=[];current_deferred=[];empty_keys=set()
 for ident,r in unique_deferred.items():
  ids=covering(root_paths(r['record']))
  if ids:resolved.append(dict(original_record=r,resolved_by_cases=ids))
  else:
   current_deferred.append(r)
   if r['record'].get('reason')=='tree_bundle_empty_sources':empty_keys.add(ident)
 unique_pending={key(root_paths(r['record'])):r for r in pending}
 pending=[r for ident,r in unique_pending.items()if ident not in unique_deferred and not covering(root_paths(r['record']))]
 loose=list({_source_path(r['record'] if isinstance(r['record'],str) else r['record']['path']).as_posix():r for r in loose}.values())
 deferred=current_deferred
 catalogue=dict(kind='TimeLearner_Data4_host_results_catalogue',schema_version=1,source_host=cfg['host'],source_package_roots={x['label']:x['source_root']for x in cfg['packages']},source_files=source_files,batch_catalogues=batches,cases=cases,empty_or_deferred_roots=deferred,resolved_deferred_roots=resolved,captured_empty_roots=len(empty_keys),pending_cases=pending,pending_loose_entries=loose,all_published_payloads_verified=True,old_git_commits_rewritten=False,original_sources_deleted=False,complete_host_data_consolidation=False)
 write_json_record(O/'catalogue.json',catalogue,output_root=O);load_catalogue(O/'catalogue.json');ref=archive.store(O/'catalogue.json',AR)
 target=AR/'maintenance/2026-12-06'/('host-'+cfg['host']+'-'+cfg['label']+'.json')
 with target.open('xb')as f:f.write((O/'catalogue.json').read_bytes())
 assert archive._sha(target)==ref['sha256']
 result=dict(catalogue=ref,named_catalogue=str(target),cases=len(cases),raw_bytes=sum(c['expanded_bytes']for c in cases),deferred=len(deferred),resolved_deferred=len(resolved),captured_empty_roots=len(empty_keys),pending_cases=len(pending),loose=len(loose),restore_candidates=[dict(case=c['case'],roots=c['original_source_roots'],expanded_bytes=c['expanded_bytes'],files=c['files'])for c in cases if 0<c['expanded_bytes']<128*1024**2][:12])
 write_json_record(O/'result.json',result,output_root=O);print(json.dumps(result),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc()),output_root=O);raise
finally:reg.release(lease['token'],note='Published packages indexed with explicit remaining source coverage')
'''
x=launch(17,BASE[17]+'/operators/data4-storage-ae918ee33d04-20261206',cfg['output'],'cfg='+repr(cfg)+'\n'+w,'Data4-host-results-catalogue',memory=1024**3,wall=3600);save('tl-data4-host'+str(a.host)+'-'+a.label+'-catalogue-launch-20261206.json',x);print(json.dumps(x))
