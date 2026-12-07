from tl_data4_ops_20261206 import *
O=BASE[4]+'/maintenance/Data4Consolidation-20261206-a1/linux-result-pack-a1-sealed-prefix'
w=r'''
from pathlib import Path
import sys,json,os,traceback
B=Path('/home/user/Nmsdk-experiments');A=B/'maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206';O=Path(OUTPUT);S=B/'maintenance/Data4Consolidation-20261206-a1/linux-result-pack-a1';sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
assert inspect(S/'contained')['all_processes_closed'];failure=json.loads((S/'failure.json').read_bytes());assert failure['error']=="ValueError('tree_bundle_source_namespace_or_metadata_changed')"
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=reg.reserve('Linux4-Data4-seal-verified-prefix-after-source-change-a1',[dict(path=str(O),access='write'),dict(path=str(S),access='write'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=64*1024**2))
try:
 plan=json.loads((S/'plan.json').read_bytes());progress=json.loads((S/'progress.json').read_bytes());count=progress['cases_completed']+progress['cases_deferred'];assert count==263 and failure['completed_cases']==262;done=[];deferred=[]
 for i in range(count):
  old=S/('case-'+str(i));part=O/old.name;part.mkdir();meta=old/'payload/result.json'
  if meta.is_file():
   r=json.loads(meta.read_bytes());assert r['source_namespace_unchanged']and r['verification']['all_original_bytes_verified']and r['source_roots']==plan['cases'][i]['roots']
   for name in('result.json','bundle/bundle.json','bundle/primary.tar.xz'):
    p=old/'payload'/name;target=part/'payload'/name;target.parent.mkdir(parents=True,exist_ok=True);st=p.lstat();assert p.is_file()and not p.is_symlink()and st.st_dev==O.stat().st_dev;os.link(p,target,follow_symlinks=False);assert target.stat().st_ino==st.st_ino
   done.append(dict(case=plan['cases'][i]['name'],output=str(part/'payload'),result=r))
  else:
   data=json.loads((old/'deferred.json').read_bytes());write_json_record(part/'deferred.json',data,output_root=part);deferred.append(data)
 assert len(done)==262 and len(deferred)==1
 write_json_record(O/'original-producer-failure.json',failure,output_root=O);write_json_record(O/'original-plan.json',plan,output_root=O)
 result=dict(kind='Linux_closed_results_consolidation_preparation',host='4',completed=done,deferred=deferred,pending=plan['cases'][count:],case_start_index=0,loose_or_link_entries=plan['loose_or_link_entries'],original_attempt=str(S),original_failure_retained=True,unverified_case_not_published=plan['cases'][count],source_files_deleted=0,Data4_published=False,scientific_verdict=None)
 write_json_record(O/'result.json',result,output_root=O);print(json.dumps(dict(completed_prefix=True,cases=262,pending=len(result['pending']))),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),sources_deleted=0),output_root=O);raise
finally:reg.release(lease['token'],note='Only verified completed case outputs linked into a separately labelled closed prefix; changed case excluded; original input/failure retained')
'''
x=launch(4,BASE[4]+'/maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206',O,w.replace('OUTPUT',repr(O)),'Data4-seal-Linux4-verified-prefix',memory=512*1024**2,wall=1200);save('tl-data4-Linux4-closed-prefix-seal-launch-20261206.json',x);print(json.dumps(x))
