from tl_data4_ops_20261206 import *
h=json.loads((T/'tl-data4-completed-host-12-published-batches-20261206.json').read_bytes());assert h['complete']
objects={}
for batch in h['batches']:
 for row in batch['result']['source_objects']:
  assert row['relative_path']not in objects;objects[row['relative_path']]=row['reference']
assert len(objects)==len(h['source_manifest']['items'])
cfg=dict(objects=objects,source_root=h['source_root'],batch_catalogues=[x['catalogue']for x in h['batches']],output=BASE[17]+'/maintenance/Data4Consolidation-20261206-a1/catalogue-host12-a1')
w=r'''
from pathlib import Path
import json,sys
cfg=CONFIG;B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-c87b40a877f0-20261206';O=Path(cfg['output']);AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner import external_archive as archive
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=reg.reserve('Data4-host12-verified-catalogue-20261206-a1',[dict(path=str(O),access='write'),dict(path=str(AR),access='write'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=64*1024**2))
try:
 cases=[]
 for name,ref in sorted(cfg['objects'].items()):
  if name.startswith('case-')and name.endswith('/payload/result.json'):
   source=json.loads(archive.resolve(ref,AR).read_bytes());prefix=name[:-len('result.json')];files={n[len(prefix):]:r for n,r in cfg['objects'].items()if n.startswith(prefix)}
   assert set(files)=={'result.json','bundle/bundle.json','bundle/primary.tar.xz'}
   index=json.loads(archive.resolve(files['bundle/bundle.json'],AR).read_bytes())
   assert(index['archive_sha256'],index['archive_bytes'])==(files['bundle/primary.tar.xz']['sha256'],files['bundle/primary.tar.xz']['bytes'])
   cases.append(dict(original_source_roots=source['source_roots'],case=name.split('/')[0],package_files=files,expanded_bytes=source['source_expanded_bytes'],files=source['verification']['files'],filesystem_links=source.get('filesystem_links',{}),restore_spec='result.json',scientific_verdict=None))
 producer=json.loads(archive.resolve(cfg['objects']['result.json'],AR).read_bytes())
 assert len(cases)==len(producer['completed'])==724
 catalogue=dict(kind='TimeLearner_Data4_host_results_catalogue',schema_version=1,source_host='12',source_package_root=cfg['source_root'],source_files=cfg['objects'],batch_catalogues=cfg['batch_catalogues'],cases=cases,empty_or_deferred_roots=producer['deferred'],pending_loose_entries=producer['loose_or_link_entries'],all_published_payloads_verified=True,old_git_commits_rewritten=False,original_sources_deleted=False,complete_host_data_consolidation=False)
 write_json_record(O/'catalogue.json',catalogue,output_root=O);ref=archive.store(O/'catalogue.json',AR)
 target=AR/'maintenance/2026-12-06/host-12-closed-result-pack-a1.json'
 with target.open('xb')as f:f.write((O/'catalogue.json').read_bytes())
 assert archive._sha(target)==ref['sha256']
 candidates={}
 for topology in('Classic','Branch'):
  candidates[topology]=[dict(case=c['case'],roots=c['original_source_roots'],expanded_bytes=c['expanded_bytes'],files=c['files'])for c in cases if any(topology.lower()in p.lower()and'native'in p.lower()for p in c['original_source_roots'].values())and 0<c['expanded_bytes']<4*1024**3][:10]
 write_json_record(O/'result.json',dict(catalogue=ref,named_catalogue=str(target),cases=len(cases),raw_bytes=sum(c['expanded_bytes']for c in cases),restore_candidates=candidates,pending_loose_entries=producer['loose_or_link_entries']),output_root=O)
 print(json.dumps(dict(catalogue=ref,cases=len(cases),restore_candidates=candidates)),flush=True)
finally:reg.release(lease['token'],note='Host12 packages fully indexed; empty, loose and excluded source/runtime coverage remains explicit')
'''
x=launch(17,BASE[17]+'/operators/data4-storage-c87b40a877f0-20261206',cfg['output'],'CONFIG='+repr(cfg)+'\n'+w,'Data4-host-results-catalogue',memory=1024**3,wall=3600);save('tl-data4-host12-catalogue-launch-20261206.json',x);print(json.dumps(x))
