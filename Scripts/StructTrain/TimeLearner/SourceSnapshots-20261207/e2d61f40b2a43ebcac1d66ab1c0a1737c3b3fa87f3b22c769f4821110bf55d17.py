import pathlib,subprocess,json,os,time,sys,re,traceback
base=pathlib.Path('/home/user/timelearner-refactor');source=base/'source-capacitance-state-normal-b1';build=base/'build-dataset-clock-asan-a1';out=base/'readbacks/s03-dataset-clock-lifecycle-asan-a1';out.mkdir(exist_ok=False);runtime=base/'runtime-s03-dataset-clock-lifecycle-asan-a1';assert not runtime.exists()
root='b9af8990fe56e9b1662ddaceaa8f874e5b3bb143'
def write(n,v):(out/n).write_text(json.dumps(v,indent=2)+'\n')
def ticks(pid):return pathlib.Path('/proc',str(pid),'stat').read_text().rsplit(') ',1)[1].split()[19]
write('owned-supervisor.json',{'pid':os.getpid(),'start_ticks':ticks(os.getpid()),'root':root,'source':str(source),'build':str(build)})
def run(args,name,timeout=300):
 with (out/name).open('xb') as log:r=subprocess.run(list(map(str,args)),stdout=log,stderr=subprocess.STDOUT,timeout=timeout)
 if r.returncode:raise RuntimeError(name+':'+str(r.returncode))
