from pathlib import Path
import ctypes,datetime,hashlib,json,os,shutil,subprocess,sys,traceback,uuid
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('C:/Projects/TimeLearnerWorker');O=B/'jobs'/q['job_id'];S=B/'source-h1-inhibition-20261203-r2';A=B/'source-generated-catalogue-20261130';old=B/'source-portable-replay-fr1066';packets=C;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository

def load(p):return json.loads(Path(p).read_bytes())
def write(p,v):
 with Path(p).open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
assert file_record(C/'worker.py')['sha256']==q['worker_sha256'] and not O.exists()and not S.exists()
assert shutil.disk_usage(B).free>=32*1024**3+12*1024**3
api,k=_kernel();whole=api.create_job(None,'Local\\TimeLearnerSdkPrepare-'+str(uuid.uuid4()));api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8;limits.basic.processes=128;limits.job_memory=8*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));O.mkdir();h=k.OpenProcess(0x101000,False,os.getpid())
try:write(O/'owner.json',dict(pid=os.getpid(),**api.identity(h)))
finally:k.CloseHandle(h)
logroot=B/'jobs'/(q['job_id']+'-bootstrap');logroot.mkdir();bootstrap_log=(logroot/'bootstrap.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=bootstrap_log;before=_source_snapshot(A,q['actor_commit']);oldbefore=source_closure(old);write(O/'old-SDK-before.json',oldbefore);local=O/'generated-packets';local.mkdir();namespace={};projections={}
try:
 from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import live
 import time
 waiting=time.monotonic()
 for previous in q['predecessor_jobs']:
  prior=B/'jobs'/previous
  while True:
   assert time.monotonic()-waiting<q['maximum_wait_seconds'] and shutil.disk_usage(B).free>=44*1024**3
   if ((prior/'terminal.json').exists()or(prior/'failure.json').exists())and(prior/'owner.json').exists()and not live(api,k,load(prior/'owner.json')):break
   time.sleep(10)
  if 'acceptance'in previous:
   native=prior/'native-gate/process'
   assert not(native/'owned-process.json').exists()or load(native/'result.json')['all_processes_closed']
  else:
   build=B/'jobs/sdk-h1-inhibition-build-20261203'
   if(build/'build-result.json').exists():assert load(build/'build-result.json')['all_processes_closed']
 for rel,revision in q['source_commits'].items():
  write(O/'progress.json.pending',dict(stage='materialize-source',repository=rel,new_scientific_models=False));os.replace(O/'progress.json.pending',O/'progress.json')
  if rel in ('.','Libraries/Nmsdk-PulseLib','Bin'):
   tag={'.':'root','Libraries/Nmsdk-PulseLib':'Pulse','Bin':'Bin'}[rel];projection=load(packets/(tag+'-projection.json'));packetroot=packets
  else:
   tag=rel.replace('/','-');projection=build_projection(old/rel,revision,q['source_prefixes'][rel],local/(tag+'.pack'));projection['pack']['path']=tag+'.pack';packetroot=local
  assert projection['commit']==revision
  write(O/('projection-'+tag+'.json'),projection);target=S if rel=='.'else S/rel
  result=restore_repository(target,projection,packetroot);assert result['commit']==revision
  write(O/('materialization-'+tag+'.json'),result);projections[rel]=dict(commit=revision,pack=projection['pack'],selected_files=projection['selected_files'])
  for name,r in projection['inventory'].items():
   if any(name.startswith(p)if p.endswith('/')else name==p for p in projection['prefixes']):namespace[(name if rel=='.'else rel+'/'+name)]=dict(bytes=r['bytes'],sha256=r['sha256'])
 assert source_closure(old)==oldbefore;write(O/'old-SDK-after.json',oldbefore)
 closure=source_closure(S);assert closure['root']['head']==q['source_commits']['.'];write(O/'source-closure.json',closure)
 physical={}
 for folder,dirs,files in os.walk(S):
  dirs[:]=[n for n in dirs if n!='.git']
  for n in files:
   if n=='.git':continue
   p=Path(folder)/n;assert not p.is_symlink()and not p.is_junction();r=file_record(p);physical[p.relative_to(S).as_posix()]=dict(bytes=r['size'],sha256=r['sha256'])
 assert physical==namespace
 raw=(json.dumps(namespace,indent=2)+'\n').encode();blob=subprocess.run(['git','-C',str(S),'hash-object','-w','--stdin'],input=raw,capture_output=True,timeout=60);assert blob.returncode==0,blob.stderr;namespaceblob=blob.stdout.decode().strip()
 control=B/'requests/sdk-h1-inhibition-build-20261203-r2';assert not control.exists();control.mkdir();(control/'.gitattributes').write_text('* -text\n');(control/'source-namespace.json').write_bytes(raw)
 spec=dict(q['original_build_specification']);profile=S/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026';spec.update(schema_version=3,dependency_layout='worker_private',source_root=str(S),source_commit=q['source_commits']['.'],build_root=str(B/'build-h1-inhibition-20261203-r2'),runtime_root=str(B/'runtime-h1-inhibition-20261203-r2'),output_root=str(B/'jobs/sdk-h1-inhibition-build-20261203-r2'),worker_sha256=file_record(profile/'sdk-build.py')['sha256'],namespace_git_blob=namespaceblob,expected_source_files=len(namespace),additional_cache_definitions=q['additional_cache_definitions'])
 spec['profile_sha256']={n:file_record(profile/n)['sha256']for n in spec['profile_sha256']}
 assert file_record(Path(spec['installed_dependencies'])/'vcpkg/status')['sha256']==spec['installed_status_sha256']
 write(control/'specification.json',spec);write(control/'source-projections.json',projections)
 for args in [['git','init','-q',str(control)],['git','-C',str(control),'add','.'],['git','-C',str(control),'commit','-qm','Declare isolated current TimeLearner Windows14 SDK with exact Git sources and inherited build flags']]:
  z=subprocess.run(args,capture_output=True);assert z.returncode==0,z.stderr
 write(O/'prepared-controls.json',dict(control=str(control),control_commit=subprocess.check_output(['git','-C',str(control),'rev-parse','HEAD'],text=True).strip(),specification=file_record(control/'specification.json'),namespace_git_blob=namespaceblob,expected_source_files=len(namespace),source_commits=q['source_commits'],scientific_worker_admitted=False))
 write(O/'progress.json.pending',dict(stage='owned-native-SDK-build',new_scientific_models=False));os.replace(O/'progress.json.pending',O/'progress.json')
 with (O/'build-stdout.log').open('xb')as out,(O/'build-stderr.log').open('xb')as err:
  z=subprocess.run([sys.executable,'-B','-X','utf8',str(profile/'sdk-build.py'),'--specification',str(control/'specification.json'),'--worker-root',str(B)],stdout=out,stderr=err,timeout=20000,creationflags=0x08000000)
 build=load(B/'jobs/sdk-h1-inhibition-build-20261203-r2/terminal.json');assert z.returncode==0 and build['build_accepted']
 assert source_closure(old)==oldbefore and _source_snapshot(A,q['actor_commit'])==before
 write(O/'terminal.json',dict(execution='completed',build_accepted=True,scientific_worker_admitted=False,scientific_models_executed=False,source_unchanged=True,old_SDK_unchanged=True,source_commits=q['source_commits'],scientific_verdict=None,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_models_executed=False,no_automatic_retry=True));raise
