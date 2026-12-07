from tl_data4_ops_20261206 import *
x=json.loads((T/'tl-data4-large-duplicate-candidates-20261206.json').read_bytes())
prefix='TLAgent-offload/dynamics-logs-20261022/'
groups=[[r['path'][len(prefix):]for r in g['files']]for g in x['groups']if g['samples_equal']]
assert len(groups)==4 and not x['observed_open_descriptors']
cfg=dict(groups=groups,discovery=x,base=BASE[17],output=BASE[17]+'/maintenance/Data4Consolidation-20261206-a1/large-frozen-groups-a1')
w=r'''
from pathlib import Path
import sys,os,json,time,threading,traceback
cfg=CONFIG;B=Path(cfg['base']);O=Path(cfg['output']);A=B/'operators/data4-storage-993df2e6dc0e-20261206';R=Path('/media/user/Data/TLAgent-offload/dynamics-logs-20261022')
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.immutable_data_dedup import share_closed_group
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
reg=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=reg.reserve('M40-frozen-historical-dynamics-groups-20261206-a1',[dict(path=str(O),access='write'),dict(path=str(R),access='write'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=64*1024**2))
stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 os.nice(10);J=R/'_maintenance-dedup-20261206-a1';J.mkdir();results=[];negative=[]
 evidence=dict(kind='explicit_historical_offload_closed_scope',archive_tree=str(R),offload_date='2026-10-22',new_native_processes=0,source_scope_not_used_for_current_runtime=True,discovery=cfg['discovery'],same_sample_hash_is_not_complete_equality_proof=True)
 write_json_record(O/'plan.json',dict(groups=cfg['groups'],closure_evidence=evidence,sources_to_delete=0,original_names_to_preserve=True),output_root=O)
 for i,names in enumerate(cfg['groups']):
  try:
   z=share_closed_group(R,names,reg,lease['token'],J/('group-'+str(i)+'.jsonl'),closure_evidence=evidence)
   results.append(z);write_json_record(O/('group-'+str(i)+'-result.json'),z,output_root=O)
  except ValueError as e:
   if str(e)!='dedup_bytes_differ':raise
   z=dict(group=i,reason=str(e),copies_removed=0);negative.append(z);write_json_record(O/('group-'+str(i)+'-negative.json'),z,output_root=O)
 write_json_record(O/'result.json',dict(kind='Data4_frozen_historical_groups_deduplicated',groups_completed=results,nonidentical_groups=negative,allocated_bytes_reclaimed=sum(z['allocated_bytes_reclaimed']for z in results),all_original_names_preserved=True,source_content_bytes_unchanged=True),output_root=O)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),journal_directory=str(R/'_maintenance-dedup-20261206-a1')),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Frozen historical group checks finished or failure journal retained; every scientific filename preserved')
'''
code='CONFIG='+repr(cfg)+'\n'+w
z=launch(17,BASE[17]+'/operators/data4-storage-993df2e6dc0e-20261206',cfg['output'],code,'Data4-frozen-historical-dedup',memory=1024**3,wall=86400)
save('tl-data4-large-frozen-group-dedup-launch-20261206.json',z);print(json.dumps(z))
