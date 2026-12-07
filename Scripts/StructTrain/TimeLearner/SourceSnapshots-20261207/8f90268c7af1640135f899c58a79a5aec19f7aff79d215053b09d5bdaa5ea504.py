from pathlib import Path
import os,sys,subprocess,json,hashlib,traceback,re,ctypes as C,msvcrt
from ctypes import wintypes as W
sys.dont_write_bytecode=True;sys.stdout.reconfigure(encoding='utf-8')
BASE=Path('C:/Projects/TimeLearnerWorker');JOB='windows-domain-fixture-identity-a2'
ROOT='818dd80aa9c0a311ab3fae314449600f7edbc29f';PULSE='3accbed3c5d6ac2eaff98970227485a9d899835c'
OLD=BASE/'source-4b4f32262-a4';SOURCE=BASE/'source-fixture-identity-windows-a2'
BUILD=BASE/'build-fixture-identity-windows-a2';RUNTIME=BASE/'runtime-fixture-identity-windows-a2';OUT=BASE/'jobs'/JOB
DONORS={'root':BASE/'source-fixture-identity-root-win-a1','Libraries/Nmsdk-PulseLib':BASE/'source-fixture-identity-pulse-win-a1','Rdk':BASE/'source-fixture-identity-rdk-win-a1','Bin':BASE/'source-fixture-identity-bin-win-a1'}
EXPECTED={'Bin':'3b9ca28d8a86c1ab30af50614855288c1f66d05a','Libraries/Nmsdk-MotionControlLib':'85e4494e8596b0998feebff7da2f8d421a6df66f','Libraries/Nmsdk-PulseLib':PULSE,'Libraries/Rdk-BasicLib':'2927cad5a7456b301217b7abb228f12c9a359ea9','Libraries/Rdk-CvBasicLib':'c471297811367abd348c6258bdaeaf8e1a40c7bd','Libraries/Rdk-HardwareLib':'de40b008e990105856726e01230dde19f42a90a9','Rdk':'d6c9df759a3ee20ad42fa0a83841f19385fba60a'}
os.environ['GIT_NO_LAZY_FETCH']='1';OUT.mkdir(exist_ok=False)
def write(n,v):(OUT/n).write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def git(p,*args):return subprocess.check_output(['git','-C',str(p),*args],creationflags=0x08000000).decode().strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inventory(folder):return {p.relative_to(folder).as_posix():{'bytes':p.stat().st_size,'sha256':sha(p)} for p in folder.rglob('*') if p.is_file()}
def materialize(donor,destination,expected,patterns):
 assert donor.exists() and not destination.exists(),(donor,destination)
 assert git(donor,'rev-parse','HEAD')==expected and not git(donor,'status','--porcelain','--untracked-files=no')
 donor_git=Path(git(donor,'rev-parse','--absolute-git-dir'))
 assert not (donor_git/'objects/info/alternates').exists()
 packs=sorted((donor_git/'objects/pack').glob('*.pack'));assert packs,('donor_has_no_native_packs',donor)
 subprocess.run(['git','init','--quiet',str(destination)],check=True,creationflags=0x08000000)
 git(destination,'config','core.autocrlf','false')
 records=[]
 for pack in packs:
  records.append({'path':str(pack),'bytes':pack.stat().st_size,'sha256':sha(pack)})
  with pack.open('rb') as stream:subprocess.run(['git','-C',str(destination),'index-pack','--stdin','--promisor'],stdin=stream,stdout=subprocess.PIPE,check=True,creationflags=0x08000000)
 assert git(destination,'rev-parse',expected+'^{commit}')==expected
 # Every source is a pinned materialized snapshot: never traverse omitted history.
 (destination/'.git/shallow').write_text(expected+'\n',encoding='ascii')
 git(destination,'config','core.repositoryformatversion','1');git(destination,'config','extensions.partialClone','origin');git(destination,'config','remote.origin.promisor','true')
 git(destination,'sparse-checkout','init','--no-cone');git(destination,'sparse-checkout','set','--no-cone',*patterns)
 git(destination,'-c','submodule.recurse=false','checkout','--detach',expected)
 assert git(destination,'rev-parse','HEAD')==expected and not git(destination,'status','--porcelain','--untracked-files=no')
 assert not (destination/'.git/objects/info/alternates').exists()
 write('import-'+('root' if destination==SOURCE else destination.relative_to(SOURCE).as_posix().replace('/','_'))+'.json',{'donor':str(donor),'destination':str(destination),'commit':expected,'packs':records,'sparse_patterns':patterns,'git_no_lazy_fetch':True})

