from tl_data4_ops_20261206 import *
O=BASE[12]+'/maintenance/Data4Consolidation-20261206-a1/loose-files-and-root-metadata-a2'
w=r'''
from pathlib import Path
import sys,json,os,sqlite3,stat,threading,traceback
B=Path('/home/user/Nmsdk-experiments');A=B/'operators/data4-storage-9e89d045c98a-20261206';O=Path(OUTPUT);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,restore_native_bundle
from Scripts.StructTrain.TimeLearner.tree_primary_bundle import verify_stream
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');parents=[B,Path('/home/user/timelearner-refactor')];parents=[p for p in parents if p.is_dir()]
lease=reg.reserve('Jump12-Data4-loose-files-and-root-metadata-a2',[dict(path=str(O),access='write'),dict(path=str(A),access='read')]+[dict(path=str(p),access='read')for p in parents],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=2*1024**3));stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 selected={};notes=[];sources={};identities={};staging=O/'sqlite-snapshots';staging.mkdir()
 paths=set()
 for parent in parents:
  for p in parent.iterdir():
   if not p.is_dir() and not any(x in p.name.lower()for x in('axone','arbor')):paths.add(p)
 producer=json.loads((B/'maintenance/Data4Consolidation-20261206-a1/linux-result-pack-a1/result.json').read_bytes())
 for row in producer['loose_or_link_entries']:paths.add(Path(row['path']))
 for p in sorted(paths):
  st=p.lstat()
  if p.name.endswith(('-wal','-shm','-journal')):
   notes.append(dict(original=str(p),action='SQLite auxiliary covered by database backup where present'));continue
  if not stat.S_ISREG(st.st_mode):
   notes.append(dict(original=str(p),action='metadata only, not followed',mode=st.st_mode,link=os.readlink(p)if p.is_symlink()else None));continue
  name='files/'+str(len(sources))+'/'+p.name;source=p
  with p.open('rb')as f:header=f.read(16)
  if header==b'SQLite format 3\x00':
   source=staging/(str(len(sources))+'.sqlite3');con=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True);target=sqlite3.connect(source)
   try:con.backup(target);assert target.execute('PRAGMA quick_check').fetchone()==('ok',)
   finally:target.close();con.close()
   kind='transactional_SQLite_backup_not_live_controller_checkpoint'
  else:kind='exact_regular_file';identities[str(p)]=[st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns]
  sources[name]=source;selected[name]=dict(original=str(p),mode=stat.S_IMODE(st.st_mode),representation=kind)
 assert sources and len(sources)<=5000 and sum(p.stat().st_size for p in sources.values())<=512*1024**2
 bundle=create_native_bundle(sources,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);verification=verify_stream(O/'bundle/bundle.json')
 restored=restore_native_bundle(O/'bundle/bundle.json',O/'restored',compatibility='retain-regular-glog-aliases-v1')
 for path,before in identities.items():
  st=Path(path).stat();assert[st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns]==before
 write_json_record(O/'original-paths.json',dict(kind='TimeLearner_explicit_selected_files',schema_version=1,selected=selected,metadata_only=notes,whole_source_roots_archived=False,live_SQLite_checkpoint_claimed=False),output_root=O)
 write_json_record(O/'result.json',dict(kind='TimeLearner_selected_files_package',host='12',bundle='bundle/bundle.json',path_map='original-paths.json',verification=verification,restoration=restored,source_files_deleted=0,all_selected_payloads_verified=True),output_root=O);print(json.dumps(dict(completed=True,selected=len(selected),bytes=bundle['expanded_bytes'])),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc()),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Exact loose files and explicitly transactional SQLite backups verified; originals retained')
'''
x=launch(12,BASE[12]+'/operators/data4-storage-9e89d045c98a-20261206',O,w.replace('OUTPUT',repr(O)),'Data4-Jump12-loose-file-preservation',memory=512*1024**2,wall=3600);save('tl-data4-Jump12-loose-files-a2-launch-20261206.json',x);print(json.dumps(x))
