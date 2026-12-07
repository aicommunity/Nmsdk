from tl_data4_ops_20261206 import *
packages=[]
for h in(11,4):
 x=json.loads((T/('tl-data4-completed-host-'+str(h)+'-final-support-20261207-published-batches-20261206.json')).read_bytes());assert x['complete'];packages.append(dict(host=str(h),publication=x['batches'][0]['catalogue']))
O=BASE[12]+'/maintenance/Data4Consolidation-20261207-a1/final-host-and-support-restoration-a2';cfg=dict(packages=packages,output=O)
w=r'''
from pathlib import Path
import sys,json,time,os,shutil,threading,traceback
B=Path('/home/user/Nmsdk-experiments');A=B/'operators/data4-storage-9e89d045c98a-20261206';O=Path(CFG['output']);AR=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner import external_archive as archive
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.consolidation_catalogue import restore_source
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');assert shutil.disk_usage(O).free>=40*1024**3
lease=reg.reserve('Data4-final-host-and-support-restoration-a1',[dict(path=str(O),access='write'),dict(path=str(A),access='read'),dict(path=str(AR),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=6*1024**3));stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 os.nice(10);os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(AR);os.environ['NMSDK_STRUCTTRAIN_DATA_ROOT']='/nonexistent-data2-for-Data4-acceptance';cases=[];sets=[]
 for h,version,topology in [('4','a1','branch'),('14','a2','classic')]:
  cat=AR/'maintenance/2026-12-06'/('host-'+h+'-closed-result-pack-'+version+'.json');data=json.loads(cat.read_bytes())
  candidates=[c for c in data['cases']if (h=='4' and c['case']=='prefix/case-15')or(h=='14'and 10000<c['expanded_bytes']<128*1024**2 and c['files']>=10 and any('native'in p.lower()and topology in p.lower()for p in c['original_source_roots'].values()))]
  assert candidates,('no_real_native_case',h);c=min(candidates,key=lambda c:c['expanded_bytes']);source=next(iter(c['original_source_roots'].values()));r=restore_source(cat,source,O/('host-'+h),archive_root=AR,case_id=c['case'],maximum_expanded_bytes=256*1024**2)
  assert r['restoration']['archive_members_verified']==c['files'];cases.append(dict(host=h,original=source,result=r));print(json.dumps(dict(host=h,case=c['case'],files=c['files'])),flush=True)
 for selected in CFG['packages']:
  pub=json.loads(archive.resolve(selected['publication'],AR).read_bytes());assert pub['all_destinations_verified'];objects={r['relative_path']:r['reference']for r in pub['source_objects']};P=O/('support-'+selected['host']);P.mkdir()
  names=['result.json','original-paths.json','bundle/bundle.json','bundle/primary.tar.xz'];refs={n:objects[n]for n in names}
  for n,ref in refs.items():archive.materialize(ref,P/n,AR)
  idx=json.loads((P/'bundle/bundle.json').read_bytes());paths=json.loads((P/'original-paths.json').read_bytes());assert set(paths['selected'])==set(idx['members'])
  r=restore_native_bundle(P/'bundle/bundle.json',P/'expanded',compatibility=RETAIN_ALIASES);assert r['archive_members_verified']==len(idx['members'])
  sets.append(dict(host=selected['host'],publication=selected['publication'],package_files=refs,files=len(idx['members']),expanded_bytes=idx['expanded_bytes'],compressed_bytes=idx['archive_bytes'],restoration=r,links=paths['filesystem_links'],all_original_members_verified=True));print(json.dumps(dict(support_host=selected['host'],files=len(idx['members']))),flush=True)
 write_json_record(O/'result.json',dict(kind='TimeLearner_Data4_final_restoration_acceptance',schema_version=1,actual_native_cases=cases,explicit_support_sets=sets,all_selected_payloads_restored=True,Data2_used=False,source_files_deleted=0,new_native_calculations=0,expanded_caches_retained=True,scientific_verdict=None),output_root=O)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),sources_deleted=0),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Restored last two hosts and every selected support member with production readers and absent Data2')
'''
x=launch(12,BASE[12]+'/operators/data4-storage-9e89d045c98a-20261206',O,'CFG='+repr(cfg)+'\n'+w,'Data4-final-host-and-support-restoration',memory=2*1024**3,wall=7200);save('tl-data4-final-host-and-support-restoration-launch-20261207.json',x);print(json.dumps(x))