passed=False;built=False;gates=[];frozen={};closure=None
(OUT/'producer.txt').write_bytes(Path(__file__).read_bytes())
write('scope.json',{'diagnostic_only':True,'full_provider_ab':False,'scientific_worker_admitted':False,'train_or_classification':False,'whole_plan_complete':False,'build_policy':'fresh source/build/runtime; no cache-a4 mutation; native pack import before sparse checkout'})
try:
 for path in [SOURCE,BUILD,RUNTIME]:assert not path.exists(),str(path)
 import shutil
 assert shutil.disk_usage(BASE).free>=100*1024**3,'less_than_100GiB_free_before_fresh_build'
 assert git(OLD,'rev-parse','HEAD')=='8314e98f7dbd93441d81de32e7c7174f0fafac24'
 assert git(OLD/'Libraries/Nmsdk-PulseLib','rev-parse','HEAD')=='9e0640964945ad5903a4fff1c5091ebf71a69810'
 assert not git(OLD,'status','--porcelain','--untracked-files=no')
 # Existing accepted production backend is loaded solely for prior Job closure.
 PRIOR=BASE/'source-windows-module-diagnostics-a2'
 assert git(PRIOR,'rev-parse','HEAD')=='289c3bc44159f08b12e3972e7adae9d934c8fa22'
 sys.path.insert(0,str(PRIOR))
 from Scripts.StructTrain.TimeLearner.windows_process import _Windows
 api=_Windows();kernel=C.WinDLL('kernel32',use_last_error=True);openjob=kernel.OpenJobObjectW;openjob.argtypes=(W.DWORD,W.BOOL,W.LPCWSTR);openjob.restype=W.HANDLE
 prior_terminal=json.loads((BASE/'jobs/windows-module-diagnostics-a3/terminal.json').read_text());assert prior_terminal['passed'] is True
 closures=[];seen=set()
 for path in (BASE/'jobs').rglob('result.json'):
  record=json.loads(path.read_text(encoding='utf-8-sig'))
  if record.get('kind')!='timelearner_windows_process_result' or not record.get('job_name'):continue
  name=record['job_name']
  if name in seen:continue
  seen.add(name);handle=openjob(4,False,name)
  if handle:
   try:assert api.pids(handle)==[],('old_job_active',name);state='empty'
   finally:api.close(handle)
  else:assert C.get_last_error()==2;state='absent'
  assert record['all_processes_closed'] is True
  closures.append({'job_name':name,'record':str(path),'kernel_state':state})
 assert closures;write('prior-owned-closures.json',closures)
 # This one-byte production lock is a preflight; each execute acquires it again.
 lockpath=BASE/'locks/worker.lock';lockpath.parent.mkdir(exist_ok=True);lock=lockpath.open('a+b')
 try:
  lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1);lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
 finally:lock.close()
 for name in ['runtime-a6','runtime-windows-assigned-sdk-a1']:
  assert (BASE/name).is_dir();frozen[name]=inventory(BASE/name);write(name+'-before.json',frozen[name])
 # Require root Git links, never infer source versions from directory names.
 for path,expected in EXPECTED.items():
  line=git(DONORS['root'],'ls-tree',ROOT,'--',path).split();assert line[:2]==['160000','commit'] and line[2]==expected
 rootpatterns=['/*','!/Docs/','!/Reports/']
 materialize(DONORS['root'],SOURCE,ROOT,rootpatterns)
 for path,expected in EXPECTED.items():
  donor=DONORS.get(path,OLD/path)
  if path not in DONORS:
   assert git(donor,'rev-parse','HEAD')==expected and not git(donor,'status','--porcelain','--untracked-files=no')
  patterns=['/*','!/Docs/','!/Reports/'] if path!='Bin' else ['/*','!/Docs/','!/Configs/','!/Platform/','!/Help/','!/Reports/']
  destination=SOURCE/path
  # Root checkout may create an empty gitlink directory, never remove contents.
  if destination.exists():assert destination.is_dir() and not any(destination.iterdir());destination.rmdir()
  materialize(donor,destination,expected,patterns)
 # Unload the older Python backend before using pinned production source.
 for name in list(sys.modules):
  if name=='Scripts' or name.startswith('Scripts.'):del sys.modules[name]
 sys.path.remove(str(PRIOR));sys.path.insert(0,str(SOURCE))
 from Scripts.StructTrain.TimeLearner.windows_process import execute
 from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
 from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
 closure=source_closure(SOURCE);assert closure['root']=={'head':ROOT,'status':''}
 for path,expected in EXPECTED.items():assert closure[path]['head']==closure[path]['recorded_gitlink']==expected and closure[path]['status']==''
 write('source-closure.json',closure)
 assert (SOURCE/'Libraries/Libraries.cpp').is_file() and (SOURCE/'Libraries/Libraries.h').is_file(), 'missing_root_libraries_translation_unit'
 # Exact TEST declarations are checked before compilation, independently of filters.
 text=(SOURCE/'Tests/Integration/Libraries/Test_PulseLib_NativeExecution.cpp').read_text(encoding='utf-8-sig')
 tests={a+'/'+n for a,n in re.findall(r'^TEST\(\s*(\w+)\s*,\s*(\w+)\s*\)',text,re.M)}
 codec=sorted(t for t in tests if t.startswith(('NativeResponseDomainCapture/','NativeResponseDomainCodec/')));assert len(codec)==10
 definitions=[('capture_codec10',codec,300)]+[(t+str(f),['NativeResponseDomainBridge/'+t+str(f)],1200) for t in ['Classic','Branch'] for f in [2000,20000]]+[(t+'N6dimensions',['NativeLearnerDimensions/'+t+'SixInputs2000'],1200) for t in ['Classic','Branch']]+[(t+'N6burst',['NativeBurstAssignment/'+t+'Six2000'],1200) for t in ['Classic','Branch']]
 ids=[i for _,group,_ in definitions for i in group];assert len(ids)==len(set(ids))==18 and set(ids)<=tests
 write('expected-inventory.json',{'expected_test_ids':ids,'count':18})
 sourcefiles=['Tests/Integration/Libraries/CMakeLists.txt','Tests/Integration/Libraries/Test_PulseLib_NativeExecution.cpp','Tests/Integration/Support/ConsoleLikeInit.cpp']
 sourcefiles+=['Libraries/Nmsdk-PulseLib/Core/TimeLearner/'+n for n in ['NativeResponseDomainCapture.h','ResponseDomainEvidenceJson.h','ResponseDomainEvidenceJson.cpp','ProbeEvidenceJson.h','ProbeEvidenceJson.cpp','NativeProbe.h','NativeProbe.cpp','ProbeObservation.h','ProbeObservation.cpp','MeasuredResponse.h','MeasuredResponse.cpp','ResponseDomainAssociation.h','ResponseDomainAssociation.cpp','NumericChecks.h']]
 write('fixture-source-hashes.json',{p:sha(SOURCE/p) for p in sourcefiles})
 vs=Path('C:/Program Files/Microsoft Visual Studio/18/Community');cmake=vs/'Common7/IDE/CommonExtensions/Microsoft/CMake/CMake/bin/cmake.exe';ninja=vs/'Common7/IDE/CommonExtensions/Microsoft/CMake/Ninja/ninja.exe';vcvars=vs/'VC/Auxiliary/Build/vcvars64.bat';compiler=vs/'VC/Tools/MSVC/14.51.36231/bin/Hostx64/x64/cl.exe';profile=SOURCE/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026'
 assert all(p.is_file() for p in [cmake,ninja,vcvars,compiler]);assert git(Path('C:/vcpkg'),'rev-parse','HEAD')=='1577f17ee57f42a0ef6d75bbb82cb37d0b76d7e8'
 backend=file_record(SOURCE/'Scripts/StructTrain/TimeLearner/windows_process.py')
 def manifest(executable,ini,role):
  v={'schema_version':2,'windows_source_root':str(SOURCE),'source_closure':source_closure(SOURCE),'executable':file_record(executable),'app_ini':file_record(ini),'compiler':file_record(compiler),'resolved_libraries':[file_record(p) for p in RUNTIME.glob('*.dll')],'loaded_process_files':None,'windows_backend':backend,'build_flags':{'role':role,'windows_backend_sha256':backend['sha256'],'parallelism':1,'ASan':False},'loader_environment':{k:os.environ.get(k) for k in ['PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']}}
  v['runtime_identity']=runtime_content_identity(v);v['runtime_fingerprint']=digest_json(v['runtime_identity']);return v
 args=[str(cmake),'-S',str(SOURCE),'-B',str(BUILD),'-G','Ninja','-DCMAKE_MAKE_PROGRAM='+str(ninja),'-DCMAKE_BUILD_TYPE=Release','-DCMAKE_TOOLCHAIN_FILE=C:/vcpkg/scripts/buildsystems/vcpkg.cmake','-DVCPKG_MANIFEST_DIR='+str(profile),'-DVCPKG_OVERLAY_TRIPLETS='+str(profile/'triplets'),'-DVCPKG_TARGET_TRIPLET=x64-windows-tl','-DVCPKG_INSTALLED_DIR='+str(BUILD/'vcpkg_installed'),'-DVCPKG_INSTALL_OPTIONS=--x-buildtrees-root='+str(BASE/'bt-fixture-identity-win-a2')+';--x-packages-root='+str(BASE/'pkg-fixture-identity-win-a2'),'-DQT_MAJOR=5','-DRDK_USE_LLM=OFF','-DRDK_USE_OPENCV=OFF','-DRDK_USE_PYTHON=OFF','-DRDK_USE_ODESOLVER=OFF','-DBUILD_TESTING=ON','-DRDK_BUILD_LEGACY_ENGINE_UNIT_TESTS=OFF','-DNMSDK_BUILD_PARALLEL_JOBS=1','-DNMSDK_DEPLOY_ROOT='+str(RUNTIME),'-DNMSDK_RESOURCE_ROOT='+str(SOURCE/'Bin')]
 compile_args=[str(cmake),'--build',str(BUILD),'--target','NeuroModelerConsole','Test_PulseLib_StorageComponents','--parallel','1'];write('commands.json',{'configure':args,'build':compile_args,'compiler':str(compiler),'fresh_build':True})
 batch=OUT/'build.cmd';batch.write_text('\r\n'.join(['@echo off','setlocal','call '+subprocess.list2cmdline([str(vcvars)])+' > '+subprocess.list2cmdline([str(OUT/'vcvars.log')])+' 2>&1','if errorlevel 1 exit /b 11','set VCPKG_ROOT=C:\\vcpkg','set VCPKG_MAX_CONCURRENCY=1','set CMAKE_BUILD_PARALLEL_LEVEL=1','set VCPKG_DOWNLOADS='+str(BASE/'downloads'),subprocess.list2cmdline(args),'if errorlevel 1 exit /b 12',subprocess.list2cmdline(compile_args),'if errorlevel 1 exit /b 13','exit /b 0'])+'\r\n',encoding='ascii')
 buildmanifest=manifest(Path(os.environ['COMSPEC']),profile/'vcpkg.json','windows_fresh_sdk_build');write('build-runtime.json',buildmanifest)
 result=execute(buildmanifest,['/d','/c',str(batch)],BASE,OUT/'build-process',memory_bytes=4*1024**3,maximum_processes=32,maximum_wall_seconds=2400,lock_file=lockpath);write('build-result.json',result)
 assert result['execution']=='completed' and result['validity']=='valid' and result['returncode']==0 and result['all_processes_closed'] is True and not result.get('descendants_at_main_exit'),result
 built=True;runtimebefore=inventory(RUNTIME);write('runtime-before-native.json',runtimebefore)
 os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['TIMELEARNER_OBSERVATION_TEST_DIR']=str(OUT/'observation-fixture');os.environ['TIMELEARNER_PROFILE_TEST_DIR']=str(OUT/'profile-fixture')
 for label,testids,wall in definitions:
  value=manifest(RUNTIME/'Test_PulseLib_StorageComponents.exe',RUNTIME/'NeuroModelerConsole.ini','windows_domain_capture_diagnostic');write(label+'-runtime.json',value)
  spec={'kind':'timelearner_native_test_gate','schema_version':4,'runtime_manifest':str(OUT/(label+'-runtime.json')),'source_root':str(SOURCE),'expected_test_ids':testids,'maximum_wall_seconds':wall,'asan_options':'','cooperative_runtime_capture':True,'process_limits':{'memory_bytes':3*1024**3,'maximum_processes':1},'worker_lock':str(lockpath)}
  write(label+'-spec.json',spec);gate=run_native_gate(OUT/(label+'-spec.json'),OUT/label);gates.append(gate);write(label+'-result.json',gate)
  assert gate['execution']=='completed' and gate['validity']=='valid' and gate['assertion_status']=='passed' and gate['inventory']['observed']==len(testids)
  assert inventory(RUNTIME)==runtimebefore and source_closure(SOURCE)==closure
 write('runtime-after-native.json',inventory(RUNTIME));assert len(gates)==9 and sum(g['inventory']['observed'] for g in gates)==18
 for name,records in frozen.items():assert inventory(BASE/name)==records
 (OUT/'CMakeCache.txt').write_bytes((BUILD/'CMakeCache.txt').read_bytes());passed=True
except BaseException as error:write('exception.json',{'reason':str(error),'traceback':traceback.format_exc()})
finally:
 freezeok=True
 for name,records in frozen.items():
  after=inventory(BASE/name);write(name+'-after.json',after);freezeok=freezeok and after==records
 passed=passed and freezeok
 if closure is not None:write('source-final.json',source_closure(SOURCE))
 write('terminal.json',{'passed':passed,'build_execution_accepted':built,'gates_passed':sum(g.get('validity')=='valid' and g.get('assertion_status')=='passed' for g in gates),'expected_cases':18,'runtimes_unchanged':freezeok,'diagnostic_only':True,'scientific_verdict':None,'training_certificate_eligible':False,'scientific_worker_admitted':False,'classification_evaluated':False,'whole_plan_complete':False,'publication_ready_for_independent_metadata_review':passed})
 print('FINISHED',passed,flush=True)
raise SystemExit(0 if passed else 1)
