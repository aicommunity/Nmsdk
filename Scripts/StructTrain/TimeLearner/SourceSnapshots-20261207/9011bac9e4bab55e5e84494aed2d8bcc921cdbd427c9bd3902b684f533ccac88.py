from pathlib import Path
import os,sys,json,subprocess,hashlib,traceback,ctypes as C,msvcrt
from ctypes import wintypes as W
assert sys.argv[1:]==['--execute-reviewed-build179'],'explicit_reviewed_build_required'
sys.dont_write_bytecode=True;sys.stdout.reconfigure(encoding='utf-8');os.environ['GIT_NO_LAZY_FETCH']='1'
BASE=Path('C:/Projects/TimeLearnerWorker');SOURCE=BASE/'source-fixture-identity-windows-a2';BUILD=BASE/'build-fixture-identity-windows-a2'
JOB='windows-composite-service-build-a1';OUT=BASE/'jobs'/JOB;RUNTIME=BASE/'runtime-windows-composite-service-a1'
ROOT='57e76b8ccd1620797d9450fd28011ac52ff2082a';PULSE='661c3d932b7084348e071154e2c1541007fcf17e'
OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SOURCE))
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.runtime import source_closure
api=_Windows();kernel=C.WinDLL('kernel32',use_last_error=True);openjob=kernel.OpenJobObjectW;openjob.argtypes=(W.DWORD,W.BOOL,W.LPCWSTR);openjob.restype=W.HANDLE
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def inventory(folder):return {p.relative_to(folder).as_posix():{'bytes':p.stat().st_size,'sha256':sha(p)} for p in folder.rglob('*') if p.is_file()}
def write(name,value):
 path=OUT/name;assert not path.exists();path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def git(path,*args,data=None):return subprocess.check_output(['git','-C',str(path),*args],input=data,creationflags=0x08000000)
def textgit(path,*args):return git(path,*args).decode('utf-8').strip()
def command(args,name):
 with (OUT/name).open('xb') as log:subprocess.run(list(map(str,args)),stdout=log,stderr=subprocess.STDOUT,check=True,creationflags=0x08000000)
def update(path,donor,prior,wanted):
 assert textgit(path,'rev-parse','HEAD')==prior and not textgit(path,'status','--porcelain','--untracked-files=no')
 assert textgit(donor,'rev-parse','HEAD')==wanted and not (donor/'.git/objects/info/alternates').exists()
 packs=list((donor/'.git/objects/pack').glob('*.pack'));assert len(packs)==1
 write('pack-'+path.name+'.json',{'donor':str(donor),'wanted':wanted,'prior':prior,'pack':str(packs[0]),'bytes':packs[0].stat().st_size,'sha256':sha(packs[0])})
 with packs[0].open('rb') as stream:subprocess.run(['git','-C',str(path),'index-pack','--stdin','--promisor'],stdin=stream,stdout=subprocess.PIPE,check=True,creationflags=0x08000000)
 shallow=path/'.git/shallow';roots=set(shallow.read_text(encoding='ascii').splitlines());roots.add(wanted);shallow.write_text('\n'.join(sorted(roots))+'\n',encoding='ascii',newline='\n')
 command(['git','-C',path,'-c','submodule.recurse=false','checkout','--detach',wanted],'checkout-'+path.name+'.log')
 assert textgit(path,'rev-parse','HEAD')==wanted and not textgit(path,'status','--porcelain','--untracked-files=no')
