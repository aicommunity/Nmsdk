from pathlib import Path
import os,sys,json,subprocess,hashlib,tarfile,threading,traceback,unittest,shutil,time
base=Path('/home/user/timelearner-refactor');label='managed-native-calibration-changed-rollback-normal-a1';out=base/('readbacks/s10-'+label);out.mkdir(exist_ok=False);source=base/'source-managed-calibration-changed-rollback-a1';bootstrap=base/'source-closed-worker-recovery-a3';root='c411920ed7cce979a1d90be3f4e9e5cdd3c9145a';container=Path(str(out)+'-container')
runtime_path=base/'readbacks/s03-native-probe-phases-cold-normal-a1/runtime.json';templates=base/'readbacks/s10-managed-native-pipeline-normal-a3/actual-controls';stop=threading.Event();thread=None;errors=[];passed=False;token=None
capacity={'slots':1,'memory_bytes':24*1024**3,'disk_bytes':14*1024**3}
def write(name,value):(out/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
write('owned-supervisor.json',{'pid':os.getpid(),'start_ticks':Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],'source':str(source),'root':root,'contained_supervisor':str(container)});(out/'producer.py').write_bytes(Path(__file__).read_bytes())
try:
 sys.path.insert(0,str(bootstrap))
 from Scripts.StructTrain.TimeLearner.contained_process import inspect as inspect_contained
 predecessor=base/'readbacks/s06-shared-lifecycle-candidate-normal-a1-container';started=time.monotonic()
 while True:
  state=inspect_contained(predecessor)
  if state['all_processes_closed']:
   assert (predecessor/'recovery-event.json').is_file(), 'candidate operational lease not recovered'
   write('queue-prerequisite.json',{'closure':state,'recovery':json.loads((predecessor/'recovery-event.json').read_text()),'candidate_success_not_required_for_this_independent_runtime':True});break
  assert time.monotonic()-started<64800, 'preceding worker wait budget exhausted'
  write('queue.json',{'reason':'wait_for_exact_shared_lifecycle_candidate_group_closure_and_lease_release','waited_seconds':time.monotonic()-started,'native_models_started':False})
  time.sleep(15)
 memory=int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024;assert memory>=8*1024**3 and shutil.disk_usage(base).free>=2*1024**3
 runtime=json.loads(runtime_path.read_text());assert runtime['source_closure']['root']['head']=='f679d0410dd00a36995f9d32cc03812438819bb7'
 assert json.loads((templates.parent/'terminal.json').read_text())['tests_passed'] and json.loads((base/'readbacks/s10-managed-native-pipeline-normal-a3-container/closure.json').read_text())['all_processes_closed']
 write('resource-preflight.json',{'memory_available_bytes':memory,'disk_free_bytes':shutil.disk_usage(base).free,'controller_cap_bytes':512*1024**2,'native_process_cap_bytes':4*1024**3,'cold_training_expected':False,'same_matrix_frozen':True,'runtime_immutable':True,'compilation_disabled':True})
 sys.path.insert(0,str(bootstrap))
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
 registry=Reservations(base/'resource-reservations.sqlite3',capacity=capacity)
 positive_templates=base/'readbacks/s10-managed-native-pipeline-normal-a3-container'
 paths=[source,bootstrap,templates,positive_templates,runtime_path.parent,Path(runtime['executable']['path']).parent,Path(runtime['build_flags']['NMSDK_RESOURCE_ROOT'])]
 reserved=registry.reserve('s10-'+label,[{'path':str(out),'access':'write'}]+[{'path':str(v),'access':'read'} for v in paths],demands={'slots':1,'memory_bytes':4*1024**3+512*1024**2,'disk_bytes':512*1024**2},ttl_seconds=120);token=reserved['token'];write('reservation.json',reserved)
 def heartbeat():
  while not stop.wait(20):
   try:registry.heartbeat(token,ttl_seconds=120);registry.validate_paths(token)
   except BaseException as e:errors.append(str(e));return
 thread=threading.Thread(target=heartbeat,daemon=True);thread.start()
 assert subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()==root and not subprocess.check_output(['git','-C',str(source),'status','--porcelain','--untracked-files=no']).strip()
 for name in list(sys.modules):
  if name=='Scripts' or name.startswith('Scripts.'):del sys.modules[name]
 sys.path.insert(0,str(source));os.chdir(source)
 from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
 verify_runtime(runtime);(out/'native-runtime.json').write_bytes(runtime_path.read_bytes())
 for key in ['LD_LIBRARY_PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']:
  if key in runtime['loader_environment']:os.environ[key]=runtime['loader_environment'][key]
  else:os.environ.pop(key,None)
 os.environ.pop('ASAN_OPTIONS',None)
 write('declaration.json',{'runtime':str(out/'native-runtime.json'),'source':str(templates),'controller':str(container),'output':str(out/'actual-controls')});os.environ['TIMELEARNER_MANAGED_NATIVE_CALIBRATION']=str(out/'declaration.json')
 suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_managed_native_calibration');assert suite.countTestCases()==4
 with (out/'tests.log').open('w') as log:result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
 write('tests.json',{'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),'expected':4});assert result.testsRun==4 and result.wasSuccessful() and not result.skipped and not errors;passed=True
except BaseException as e:write('exception.json',{'reason':str(e),'traceback':traceback.format_exc()})
finally:
 try:
  write('terminal.json',{'tests_passed':passed,'actual_managed_native_phases':16 if passed else None,'owned_posttune_and_m40_pending':True,'independent_partition_verified':False,'scientific_verdict':None,'whole_plan_complete':False})
  write('source-hashes.json',{p.relative_to(source).as_posix():sha(p) for p in (source/'Scripts/StructTrain/TimeLearner').rglob('*.py') if '__pycache__' not in p.parts})
  files={p.relative_to(out).as_posix():{'bytes':p.stat().st_size,'sha256':sha(p)} for p in out.rglob('*') if p.is_file() and not p.is_symlink()}
  with tarfile.open(out/'primary.tar.xz','w:xz',preset=3) as archive:
   for name,v in files.items():
    entry=tarfile.TarInfo(name);entry.size=v['bytes']
    with (out/name).open('rb') as f:archive.addfile(entry,f)
  write('bundle.json',{'kind':'managed_actual_calibration_checks','source_commit':root,'passed':passed,'members':files,'archive_bytes':(out/'primary.tar.xz').stat().st_size,'archive_sha256':sha(out/'primary.tar.xz'),'scientific_verdict':None})
 finally:
  stop.set()
  if thread:thread.join(timeout=30)
 print('CLOSED',passed,flush=True)
