from pathlib import Path,PureWindowsPath
import os,sys,json,hashlib,ast
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,pack_controls
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');docs=R/'Docs/StructTrain/TimeLearner';proof=json.loads((T/'tl-audit-closed-finite-native-20261202.json').read_bytes())
worker=r'''from pathlib import Path
import os,sys,json,hashlib,datetime,traceback,subprocess,shutil,ctypes
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());O=Path(q['output_root']);O.mkdir(exist_ok=False)
log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store,store_data2,resolve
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
 bundle=create_native_bundle(sources,O/'primary',dictionary_bytes=8*1024**2,deduplicate_content=True)
 archive=Path(q['archive_root']);data2=Path(q['data2_root']);objects={}
 for name in ['bundle.json','primary.tar.xz']:
  p=O/'primary'/name
  if shutil.disk_usage(archive).free>=q['minimum_archive_free_bytes']+p.stat().st_size+2*1024**2:reference=store(p,archive)
  else:reference=store_data2(p,data2)
  restored=resolve(reference,archive,data_root=data2);require(sha(restored)==reference['sha256'] and restored.stat().st_size==reference['bytes'],'published_object_changed')
  objects[name]=reference
 catalogue=dict(kind='timelearner_closed_native_acceptance_primary',schema_version=1,job_id=q['job_id'],source_jobs=q['source_jobs'],objects=objects,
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
'''
ast.parse(worker)
for ip in ['14','8']:
 original=json.loads((T/('tl-finite-native-acceptance-repaired-'+ip+'-20261202-dispatch.json')).read_bytes())['request']
 B=original['worker_root'];job='win'+ip+'-closed-native-acceptance-primary-20261202';D=T/(job+'-controls');assert not D.exists();D.mkdir()
 trees={'native-job':original['output_root'],'native-controls':B+'/controls/'+original['job_id']};closed=[proof[ip]['terminal']['record'],proof[ip]['process']['record']]
 if ip=='14':
  trees.update({'closed-build-audit':B+'/jobs/win14-physical-snapshot-r6-closed-acceptance-20261202-audit','original-build':B+'/jobs/sdk-ps-r6-build-20261202-r2','failed-validation':B+'/jobs/win14-physical-snapshot-r6-closed-acceptance-20261202'})
 q=dict(kind='timelearner_closed_native_acceptance_archive',schema_version=1,job_id=job,worker_root=B,actor=original['actor'],actor_commit=original['actor_commit'],
  output_root=B+'/jobs/'+job,source_jobs=[original['job_id']],source_trees=trees,control_trees={'source':B+'/controls/'+original['job_id']},closed_results=closed,
  maximum_source_bytes=512*1024**2,minimum_archive_free_bytes=8*1024**3,archive_root='//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive',
  data2_root='//10.245.1.15/E/Nmsdk-StructTrainExpData',catalogue_name='Win'+ip+'-closed-native-acceptance-primary-20261202.json',new_Native_calls=0)
 (D/'worker.py').write_text(worker,'utf8');q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest();(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
 p=pack_controls(D,'Declare bounded archival of closed exact native acceptance evidence; preserve sources')
 p.update(job=job,base=B,actor=original['actor'],python=original['python_executable'],worker_sha256=q['worker_sha256'])
 s=r'''from pathlib import Path
import ast,base64,hashlib,json,subprocess
p=PAYLOAD;B=Path(p['base']);C=B/'controls'/p['job'];assert not C.exists();C.mkdir();raw=base64.b64decode(p['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['pack_sha256']
for args,inputbytes in [(['git','init','-q',str(C)],None),(['git','-C',str(C),'index-pack','--stdin'],raw),(['git','-C',str(C),'checkout','-qb','codex/declared-control',p['commit']],None)]:
 r=subprocess.run(args,input=inputbytes,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);assert r.returncode==0,r.stderr[-1500:]
assert hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==p['worker_sha256'];ast.parse((C/'worker.py').read_text('utf8'))
task=dict(kind='timelearner_hidden_python_task',schema_version=1,task_name='TimeLearner-'+p['job'],python_executable=p['python'],worker_script=str(C/'worker.py'),worker_sha256=p['worker_sha256'],working_directory=str(B),controller_user='User',maximum_wall_seconds=3600)
(C/'hidden-task.json').write_text(json.dumps(task,indent=2)+'\n','utf8')
r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(Path(p['actor'])/'Scripts/StructTrain/TimeLearner/workers/windows-common/start-hidden-python-task.ps1'),'-RequestPath',str(C/'hidden-task.json')],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=40)
assert r.returncode==0,r.stderr.decode('utf8',errors='replace')[-1800:]
print(json.dumps(dict(control_commit=p['commit'],request_sha256=hashlib.sha256((C/'request.json').read_bytes()).hexdigest(),task=json.loads(r.stdout))))
'''.replace('PAYLOAD',repr(p));ast.parse(s)
 launch=remote('closed-native-proof-archive-'+ip+'-20261202-dispatch',ip,s,py=original['python_executable']+' -X utf8',timeout=90)
 value=dict(request=q,launch=launch);(T/('tl-closed-native-proof-archive-'+ip+'-20261202-dispatch.json')).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps(dict(host=ip,launch=launch),ensure_ascii=False))