passed=False;built=False;frozen={};closure=None
(OUT/'producer.txt').write_bytes(Path(__file__).read_bytes())
write('scope.json',{'kind':'windows_composite_service_build_only','root':ROOT,'pulse':PULSE,'planned_followup_native_cases':179,'native_tests_requested':False,'model_runs_requested':False,'scientific_worker_admitted':False,'whole_plan_complete':False,'original_user_project_modified':False})
try:
 assert not RUNTIME.exists() and SOURCE.is_dir() and BUILD.is_dir()
 before=source_closure(SOURCE);assert before['root']['head']=='818dd80aa9c0a311ab3fae314449600f7edbc29f'
 assert before['Libraries/Nmsdk-PulseLib']['head']=='3accbed3c5d6ac2eaff98970227485a9d899835c'
 write('source-before.json',before);(OUT/'CMakeCache-before.txt').write_bytes((BUILD/'CMakeCache.txt').read_bytes())
 closures=[];seen=set()
 for path in (BASE/'jobs').rglob('result.json'):
  record=json.loads(path.read_text(encoding='utf-8-sig'));name=record.get('job_name')
  if record.get('kind')!='timelearner_windows_process_result' or not name or name in seen:continue
  seen.add(name);C.set_last_error(0);handle=openjob(4,False,name)
  if handle:
   try:assert not api.pids(handle);state='empty'
   finally:api.close(handle)
  else:assert C.get_last_error()==2;state='absent'
  closures.append({'job_name':name,'fresh_kernel_state':state,'original_reported_closed':record.get('all_processes_closed')})
 assert closures;write('prior-kernel-closures.json',closures)
 lockpath=BASE/'locks/worker.lock';lock=lockpath.open('a+b')
 try:lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1);lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
 finally:lock.close()
 for name in ['runtime-fixture-identity-windows-a2','runtime-a6','runtime-windows-assigned-sdk-a1']:
  assert (BASE/name).is_dir();frozen[name]=inventory(BASE/name);write(name+'-before.json',frozen[name])
 backendBefore=sha(SOURCE/'Scripts/StructTrain/TimeLearner/windows_process.py')
 update(SOURCE,BASE/'source-composite-service-root-win-a1',before['root']['head'],ROOT)
 update(SOURCE/'Libraries/Nmsdk-PulseLib',BASE/'source-composite-service-pulse-win-a1',before['Libraries/Nmsdk-PulseLib']['head'],PULSE)
 update(SOURCE/'Bin',BASE/'source-composite-service-bin-win-a1',before['Bin']['head'],'918ae5e1a2d6085b9ff148f7162eb9e744126592')
 assert sha(SOURCE/'Scripts/StructTrain/TimeLearner/windows_process.py')==backendBefore
 for module in list(sys.modules):
  if module=='Scripts' or module.startswith('Scripts.'):del sys.modules[module]
 from Scripts.StructTrain.TimeLearner.windows_process import execute
 from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
 closure=source_closure(SOURCE);assert closure['root']['head']==ROOT and closure['Libraries/Nmsdk-PulseLib']['head']==PULSE
 write('source-for-build.json',closure)
 vs=Path('C:/Program Files/Microsoft Visual Studio/18/Community');cmake=vs/'Common7/IDE/CommonExtensions/Microsoft/CMake/CMake/bin/cmake.exe';vcvars=vs/'VC/Auxiliary/Build/vcvars64.bat';vsdev=vs/'Common7/Tools/VsDevCmd.bat';compiler=vs/'VC/Tools/MSVC/14.51.36231/bin/Hostx64/x64/cl.exe'
 assert all(p.is_file() for p in [cmake,vcvars,vsdev,compiler]);assert sha(vsdev)=='a7815e85d636828e5cf70fe4235b11fcb41750896a4d2d60756b43bacaf4f0b2'
 assert textgit(Path('C:/vcpkg'),'rev-parse','HEAD')=='1577f17ee57f42a0ef6d75bbb82cb37d0b76d7e8'
 cache=(BUILD/'CMakeCache.txt').read_text(encoding='utf-8');assert 'CMAKE_BUILD_TYPE:STRING=Release' in cache
 for flag in ['RDK_USE_LLM:BOOL=OFF','RDK_USE_OPENCV:BOOL=OFF','RDK_USE_PYTHON:BOOL=OFF']:assert flag in cache,flag
 configure=[str(cmake),'-S',str(SOURCE),'-B',str(BUILD),'-DNMSDK_DEPLOY_ROOT='+str(RUNTIME),'-DNMSDK_RESOURCE_ROOT='+str(SOURCE/'Bin'),'-DNMSDK_BUILD_PARALLEL_JOBS=1']
 build=[str(cmake),'--build',str(BUILD),'--target','NeuroModelerConsole','Test_PulseLib_StorageComponents','--parallel','1']
 write('commands.json',{'configure':configure,'build':build,'memory_bytes':4294967296,'maximum_processes':32,'maximum_wall_seconds':5400,'fresh_runtime':True,'reused_build_cache':True,'native_tests_requested':False})
 batch=OUT/'build.cmd';batch.write_text('\r\n'.join(['@echo off','setlocal','set "VSCMD_SKIP_SENDTELEMETRY=1"','call '+subprocess.list2cmdline([str(vcvars)])+' > '+subprocess.list2cmdline([str(OUT/'vcvars.log')])+' 2>&1','if errorlevel 1 exit /b 11','set VCPKG_ROOT=C:\\vcpkg','set VCPKG_MAX_CONCURRENCY=1','set CMAKE_BUILD_PARALLEL_LEVEL=1','set VCPKG_DOWNLOADS='+str(BASE/'downloads'),subprocess.list2cmdline(configure),'if errorlevel 1 exit /b 12',subprocess.list2cmdline(build),'if errorlevel 1 exit /b 13','exit /b 0'])+'\r\n',encoding='ascii',newline='')
 backend=file_record(SOURCE/'Scripts/StructTrain/TimeLearner/windows_process.py')
 manifest={'schema_version':2,'windows_source_root':str(SOURCE),'source_closure':closure,'executable':file_record(Path(os.environ['COMSPEC'])),'app_ini':file_record(batch),'compiler':file_record(compiler),'resolved_libraries':[],'loaded_process_files':None,'windows_backend':backend,'build_flags':{'role':'composite_service_full_compile_link','windows_backend_sha256':backend['sha256'],'parallelism':1,'ASan':False,'VSCMD_SKIP_SENDTELEMETRY':'1','vcpkg_commit':'1577f17ee57f42a0ef6d75bbb82cb37d0b76d7e8'},'loader_environment':{k:os.environ.get(k) for k in ['PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']}}
 manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity']);write('build-runtime.json',manifest)
 write('build-environment-profile.json',{'vsdevcmd':file_record(vsdev),'vcvars':file_record(vcvars),'cmake':file_record(cmake),'compiler':file_record(compiler),'telemetry_guard':'SETLOCAL assignment before vcvars; no global setting changes','old_source_and_runtime_snapshots_preserved':True})
 result=execute(manifest,['/d','/c',str(batch)],BASE,OUT/'build-process',memory_bytes=4*1024**3,maximum_processes=32,maximum_wall_seconds=5400,lock_file=lockpath);write('build-result.json',result)
 assert result['execution']=='completed' and result['validity']=='valid' and result['returncode']==0 and result['all_processes_closed'] and not result.get('descendants_at_main_exit'),result
 stdout=(OUT/'build-process/stdout.log').read_text(encoding='utf-8',errors='replace');work=[line for line in stdout.splitlines() if 'Building CXX object' in line or 'Linking CXX executable' in line]
 assert any('Building CXX object' in line for line in work) and any('Linking CXX executable' in line for line in work),'full_compile_and_link_not_observed'
 write('compile-link-observation.json',{'observed_lines':work,'compile_and_link_observed':True,'no_op':False})
 assert all((RUNTIME/name).is_file() for name in ['NeuroModelerConsole.exe','Test_PulseLib_StorageComponents.exe','NeuroModelerConsole.ini'])
 write('new-runtime-files.json',inventory(RUNTIME));(OUT/'CMakeCache-after.txt').write_bytes((BUILD/'CMakeCache.txt').read_bytes());built=True
 assert source_closure(SOURCE)==closure
 for name,records in frozen.items():assert inventory(BASE/name)==records
 passed=True
except BaseException as error:write('exception.json',{'reason':str(error),'traceback':traceback.format_exc()})
finally:
 unchanged=True
 for name,records in frozen.items():
  observed=inventory(BASE/name);write(name+'-after.json',observed);unchanged=unchanged and observed==records
 write('terminal.json',{'passed':passed and unchanged,'build_execution_accepted':built,'protected_runtimes_unchanged':unchanged,'actual_native_tests_executed':0,'actual_model_runs':0,'native_runtime_accepted':False,'scientific_worker_admitted':False,'whole_plan_complete':False})
 print('FINISHED',passed and unchanged,flush=True)
raise SystemExit(0 if passed and unchanged else 1)
