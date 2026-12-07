from pathlib import Path
import sys,json,hashlib,os,subprocess,time,threading,traceback
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());sys.dont_write_bytecode=True;sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
import importlib.util
spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.native_runtime_archive',C/'runtime-archive.py');adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
assert file_record(C/'runtime-archive.py')['sha256']==q['adapter_sha256']
export_runtimes=adapter.export_runtimes
spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.git_source_projection',C/'git-projection.py');projection_adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(projection_adapter)
assert file_record(C/'git-projection.py')['sha256']==q['projection_adapter_sha256']
build_projection=projection_adapter.build_projection
from Scripts.StructTrain.TimeLearner.external_archive import _data_root,store,resolve
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
import shutil
B=Path(q['base']);S=Path(q['source']);AR=Path(q['archive']);DATA=Path(q['data']);O=B/'readbacks'/q['job_id'];W=DATA/'workspaces/native-runtime-reuse'/q['job_id'];assert not O.exists()and not W.exists();O.mkdir();W.mkdir(parents=True)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
main=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(q['data_registry']);archive=Reservations.open_existing(q['archive_registry']);leases=[];stop=threading.Event();errors=[];started=time.monotonic()
def write(n,v):return write_json_record(O/n,v,output_root=O)
def guard():
 assert not errors and time.monotonic()-started<1800 and not(C/'cancel.request').exists()
 assert shutil.disk_usage(B).free>=q['minimum_home_free_bytes'] and _allocated_output_bytes(O)<=32*1024**2
 assert shutil.disk_usage(DATA).free>=32*1024**3 and _allocated_output_bytes(W)<=q['maximum_source_projection_bytes']
 for pool,lease in leases:pool.heartbeat(lease['token'],ttl_seconds=1200)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(repr(e));return
try:
 assert file_record(C/'worker.py')['sha256']==q['worker_sha256'];_data_root(DATA);before=_source_snapshot(S,source_closure(S)['root']['head']);actor=_source_snapshot(Path(q['actor']),q['actor_commit'])
 reads=[dict(path=str(p),access='read')for p in(S,C,Path(q['actor']))]
 for value in q['runtime_paths'].values():
  p=Path(value);rt=json.loads(p.read_bytes());reads.append(dict(path=str(p.parent),access='read'))
  for rec in(rt['executable'],rt['app_ini'],rt['compiler'],*rt['resolved_libraries']):reads.append(dict(path=str(Path(rec['path']).resolve().parent),access='read'))
 lease=main.reserve(q['job_id'],coalesce_resource_requests([dict(path=p,access=a)for p,a in sorted({(row['path'],row['access'])for row in reads+[dict(path=str(O),access='write')]})]),ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=32*1024**2));leases.append((main,lease))
 dl=disk.reserve(q['job_id'],[dict(path=str(W),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=q['maximum_source_projection_bytes']));leases.append((disk,dl))
 al=archive.reserve(q['job_id'],[dict(path=str(AR),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=q['maximum_unique_runtime_bytes']+8*1024**2));leases.append((archive,al));write('reservations.json',dict(main=lease,data=dl,archive=al));thread=threading.Thread(target=watch,daemon=True);thread.start();guard()
 exported=export_runtimes(q['runtime_paths'],AR,maximum_unique_bytes=q['maximum_unique_runtime_bytes'],source_roots={key:str(S)for key in q['runtime_paths']});write('runtime-archive.json',exported);ref=store(O/'runtime-archive.json',AR);resolve(ref,AR)
 closure=source_closure(S);projections=[]
 repos=[('compiled',''if key=='root'else key,S/(''if key=='root'else key),row['head'])for key,row in closure.items()]
 original_resources=Path(exported['manifests']['candidate/NeuroModelerConsole']['original']['build_flags']['NMSDK_RESOURCE_ROOT']);resources_revision=exported['manifests']['candidate/NeuroModelerConsole']['resource_source']['git_commit'];repos.append(('resources','Bin',original_resources,resources_revision))
 for role,relative,repo,revision in repos:
  prefixes=[]
  raw=subprocess.check_output(['git','-C',str(repo),'ls-files','-z'],env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'})
  for encoded in raw.split(b'\0'):
   if not encoded:continue
   name=encoded.decode('utf8');p=repo/name
   if p.is_file()and name!='.git':assert not p.is_symlink();prefixes.append(name)
  label=('resources_Bin'if role=='resources'else('root'if not relative else relative.replace('/','_')));pack=W/(label+'.pack');projection=build_projection(repo,revision,prefixes,pack);projection['pack']['path']=pack.name;meta=W/(label+'-projection.json');write_json_record(meta,projection,output_root=W)
  projections.append(dict(role=role,relative_path=relative,commit=revision,projection=file_record(meta),pack=file_record(pack),selected_files=projection['selected_files'],selected_bytes=sum(v['bytes']for n,v in projection['inventory'].items()if n in prefixes)));guard()
 assert _source_snapshot(S,closure['root']['head'])==before and _source_snapshot(Path(q['actor']),q['actor_commit'])==actor
 write('terminal.json',dict(execution='completed',runtime_archive=ref,unique_runtime_bytes=exported['unique_bytes'],source_closure=closure,projections=projections,source_and_actor_unchanged=True,source_SDK_modified=False,new_compilation=False,new_Native_calls=0,relocated_runtime_admitted=False,scientific_verdict=None))
except BaseException as e:write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
finally:
 stop.set()
 if 'thread'in locals():thread.join(timeout=15)
 for pool,lease in reversed(leases):pool.release(lease['token'],note='Current SDK immutable runtime/source export closed; no Native')
