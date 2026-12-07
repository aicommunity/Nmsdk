from tl_data4_ops_20261206 import *
O=BASE[11]+'/maintenance/Data4Consolidation-20261206-a1/elder-first-deferred-link-repair-a1'
w=r'''
from pathlib import Path
import sys,json,threading,traceback,shutil,os
B=Path('/home/user/timelearner-refactor');A=B/'operators/data4-storage-3e06363af0c7-20261206';O=Path(OUTPUT);AR=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.tree_primary_bundle import create
S=B/'maintenance/Data4Consolidation-20261206-a1/elder-result-pack-a3';assert(S/'result.json').is_file()and inspect(S/'contained')['all_processes_closed']
first=json.loads((B/'maintenance/Data4Consolidation-20261206-a1/elder-result-pack-a1/result.json').read_bytes());cases=[c for c in first['deferred']if c['reason']!='tree_bundle_empty_sources'];assert len(cases)==11
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');assert shutil.disk_usage(O).free>=4*1024**3+512*1024**2
lease=reg.reserve('Elder-Data4-eleven-known-link-case-repair-a1',[dict(path=str(O),access='write'),dict(path=str(A),access='read'),dict(path=str(AR),access='read')]+[dict(path=p,access='read')for c in cases for p in c['roots'].values()],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=512*1024**2));stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 os.nice(10);done=[]
 for i,c in enumerate(cases):
  part=O/('case-'+str(i));part.mkdir();r=create(c['roots'],part/'payload',allow_internal_file_aliases=True,preserve_known_links=True,archive_root=AR,maximum_files=250000,maximum_bytes=4*1024**3)
  done.append(dict(case=c['case'],output=str(part/'payload'),result=r));assert sum(p.stat().st_size for p in O.rglob('*')if p.is_file())<=512*1024**2
 write_json_record(O/'result.json',dict(kind='Linux_closed_results_consolidation_preparation',host='11',completed=done,deferred=[],pending=[],loose_or_link_entries=[],original_deferred_record_preserved=True,source_files_deleted=0,Data4_published=False,scientific_verdict=None),output_root=O);print(json.dumps(dict(completed=True,cases=len(done))),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),sources_deleted=0),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Eleven explicit historical CAS/directory-link cases archived; original targets and names retained')
'''
x=launch(11,BASE[11]+'/operators/data4-storage-3e06363af0c7-20261206',O,w.replace('OUTPUT',repr(O)),'Data4-Elder-known-link-case-repair',memory=512*1024**2,wall=7200);save('tl-data4-Elder-known-link-repair-launch-20261206.json',x);print(json.dumps(x))
