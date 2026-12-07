from tl_data4_ops_20261206 import *
# Preserve remaining loose/control files and two explicit cross-tree link fixtures.
worker=r'''
from pathlib import Path
import sys,json,os,stat,sqlite3,threading,traceback,shutil,_thread
B=Path(CFG['base']);A=Path(CFG['actor']);O=Path(CFG['output']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,restore_native_bundle
from Scripts.StructTrain.TimeLearner.tree_primary_bundle import verify_stream
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');assert shutil.disk_usage(O).free>=CFG['floor']+CFG['budget']
lease=reg.reserve(CFG['job'],[dict(path=str(O),access='write'),dict(path=str(B),access='read'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=CFG['budget']));stop=threading.Event()
def beat():
 while not stop.wait(10):
  reg.heartbeat(lease['token'],ttl_seconds=1200)
  if shutil.disk_usage(O).free<CFG['floor']+64*1024**2 or sum(p.stat().st_size for p in O.rglob('*')if p.is_file())>CFG['budget']:_thread.interrupt_main();return
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 os.nice(10);sources={};mapping={};links=[];before={};notes=[];snap=O/'SQLite-backups';snap.mkdir()
 def identity(p):
  s=p.lstat();return[s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink,s.st_mode]
 def add_file(p,name,alias=None):
  original=identity(p);actual=p.resolve(strict=True)
  assert actual.is_file()and not any(x in str(actual).lower()for x in('axone','arbor'))
  before[str(p)]=original;source=actual;kind='exact_file'
  if p.name.endswith(('-wal','-shm','-journal')):notes.append(dict(original=str(p),reason='SQLite auxiliary; database captured through backup API'));return
  with actual.open('rb')as f:header=f.read(16)
  if header==b'SQLite format 3\x00':
   source=snap/(str(len(sources))+'.sqlite3');con=sqlite3.connect(actual.as_uri()+'?mode=ro',uri=True);target=sqlite3.connect(source)
   try:con.backup(target);assert target.execute('PRAGMA quick_check').fetchone()==('ok',)
   finally:target.close();con.close()
   kind='transactional_SQLite_backup_not_controller_checkpoint';before.pop(str(p))
  sources[name]=source;mapping[name]=dict(original=str(p),resolved_source=str(actual),mode=stat.S_IMODE(actual.stat().st_mode),representation=kind,original_link_target=alias)
 def visit(p,name,chain):
  assert not any(x in str(p).lower()for x in('axone','arbor'))
  if p.is_symlink():
   target=p.resolve(strict=True);before[str(p)]=identity(p);links.append(dict(original=str(p),target=os.readlink(p),resolved=str(target),directory=target.is_dir(),materialized=True))
   assert target.is_relative_to(B),'external_target_requires_explicit_review'
   if target.is_file():add_file(p,name,os.readlink(p));return
   assert target.is_dir()and str(target)in CFG['directory_alias_targets'];p=target
  if p.is_dir():
   real=str(p.resolve(strict=True));assert real not in chain,'directory_alias_cycle'
   for q in sorted(p.iterdir()):visit(q,name+'/'+q.name,chain|{real})
  elif p.is_file():add_file(p,name)
  else:raise ValueError('special_source_requires_review:'+str(p))
 loose={r['path']:r for r in CFG['loose']}
 for p in B.iterdir():
  if p.is_file()and not p.is_symlink():loose[str(p)]=dict(path=str(p))
 for i,path in enumerate(sorted(loose)):
  p=Path(path);s=p.lstat()
  if stat.S_ISREG(s.st_mode):add_file(p,'loose/'+str(i)+'/'+p.name)
  elif p.is_symlink():links.append(dict(original=str(p),target=os.readlink(p),resolved=str(p.resolve(strict=False)),directory=p.is_dir(),materialized=False))
  else:notes.append(dict(original=str(p),mode=s.st_mode,reason='metadata-only special/control entry'))
 for i,path in enumerate(CFG['extra_trees']):visit(Path(path),'extra/'+str(i),set())
 assert sources and len(sources)<=50000 and sum(p.stat().st_size for p in sources.values())<=4*1024**3
 path_map=dict(kind='TimeLearner_explicit_selected_files',schema_version=1,selected=mapping,filesystem_links=links,metadata_only=notes,extra_trees=CFG['extra_trees'],whole_source_roots_archived=False,live_SQLite_checkpoint_claimed=False)
 write_json_record(O/'original-paths.json',path_map,output_root=O)
 bundle=create_native_bundle(sources,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);verification=verify_stream(O/'bundle/bundle.json')
 for path,old in before.items():assert identity(Path(path))==old,'source_metadata_changed:'+path
 # Stream verification checks all members; restore real file sets on a roomier worker.
 write_json_record(O/'result.json',dict(kind='TimeLearner_selected_files_package',host=CFG['host'],bundle='bundle/bundle.json',path_map='original-paths.json',verification=verification,source_files_deleted=0,all_selected_payloads_verified=True,restoration_pending=True),output_root=O)
 print(json.dumps(dict(completed=True,files=len(sources),bytes=bundle['expanded_bytes'],compressed=bundle['archive_bytes'])),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),sources_deleted=0),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Selected source bytes and explicit alias graph captured without changing inputs')
'''
compile('CFG={}\n'+worker,'selected-file-worker','exec')
review=json.loads((T/'tl-data4-Elder-final-unresolved-and-loose-20261207.json').read_bytes())
for h in(11,4):
 actor=BASE[h]+('/operators/data4-storage-3e06363af0c7-20261206'if h==11 else'/maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206')
 if h==11:loose=review['loose'];extra=[BASE[h]+'/readbacks/'+n for n in('s03-native-trace-recording-reader-normal-a1','s06-configured-analysis-a3')];targets=[BASE[h]+'/readbacks/s04-native-wall-gate-normal-a3/native']
 else:
  z=json.loads((T/'tl-data4-completed-host-coverage-review-20261207.json').read_bytes());loose=[r['record']for r in z['4']['loose']];extra=[];targets=[]
 cfg=dict(host=str(h),base=BASE[h],actor=actor,output=BASE[h]+'/maintenance/Data4Consolidation-20261207-a1/remaining-support-files-a1',job='Data4-final-support-files-'+str(h)+'-20261207-a1',loose=loose,extra_trees=extra,directory_alias_targets=targets,floor=(4 if h==11 else 8)*1024**3,budget=(1024 if h==11 else 2048)*1024**2)
 code='CFG='+repr(cfg)+'\n'+worker;compile(code,'source-support-file-set','exec');x=launch(h,actor,cfg['output'],code,'Data4-final-support-file-preservation',memory=1024**3,wall=7200);save('tl-data4-final-support-files-'+str(h)+'-launch-20261207.json',x);print(h,json.dumps(x),flush=True)
