from pathlib import Path
import os,sys,json,subprocess,threading,time,shutil,_thread,traceback
B=Path(CFG['base']);A=Path(CFG['actor']);O=Path(CFG['output']);sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError
from Scripts.StructTrain.TimeLearner.tree_primary_bundle import create
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
reg=Reservations.open_existing(B/'resource-reservations.sqlite3')
cases=[];deferred=[];seen=set()
def add(path):
 p=Path(path)
 if not p.is_dir()or p.is_symlink()or any(w in str(p).lower()for w in ('axone','arbor')):return
 if p in seen:return
 seen.add(p);cases.append(dict(name=p.name,roots={'case':str(p)}))
def children(path):
 p=Path(path)
 if not p.is_dir():return
 for d in sorted(p.iterdir()):
  if d.is_dir()and not d.is_symlink():add(d)
  else:deferred.append(dict(path=str(d),reason='loose_or_link_entry_requires_separate_record'))
for path in CFG['result_parents']:children(path)
skip=('source','runtime','build','sdk','framework','dependencies','dep-','resource','plot-','downloads','operators','maintenance','locks','worker','data4-')
for p in sorted(B.iterdir()):
 if p.is_dir()and p.name not in ('readbacks','requests','jobs','controls','reports','completed') and not p.name.lower().startswith(skip):add(p)
for n in ('requests','jobs','controls','reports','completed'):children(B/n)
for p in CFG['whole_trees']:add(p)
write_json_record(O/'plan.json',dict(kind='Linux_closed_results_consolidation_plan',host=CFG['host'],cases=cases,loose_or_link_entries=deferred,source_files_to_delete=0,maximum_local_outputs_bytes=CFG['output_budget'],minimum_free_bytes=CFG['floor']),output_root=O)
done=[];unresolved=[];started=time.time();disk_error=[]
os.nice(10)
def check_no_native():
 for p in Path('/proc').glob('[0-9]*'):
  try:
   if p.stat().st_uid==os.getuid() and (p/'comm').read_text().strip().startswith(('NeuroModeler','Test_PulseLib_')):
    raise RuntimeError('native_source_owner_requires_separate_review:'+p.name)
  except (FileNotFoundError,PermissionError,ProcessLookupError):pass
try:
 for i,case in enumerate(cases):
  check_no_native()
  if shutil.disk_usage(O).free<CFG['floor']+2*1024**3:raise RuntimeError('minimum_free_before_new_case')
  if sum(p.stat().st_size for p in O.rglob('*')if p.is_file())>CFG['output_budget']-512*1024**2:raise RuntimeError('owned_output_budget_before_new_case')
  part=O/('case-'+str(i));part.mkdir()
  resources=[dict(path=str(O),access='write'),dict(path=str(A),access='read')]+[dict(path=p,access='read')for p in case['roots'].values()]
  lease=reg.reserve('Data4-Linux-pack-'+CFG['host']+'-20261206-a1-case-'+str(i),resources,ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=CFG['output_budget']))
  stop=threading.Event()
  def beat():
   while not stop.wait(2):
    try:
     reg.heartbeat(lease['token'],ttl_seconds=1200)
     total=sum(p.stat().st_size for p in O.rglob('*')if p.is_file())
     if total>CFG['output_budget']or shutil.disk_usage(O).free<CFG['floor']+1024**3:
      disk_error.append('disk_budget_or_free_floor');_thread.interrupt_main();return
    except Exception as e:disk_error.append(repr(e));_thread.interrupt_main();return
  t=threading.Thread(target=beat,daemon=True);t.start()
  try:
   result=create(case['roots'],part/'payload',allow_internal_file_aliases=True,maximum_files=250000,maximum_bytes=256*1024**3)
   done.append(dict(case=case['name'],output=str(part/'payload'),result=result))
  except ValueError as e:
   if any(s in str(e)for s in ('explicit_migration','external_or_directory_link','tree_bundle_empty_sources')):
    row=dict(case=case['name'],reason=str(e),roots=case['roots']);unresolved.append(row);write_json_record(part/'deferred.json',row,output_root=part)
   else:raise
  finally:
   stop.set();t.join(15);reg.release(lease['token'],note='Closed result case archived or explicitly deferred; all source paths and bytes untouched')
  progress=dict(kind='Linux_closed_results_consolidation_progress',host=CFG['host'],cases_completed=len(done),cases_deferred=len(unresolved),cases_total=len(cases),source_bytes=sum(r['result']['source_expanded_bytes']for r in done),compressed_bytes=sum(r['result']['verification']['archive_bytes']for r in done),source_files_deleted=0,Data4_published=False)
  p=O/'progress.pending';p.write_text(json.dumps(progress));p.replace(O/'progress.json')
 write_json_record(O/'result.json',dict(kind='Linux_closed_results_consolidation_preparation',host=CFG['host'],completed=done,deferred=unresolved,loose_or_link_entries=deferred,source_files_deleted=0,Data4_published=False,scientific_verdict=None),output_root=O)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),disk_errors=disk_error,source_files_deleted=0,completed_cases=len(done),deferred_cases=len(unresolved)),output_root=O)
 raise