def git(*args):return subprocess.check_output(['git','-C',str(source),*args],text=True).strip()
try:
 # Preserve exact prior build evidence before touching its cache or source.
 prior=base/'readbacks/s03-dataset-clock-lifecycle-publication-normal-b6/publication.json';assert prior.exists()
 # Verify sealed predecessor evidence before any source/build mutation.
 import hashlib,io,tarfile
 commit=json.loads(prior.read_text())['commit'];proof_repo=base/'source-legacy-completed-replay-normal-a1';prefix='Reports/StructTrain/TimeLearner/s03-dataset-clock-lifecycle-normal-b6/'
 def proofread(n):return subprocess.check_output(['git','-C',str(proof_repo),'show',commit+':'+prefix+n])
 bundle=json.loads(proofread('bundle.json'));raw=proofread('primary.tar.gz');assert hashlib.sha256(raw).hexdigest()==bundle['archive_sha256']
 with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
  members=t.getmembers();assert {m.name for m in members}==set(bundle['members'])
  for m in members:assert m.isfile() and hashlib.sha256(t.extractfile(m).read()).hexdigest()==bundle['members'][m.name]
 assert bundle['acceptance_status']=='passed'
 write('prerequisite-verification.json',{'commit':commit,'members_verified':len(members),'acceptance_status':bundle['acceptance_status']})
 ancestors=json.loads(os.environ.pop('TIMELEARNER_OWNED_LAUNCH_ANCESTORS','{}'));pid=os.getpid()
 while pid>1:
  fields=pathlib.Path('/proc',str(pid),'stat').read_text().rsplit(') ',1)[1].split();ancestors[str(pid)]=fields[19];pid=int(fields[1])
 users=[];excluded=[];roots=[source.resolve(),build.resolve()]
 for p in pathlib.Path('/proc').iterdir():
  if not p.name.isdigit() or p.name==str(os.getpid()):continue
  try:
   if p.stat().st_uid!=os.getuid():continue
   paths=[(p/'cwd').resolve(strict=True),(p/'exe').resolve(strict=True)];paths.extend(pathlib.Path(l.split()[-1]) for l in (p/'maps').read_text().splitlines() if '/' in l)
   for fd in (p/'fd').iterdir():
    try:paths.append(fd.resolve(strict=True))
    except FileNotFoundError:pass
   if any(any(q==r or r in q.parents for r in roots) for q in paths):users.append(p.name)
  except (FileNotFoundError,ProcessLookupError):pass
  except PermissionError:
   comm=(p/'comm').read_text().strip();cmd=(p/'cmdline').read_bytes().replace(b'\0',b' ').strip()
   if ((comm=='(sd-pam)' and cmd==b'(sd-pam)') or (comm=='ssh-agent' and (cmd.startswith(b'/usr/bin/ssh-agent ') or cmd==b'ssh-agent -s')) or (comm=='sshd' and p.name in ancestors and ticks(p.name)==ancestors[p.name])):excluded.append({'pid':p.name,'comm':comm});continue
   raise RuntimeError('unknown_same_uid_process_access:'+p.name+':'+comm)
 write('process-guard.json',{'users':users,'excluded_noncomputing':excluded});assert not users,users
 assert not git('status','--porcelain','--untracked-files=no')
 run(['git','-C',source,'fetch','--no-recurse-submodules','https://github.com/aicommunity/Nmsdk.git',root],'fetch.log')
 run(['git','-C',source,'-c','submodule.recurse=false','checkout','--detach',root],'checkout.log')
 for name in ('Libraries/Nmsdk-PulseLib','Bin','Rdk'):
  repo=source/name;actual=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip();wanted=git('rev-parse','HEAD:'+name)
  assert not subprocess.check_output(['git','-C',str(repo),'status','--porcelain','--untracked-files=no'],text=True).strip()
  if actual!=wanted:
   project={'Libraries/Nmsdk-PulseLib':'Nmsdk-PulseLib','Bin':'Nmsdk-Bin','Rdk':'Rdk'}[name]
   run(['git','-C',repo,'fetch','--no-recurse-submodules','https://github.com/aicommunity/'+project+'.git',wanted],'fetch-'+project+'.log')
   assert subprocess.check_output(['git','-C',str(repo),'rev-parse','FETCH_HEAD'],text=True).strip()==wanted
   run(['git','-C',repo,'-c','submodule.recurse=false','checkout','--detach',wanted],'checkout-'+project+'.log')
 assert not build.exists();assert os.statvfs(base).f_bavail*os.statvfs(base).f_frsize>20*1024**3
 os.chdir(source) # Keep the shared immutable source visibly leased for this entire build/run.
 run(['cmake','-S',source,'-B',build,'-DNMSDK_DEPLOY_ROOT='+str(runtime),'-DCMAKE_BUILD_TYPE=RelWithDebInfo','-DCMAKE_CXX_FLAGS_RELWITHDEBINFO=-O1 -g1 -fsanitize=address -fno-omit-frame-pointer','-DCMAKE_EXE_LINKER_FLAGS=-fsanitize=address','-DBUILD_TESTING=ON','-DFETCHCONTENT_SOURCE_DIR_GOOGLETEST='+str(base/'build-capacitance-state-normal-b1/_deps/googletest-src')],'configure.log',600)
 (out/'CMakeCache.before.txt').write_bytes((build/'CMakeCache.txt').read_bytes())
 args=['cmake','--build',str(build),'--target','Test_PulseLib_StorageComponents','NeuroModelerConsole','--parallel','2'];write('build-request.json',{'arguments':args,'wall_seconds':10800});run(args,'build.log',10800)
 (out/'CMakeCache.txt').write_bytes((build/'CMakeCache.txt').read_bytes());write('build-terminal.json',{'execution':'completed','root':root})
 sys.path.insert(0,str(source));from Scripts.StructTrain.TimeLearner.runtime import snapshot
 os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['ASAN_OPTIONS']='detect_leaks=0'
 unit_source=source/'Rdk/Tests/Unit/Engine/UComponent/Test_UComponent_Lifecycle.cpp'
 unit_ids=[a+'/'+b for a,b in re.findall(r'^TEST\(\s*(\w+)\s*,\s*(\w+)\s*\)',unit_source.read_text(),re.M)];assert len(unit_ids)==9
 results={}
 for label,binary,ids,budget in [('native','Test_PulseLib_StorageComponents',None,7200)]:
  write(label+'-runtime.json',snapshot(source,runtime/binary,runtime/'NeuroModelerConsole.ini',build/'CMakeCache.txt'))
  if ids is None:
   spec=json.loads((source/'Scripts/StructTrain/TimeLearner/specs/native-dataset-file-lifecycle-v1.json').read_text());assert len(spec['expected_test_ids'])==2 and spec['cooperative_runtime_capture'] is True
   for name,count in [('native-dataset-clock-extended-v1.json',20),('native-dataset-scheduling-v1.json',3)]:
    extra=json.loads((source/'Scripts/StructTrain/TimeLearner/specs'/name).read_text());assert len(extra['expected_test_ids'])==count;spec['expected_test_ids']+=extra['expected_test_ids']
   assert len(spec['expected_test_ids'])==25 and len(set(spec['expected_test_ids']))==25
   spec['maximum_wall_seconds']=7200
  else:spec={'kind':'timelearner_native_test_gate','schema_version':1,'expected_test_ids':ids,'maximum_wall_seconds':budget,'asan_options':''}
  spec['source_root']=str(source);spec['runtime_manifest']=str(out/(label+'-runtime.json'));write(label+'-specification.json',spec)
  args=['python3','-m','Scripts.StructTrain.TimeLearner','native-gate',str(out/(label+'-specification.json')),'--output',str(out/(label+'-result'))]
  with (out/(label+'-stdout.log')).open('xb') as so,(out/(label+'-stderr.log')).open('xb') as se:
   p=subprocess.Popen(args,cwd=source,stdout=so,stderr=se);write('owned-'+label+'-cli.json',{'pid':p.pid,'start_ticks':ticks(p.pid),'arguments':args});results[label]=p.wait()
 if results=={'native':0}:
  env=dict(os.environ,TIMELEARNER_CAPACITANCE_STATE_EVIDENCE_DIR=str(base/'readbacks/s03-dataset-clock-fixed-normal-b3/native-result/native'),TIMELEARNER_LEARNED_EVIDENCE_DIR=str(base/'readbacks/s03-dataset-clock-fixed-normal-b3/native-result/native'),TIMELEARNER_DATASET_CLOCK_ARTIFACTS=str(out/'native-result'),TIMELEARNER_DATASET_CLOCK_EXTENDED='1',TIMELEARNER_NATIVE_GATE_DIR=str(out/'native-result'))
  args=['python3','-m','unittest','Scripts.StructTrain.TimeLearner.tests.test_capacitance_evidence','Scripts.StructTrain.TimeLearner.tests.test_learned_evidence','Scripts.StructTrain.TimeLearner.tests.test_dataset_clock_reports','Scripts.StructTrain.TimeLearner.tests.test_native_gate','-v'];write('reader-request.json',{'arguments':args,'source':str(source),'artifacts':str(out/'native-result/native')})
  with (out/'readers.log').open('xb') as log:
   p=subprocess.Popen(args,cwd=source,env=env,stdout=log,stderr=subprocess.STDOUT);write('owned-readers-cli.json',{'pid':p.pid,'start_ticks':ticks(p.pid),'arguments':args})
   try:results['readers']=p.wait(timeout=1800)
   except subprocess.TimeoutExpired:
    p.terminate()
    try:p.wait(timeout=30)
    except subprocess.TimeoutExpired:p.kill();p.wait()
    results['readers']='timeout'
 write('terminal.json',{'execution':'completed','returncodes':results,'root':root})
except BaseException as e:
 write('exception.json',{'reason':str(e),'traceback':traceback.format_exc()});raise
