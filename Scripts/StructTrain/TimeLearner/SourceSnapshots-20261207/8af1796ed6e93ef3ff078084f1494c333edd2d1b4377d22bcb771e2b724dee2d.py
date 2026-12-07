from pathlib import Path
import os,sys,subprocess,json,hashlib,traceback,msvcrt,datetime
sys.dont_write_bytecode=True;sys.stdout.reconfigure(encoding='utf-8')
base=Path('C:/Projects/TimeLearnerWorker');provider=base/'source-windows-execution-a1';source=base/'source-4b4f32262-a4'
build=base/'build-a4';runtime=base/'runtime-windows-assigned-sdk-a1';old_runtime=base/'runtime-a6'
out=base/'jobs/windows-assigned-sdk-a1';out.mkdir(exist_ok=False)
root='8314e98f7dbd93441d81de32e7c7174f0fafac24';pulse='9e0640964945ad5903a4fff1c5091ebf71a69810'
def write(n,v):(out/n).write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def git(p,*a):return subprocess.check_output(['git','-C',str(p),*a],creationflags=0x08000000).decode().strip()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inventory(folder):return {str(p.relative_to(folder)):{'bytes':p.stat().st_size,'sha256':digest(p)} for p in folder.rglob('*') if p.is_file()}
(out/'producer.txt').write_bytes(Path(__file__).read_bytes());passed=False;built=False;gates=[]
try:
 assert git(provider,'rev-parse','HEAD')==root
 sys.path.insert(0,str(provider))
 from Scripts.StructTrain.TimeLearner.windows_process import execute
 from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
 from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
 assert json.loads((base/'jobs/windows-execution-controls-a5/terminal.json').read_text())['controls_passed'] is True
 assert not runtime.exists() and git(source,'rev-parse','HEAD')=='a1d722259a6fe89a91a289080aa546168be5966a'
 before=source_closure(source);write('source-before-update.json',before)
 old=inventory(old_runtime);write('previous-runtime-before.json',old)
 # Prior C++ jobs are closed; their exact launcher identities are checked, not process names.
 from Scripts.StructTrain.TimeLearner.windows_process import _Windows
 import ctypes as C
 from ctypes import wintypes as W
 k=C.WinDLL('kernel32',use_last_error=True);op=k.OpenProcess;op.argtypes=(W.DWORD,W.BOOL,W.DWORD);op.restype=W.HANDLE
 api=_Windows();closures=[]
 for name in ['windows-bootstrap-a6','windows-native-bootstrap-a1']:
  folder=base/'jobs'/name;assert (folder/'terminal.json').exists()
  owned_files=list(folder.glob('owned-child.json'))+list(folder.glob('*owned*.json'))
  for record in owned_files:
   data=json.loads(record.read_text(encoding='utf-8-sig'));pid=data.get('pid')
   if not pid:continue
   handle=op(0x1000|0x100000,False,pid)
   if handle:
    try:
     if api.running(handle):
      identity=api.identity(handle);created=datetime.datetime(1601,1,1,tzinfo=datetime.timezone.utc)+datetime.timedelta(microseconds=int(identity['creation_filetime'])//10)
      assert created!=datetime.datetime.fromisoformat(data['start_utc']),'previous_launcher_identity_still_active'
    finally:api.close(handle)
   else:assert C.get_last_error()==87
   closures.append({'record':str(record),'pid':pid,'not_active':True})
 write('previous-launchers-closed.json',closures)
 # Both immutable Git source packs were staged before this task, with hashes.
 packs=json.loads((base/'incoming-windows-assigned-sdk-a1/packs.json').read_text())
 for label,p,expected in [('root',source,root),('PulseLib',source/'Libraries/Nmsdk-PulseLib',pulse)]:
  item=packs[label];pack=Path(item['path']);assert digest(pack)==item['sha256']
  with pack.open('rb') as stream:subprocess.run(['git','-C',str(p),'index-pack','--stdin','--promisor'],stdin=stream,stdout=subprocess.PIPE,check=True,creationflags=0x08000000)
  boundary=p/'.git/shallow';known=set(boundary.read_text().splitlines());known.add(expected);boundary.write_text('\n'.join(sorted(known))+'\n')
  subprocess.run(['git','-C',str(p),'-c','submodule.recurse=false','checkout','--detach',expected],check=True,creationflags=0x08000000)
 closure=source_closure(source);assert closure['root']['head']==root and closure['Libraries/Nmsdk-PulseLib']['head']==pulse;write('source-closure.json',closure)
 cache=(build/'CMakeCache.txt').read_text();compiler=next(line.split('=',1)[1] for line in cache.splitlines() if line.startswith('CMAKE_CXX_COMPILER:'))
 backend=file_record(provider/'Scripts/StructTrain/TimeLearner/windows_process.py')
 def manifest(executable,ini,role):
  value={'schema_version':2,'windows_source_root':str(source),'source_closure':source_closure(source),
   'executable':file_record(executable),'app_ini':file_record(ini),'compiler':file_record(Path(compiler)),
   'resolved_libraries':[file_record(p) for p in runtime.glob('*.dll')] if runtime.exists() else [],
   'loaded_process_files':None,'windows_backend':backend,'build_flags':{'role':role,'windows_backend_sha256':backend['sha256'],'parallelism':1,'ASan':False},
   'loader_environment':{key:os.environ.get(key) for key in ['PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']}}
  value['runtime_identity']=runtime_content_identity(value);value['runtime_fingerprint']=digest_json(value['runtime_identity']);return value
 vs=Path('C:/Program Files/Microsoft Visual Studio/18/Community');cmake=vs/'Common7/IDE/CommonExtensions/Microsoft/CMake/CMake/bin/cmake.exe'
 ninja=vs/'Common7/IDE/CommonExtensions/Microsoft/CMake/Ninja/ninja.exe';vcvars=vs/'VC/Auxiliary/Build/vcvars64.bat';profile=source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026'
 assert git(Path('C:/vcpkg'),'rev-parse','HEAD')=='1577f17ee57f42a0ef6d75bbb82cb37d0b76d7e8'
 args=[str(cmake),'-S',str(source),'-B',str(build),'-G','Ninja','-DCMAKE_MAKE_PROGRAM='+str(ninja),'-DCMAKE_BUILD_TYPE=Release','-DCMAKE_TOOLCHAIN_FILE=C:/vcpkg/scripts/buildsystems/vcpkg.cmake','-DVCPKG_MANIFEST_DIR='+str(profile),'-DVCPKG_OVERLAY_TRIPLETS='+str(profile/'triplets'),'-DVCPKG_TARGET_TRIPLET=x64-windows-tl','-DVCPKG_INSTALLED_DIR='+str(build/'vcpkg_installed'),'-DVCPKG_INSTALL_OPTIONS=--x-buildtrees-root='+str(base/'bt-a4')+';--x-packages-root='+str(base/'pkg-a4'),'-DQT_MAJOR=5','-DRDK_USE_LLM=OFF','-DRDK_USE_OPENCV=OFF','-DRDK_USE_PYTHON=OFF','-DRDK_USE_ODESOLVER=OFF','-DBUILD_TESTING=ON','-DRDK_BUILD_LEGACY_ENGINE_UNIT_TESTS=OFF','-DNMSDK_BUILD_PARALLEL_JOBS=1','-DNMSDK_DEPLOY_ROOT='+str(runtime),'-DNMSDK_RESOURCE_ROOT='+str(source/'Bin')]
 compile_args=[str(cmake),'--build',str(build),'--target','NeuroModelerConsole','Test_PulseLib_VerificationAlgorithms','Test_PulseLib_StorageComponents','--parallel','1']
 write('commands.json',{'configure':args,'build':compile_args,'compiler':compiler})
 batch=out/'build.cmd';batch.write_text('\r\n'.join(['@echo off','setlocal','call '+subprocess.list2cmdline([str(vcvars)])+' > '+subprocess.list2cmdline([str(out/'vcvars.log')])+' 2>&1','if errorlevel 1 exit /b 11','set VCPKG_ROOT=C:\\vcpkg','set VCPKG_MAX_CONCURRENCY=1','set CMAKE_BUILD_PARALLEL_LEVEL=1','set VCPKG_DOWNLOADS='+str(base/'downloads'),subprocess.list2cmdline(args),'if errorlevel 1 exit /b 12',subprocess.list2cmdline(compile_args),'if errorlevel 1 exit /b 13','exit /b 0'])+'\r\n',encoding='ascii')
 build_manifest=manifest(Path(os.environ['COMSPEC']),profile/'vcpkg.json','windows_full_sdk_build');write('build-runtime.json',build_manifest)
 result=execute(build_manifest,['/d','/c',str(batch)],base,out/'build-process',memory_bytes=4*1024**3,maximum_processes=32,maximum_wall_seconds=2400,lock_file=base/'locks/worker.lock')
 write('build-result.json',result);assert result['execution']=='completed' and result['validity']=='valid' and result['all_processes_closed'];built=True
 assert inventory(old_runtime)==old
 os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['TIMELEARNER_OBSERVATION_TEST_DIR']=str(out/'observation-fixture');os.environ['TIMELEARNER_PROFILE_TEST_DIR']=str(out/'profile-fixture')
 spec=json.loads((base/'incoming-windows-assigned-sdk-a1/spec.json').read_text())
 for name,exe,ids,wall in [('unit23','Test_PulseLib_VerificationAlgorithms.exe',spec['unit_ids'],180),('physical21','Test_PulseLib_StorageComponents.exe',spec['physical_ids'],3600)]:
  value=manifest(runtime/exe,runtime/'NeuroModelerConsole.ini','windows_native_regression');write(name+'-runtime.json',value)
  definition={'kind':'timelearner_native_test_gate','schema_version':4,'runtime_manifest':str(out/(name+'-runtime.json')),'source_root':str(source),'expected_test_ids':ids,'maximum_wall_seconds':wall,'asan_options':'','cooperative_runtime_capture':True,'process_limits':{'memory_bytes':3*1024**3,'maximum_processes':1},'worker_lock':str(base/'locks/worker.lock')}
  write(name+'-spec.json',definition);gate=run_native_gate(out/(name+'-spec.json'),out/name);gates.append(gate);write('gates.json',gates)
  assert gate['validity']=='valid' and gate['assertion_status']=='passed'
 after=inventory(old_runtime);write('previous-runtime-after.json',after);assert after==old and source_closure(source)==closure
 write('CMakeCache.txt.json',{'content':(build/'CMakeCache.txt').read_text()})
 passed=True
except BaseException as error:write('exception.json',{'reason':str(error),'traceback':traceback.format_exc()})
finally:
 write('terminal.json',{'build_passed':built,'gates_passed':len([g for g in gates if g['validity']=='valid' and g['assertion_status']=='passed']),'passed':passed,'scientific_worker_admitted':False,'classification_evaluated':False,'whole_plan_complete':False})
 print('FINISHED',passed,flush=True)
raise SystemExit(0 if passed else 1)
