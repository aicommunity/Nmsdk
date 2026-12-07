from pathlib import Path
import os,sys,json,subprocess,time,traceback,shutil,hashlib
sys.dont_write_bytecode=True
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log;root=Path(q['source']);cache=Path(q['build_cache'])
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
def run(label,args,timeout,cwd=None):
 before=time.monotonic()
 with(out/(label+'.stdout')).open('xb')as stdout,(out/(label+'.stderr')).open('xb')as stderr:r=subprocess.run(args,cwd=cwd,stdout=stdout,stderr=stderr,timeout=timeout,env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_SSH_COMMAND='ssh -o BatchMode=yes -o ConnectTimeout=10',PYTHONDONTWRITEBYTECODE='1'))
 write(out/(label+'-result.json'),dict(arguments=args,returncode=r.returncode,wall_seconds=time.monotonic()-before));assert r.returncode==0,label
def git(*args):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false','-c','submodule.recurse=false','-C',str(root),*args],stderr=subprocess.PIPE).decode().strip()
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),invocation_id=os.environ.get('INVOCATION_ID')))
 archive=Path(q['archive_prerequisite']);begun=time.monotonic();write(out/'waiting-for-archive.json',dict(archive=str(archive),source_update_started=False))
 while True:
  assert time.monotonic()-begun<7500 and shutil.disk_usage('/').free>=33*1024**3
  assert not(archive/'failure.json').exists(),'prior archive failed; source not updated'
  if(archive/'terminal.json').is_file()and(archive/'owner.json').is_file():
   accepted=load(archive/'terminal.json');identity=load(archive/'owner.json')
   try:alive=Path('/proc/sys/kernel/random/boot_id').read_text().strip()==identity['boot_id']and Path('/proc',str(identity['pid']),'stat').read_text().rsplit(')',1)[1].split()[19]==str(identity['start_ticks'])
   except OSError:alive=False
   if accepted['execution']=='completed'and accepted['validity']=='valid'and not alive:break
  time.sleep(10)
 write(out/'archive-accepted-before-source-update.json',accepted)
 assert shutil.disk_usage('/').free>=41*1024**3
 for unit in ['timelearner-Branch-full-independent-fr441','timelearner-Branch-reader-package-fr446','timelearner-native-matrix-fixtures-fr450']:
  state=subprocess.run(['systemctl','--user','show',unit,'--property=ActiveState','--value'],capture_output=True,text=True).stdout.strip();assert state not in('active','activating','deactivating'),(unit,state)
 assert git('rev-parse','HEAD')=='d809534aa62ec0ce2a783d4d954b0e24e5081b49'and not git('status','--porcelain')
 consumers=[]
 for p in Path('/proc').glob('[0-9]*/cmdline'):
  try:
   text=p.read_bytes().replace(bytes([0]),b' ').decode(errors='replace')
   if str(cache).encode()in text.encode()or '/home/user/Nmsdk/'in text:consumers.append(dict(pid=int(p.parent.name),command=text[:300]))
  except(OSError,ProcessLookupError):pass
 assert not consumers,consumers
 write(out/'source-before-update.json',dict(root=git('rev-parse','HEAD'),status=git('status','--porcelain'),submodules=git('submodule','status','--recursive')))
 run('fetch',['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(root),'fetch','--no-tags','origin','refs/heads/codex/timelearner-lifecycle-fixture-counters-20261127'],120)
 assert git('rev-parse','FETCH_HEAD')==q['root_commit']
 run('checkout',['git','-c','submodule.recurse=false','-C',str(root),'switch','-c','codex/lifecycle-counters-fr493',q['root_commit']],120)
 assert not git('status','--porcelain')
 sys.path.insert(0,str(root))
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 from Scripts.StructTrain.TimeLearner.runtime import snapshot,file_record,applied_loader_environment
 from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
 from Scripts.StructTrain.TimeLearner.gtest_full_names import parse_listing
 from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
 before=_source_snapshot(root,q['root_commit']);write(out/'source-before.json',before)
 for rel in ['Tests/Integration/Libraries/Test_PulseLib_CompositeTraining.cpp','Tests/Integration/Libraries/Test_PulseLib_NativeModelEditor.cpp']:
  assert (root/rel).read_bytes()==subprocess.check_output(['git','-C',str(root),'show','HEAD:'+rel])
 oldcache=load(c/'cache-values.json');oldruntime=Path(oldcache['NMSDK_DEPLOY_ROOT']);assert oldruntime.is_dir()
 oldfiles={p.relative_to(oldruntime).as_posix():file_record(p)for p in oldruntime.rglob('*')if p.is_file()};write(out/'prior-runtime-before.json',oldfiles);shutil.copyfile(cache/'CMakeCache.txt',out/'CMakeCache-before.txt')
 runtime=Path(q['runtime']);assert not runtime.exists();runtime.parent.mkdir(exist_ok=True)
 run('configure',[q['cmake'],'-S',str(root),'-B',str(cache),'-DNMSDK_DEPLOY_ROOT='+str(runtime)],600)
 run('build',[q['cmake'],'--build',str(cache),'--target','Test_PulseLib_StorageComponents','-j4'],7200)
 assert shutil.disk_usage('/').free>=33*1024**3
 manifest=snapshot(root,runtime/'Test_PulseLib_StorageComponents',runtime/'NeuroModelerConsole.ini',cache/'CMakeCache.txt');write(out/'runtime.json',manifest);verify_runtime(manifest)
 with applied_loader_environment(manifest):
  r=subprocess.run([manifest['executable']['path'],'--gtest_list_tests'],cwd=runtime,capture_output=True,timeout=120);assert r.returncode==0,r.stderr.decode();(out/'gtest-list.txt').write_bytes(r.stdout);actual=parse_listing(r.stdout.decode())
 declared=[name for p in q['partitions']for name in p['expected_test_ids']];assert len(declared)==len(set(declared))==432 and set(declared)<=set(actual)
 extra=[name for name in ['NativeLearnedState.ClassicN0','NativeLearnedState.BranchN0','NativeLearnedState.ClassicN1','NativeLearnedState.BranchN1']if name not in declared];assert set(extra)<=set(actual)
 parts=[*q['partitions']]+([dict(name='legacy-negative',expected_test_ids=extra)]if extra else[]);write(out/'selected-inventory.json',dict(original432=declared,additional_negative=extra,compiled_count=len(actual)))
 results=[]
 for part in parts:
  name=part['name'];assert shutil.disk_usage('/').free>=33*1024**3
  template=load(c/(name+'-template.json')if name!='legacy-negative'else c/'recognition-template.json');template.update(runtime_manifest=str(out/'runtime.json'),source_root=str(root),expected_test_ids=part['expected_test_ids'])
  spec=out/(name+'-specification.json');write(spec,template);result=run_native_gate(spec,out/name);write(out/(name+'-result.json'),result);assert result['validity']=='valid',result
  folder=out/'actual-native-loaded-bytes';folder.mkdir(exist_ok=True)
  for record in load(out/name/'process/loaded-files.json'):
   a=file_record(Path(record['path']));assert(a['size'],a['sha256'])==(record['size'],record['sha256']);p=folder/record['sha256']
   if not p.exists():shutil.copyfile(record['path'],p)
   observed=file_record(p);assert(observed['size'],observed['sha256'])==(record['size'],record['sha256'])
  results.append(dict(name=name,result=result));write(out/('progress-'+name+'.json'),dict(completed=True,tests=len(part['expected_test_ids']),assertion_status=result['assertion_status']))
 after=_source_snapshot(root,q['root_commit']);assert before==after;write(out/'source-after.json',after)
 for name,record in oldfiles.items():assert file_record(oldruntime/name)==record
 write(out/'prior-runtime-after.json',oldfiles);write(out/'terminal.json',dict(execution='completed',root_commit=q['root_commit'],native_tests=sum(len(p['expected_test_ids'])for p in parts),all_assertions_passed=all(p['result']['assertion_status']=='passed'for p in results),results=results,prior_matrix436_430_pass_6_fail_retained=True,existing_runtime_not_modified=True,new_runtime=str(runtime),scientific_training_not_repeated=True,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
