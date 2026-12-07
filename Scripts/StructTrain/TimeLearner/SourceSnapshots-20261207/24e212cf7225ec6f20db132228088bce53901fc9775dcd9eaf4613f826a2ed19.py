from pathlib import Path
import os,sys,json,hashlib,datetime,traceback,subprocess,shutil,ctypes
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());O=Path(q['output_root']);O.mkdir(exist_ok=False)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
import importlib.util
policy=C/'external_archive_selected.py'
assert hashlib.sha256(policy.read_bytes()).hexdigest()==q['external_archive_sha256'],'selected_archive_policy_changed'
spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.selected_archive_policy',policy);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
store,store_data2,resolve=module.store,module.store_data2,module.resolve
def write(name,value):return write_json_record(O/name,value,output_root=O)
def load(p):return json.loads(Path(p).read_bytes())
def require(v,r):
 if not v:raise ValueError(r)
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
try:
 require(sha(C/'worker.py')==q['worker_sha256'],'archive_worker_changed')
 write('owner.json',dict(pid=os.getpid(),executable=sys.executable,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
 api,k=_kernel();whole=api.create_job(None,'Local\\TimeLearner-ProofArchive-'+q['job_id']);api.check(whole)
 limits=api.Limits();limits.basic.flags=0x2000|0x200|0x8|0x20;limits.basic.processes=32;limits.basic.priority=0x4000;limits.job_memory=2*1024**3
 api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()))
 before=_source_snapshot(A,q['actor_commit']);sources={};total=0
 for reference in q['closed_results']:
  p=Path(reference['path']);require(file_record(p)==reference,'closed_result_changed')
  d=load(p);require(d.get('all_processes_closed') is True or (d.get('audit_passed') is True and d.get('compiled_tests_executed') is False),'source_not_closed')
 for label,root in q['source_trees'].items():
  root=Path(root);require(root.is_dir(),'source_tree_missing:'+label)
  for directory,children,files in os.walk(root,followlinks=False):
   children[:]=[n for n in children if n!='.git']
   for name in files:
    p=Path(directory)/name;require(not p.is_symlink() and not p.is_junction(),'source_file_alias')
    key=label+'/'+p.relative_to(root).as_posix();require(key not in sources,'source_collision');sources[key]=p;total+=p.stat().st_size
 require(0<total<=q['maximum_source_bytes'],'source_byte_budget')
 for label,root in q['control_trees'].items():
  dest=O/(label+'-controls.bundle');r=subprocess.run(['git','-C',root,'bundle','create',str(dest),'HEAD'],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=60)
  require(r.returncode==0,'control_git_bundle_failed');sources['control-git/'+dest.name]=dest
 for label,record in q['extra_sources'].items():
  p=Path(record['path']);require(file_record(p)==record,'extra_source_changed');sources['source-references/'+label+'.json']=p
 bundle=create_native_bundle(sources,O/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True)
 archive=Path(q['archive_root']);data2=Path(q['data2_root']);objects={}
 for name in ['bundle.json','primary.tar.xz']:
  p=O/'primary'/name
  if shutil.disk_usage(archive).free>=q['minimum_archive_free_bytes']+p.stat().st_size+2*1024**2:reference=store(p,archive)
  else:reference=store_data2(p,data2)
  restored=resolve(reference,archive,data_root=data2);require(sha(restored)==reference['sha256'] and restored.stat().st_size==reference['bytes'],'published_object_changed')
  objects[name]=reference
 catalogue=dict(kind='timelearner_closed_frequency_cold_train_full_primary',schema_version=1,job_id=q['job_id'],source_jobs=q['source_jobs'],objects=objects,
  members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],unique_content_bytes=bundle['unique_content_bytes'],original_sources_retained=True,
  native_models_rerun=False,source_runtime_records_retained=True,runtime_binary_bytes_included=False,source_code_recoverable_from_recorded_Git=True,
  scientific_verdict=None)
 write('catalogue.json',catalogue);catalogue_object=store(O/'catalogue.json',archive)
 destination=archive/'experiments/2026-12-02'/q['catalogue_name'];destination.parent.mkdir(parents=True,exist_ok=True)
 with destination.open('xb') as f:f.write((O/'catalogue.json').read_bytes())
 require(sha(destination)==catalogue_object['sha256'],'named_catalogue_differs')
 require(_source_snapshot(A,q['actor_commit'])==before,'archive_actor_changed')
 write('terminal.json',dict(execution='completed',validity='valid',members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],
  compressed_bytes=(O/'primary/primary.tar.xz').stat().st_size,objects=objects,catalogue_object=catalogue_object,
  catalogue=dict(path=str(destination),sha256=sha(destination),size=destination.stat().st_size),new_Native_calls=0,sources_deleted=False,scientific_verdict=None))
except BaseException as e:
 write('failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),sources_deleted=False,new_Native_calls=0));raise
