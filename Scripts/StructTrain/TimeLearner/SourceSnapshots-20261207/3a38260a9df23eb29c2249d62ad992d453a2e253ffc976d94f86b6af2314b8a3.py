from pathlib import Path
import json,subprocess,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-measured-count-decision-win-a1';head='fd94014059f7ccea847007e5091108a164943084';pulse='649179dd978ef2f579b0c8c020f49643b0fccd3f'
 def git(*a,cwd=source):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0',*a],cwd=cwd,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
 assert git('rev-parse','HEAD')==head and git('rev-parse','HEAD',cwd=source/'Libraries/Nmsdk-PulseLib')==pulse and not git('status','--porcelain','--untracked-files=all')
 actor=b/'source-count-DATA-pipeline-win-a1';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 from Scripts.StructTrain.TimeLearner.windows_process import _Windows
 import ctypes as C
 api=_Windows();mem=api.Memory();mem.length=C.sizeof(mem);api.check(api.memory_status(C.byref(mem)));assert mem.available_physical>6*1024**3,'insufficient_auxiliary_build_headroom'
 previous=b/'controls/windows-measured-count-decision-build-a2/process-result.json';closed=json.loads(previous.read_bytes());assert closed['all_processes_closed'] and closed['returncode']==1 and json.loads((b/'jobs/windows-measured-count-decision-build-a2/build-exit.json').read_bytes())['returncode']==2,'previous_build_not_closed'
 assert git('config','--bool','core.sparseCheckoutCone')=='false';git('sparse-checkout','add','/App/NeuroModelerConsole/');assert not git('status','--porcelain','--untracked-files=all')
 name='windows-measured-count-decision-build-a4';c=b/'controls'/name;o=b/'jobs'/name;build=b/'build-measured-count-decision-win-a4';assert not c.exists() and not o.exists() and not build.exists();c.mkdir();o.mkdir()
 cache=b/'build-terminal-physical-data8-win-a5/CMakeCache.txt';values={}
 for line in cache.read_text(encoding='utf-8',errors='replace').splitlines():
  if line and not line.startswith(('#','//')) and '=' in line and ':' in line.split('=',1)[0]:values[line.split(':',1)[0]]=line.split('=',1)[1]
 keys=('CMAKE_COMMAND','CMAKE_MAKE_PROGRAM','CMAKE_CXX_COMPILER','Qt5_DIR','GTest_DIR');toolchain={k:values[k] for k in keys};compiler=Path(toolchain['CMAKE_CXX_COMPILER']);vsdev=compiler.parents[7]/'Common7/Tools/VsDevCmd.bat';assert vsdev.is_file();toolchain['VSDEVCMD']=str(vsdev)
 worker=r'''from pathlib import Path
import ctypes as C,hashlib,json,os,subprocess,sys,time,xml.etree.ElementTree as ET
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
k=C.WinDLL('kernel32');k.GetCurrentProcess.restype=C.c_void_p;k.SetPriorityClass.argtypes=[C.c_void_p,C.c_ulong];assert k.SetPriorityClass(k.GetCurrentProcess(),0x4000)
source=Path(d['source']);build=Path(d['build']);output=Path(d['output']);start=time.monotonic()
def git(root,*a):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(root),*a],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
def sources():
 assert git(source,'rev-parse','HEAD')==d['root'] and not git(source,'status','--porcelain','--untracked-files=all')
 assert git(source/'Libraries/Nmsdk-PulseLib','rev-parse','HEAD')==d['pulse'] and not git(source/'Libraries/Nmsdk-PulseLib','status','--porcelain','--untracked-files=all')
def write(n,v):(output/n).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def run(stage,args,env,timeout=900):
 write(stage+'-request.json',dict(arguments=[str(v) for v in args],working_directory=str(source)))
 with (output/(stage+'-stdout.log')).open('wb') as out,(output/(stage+'-stderr.log')).open('wb') as err:
  p=subprocess.run([str(v) for v in args],cwd=source,env=env,stdout=out,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW,timeout=timeout)
 write(stage+'-exit.json',dict(returncode=p.returncode));assert p.returncode==0,stage+'_failed'
sources();tools=d['toolchain'];env_script=c/'selected-vs-environment.py';activation=c/'activate-and-describe.cmd'
for_record={k:file_record(Path(v)) for k,v in tools.items() if k in ('CMAKE_COMMAND','CMAKE_MAKE_PROGRAM','CMAKE_CXX_COMPILER','VSDEVCMD')};write('tool-files.json',for_record)
p=subprocess.run([os.environ['COMSPEC'],'/d','/c',str(activation)],cwd=c,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=60,check=True)
selected=json.loads(p.stdout.decode('utf-8-sig'));assert selected.get('INCLUDE') and selected.get('LIB') and selected.get('PATH');write('selected-toolchain-environment.json',selected)
env=dict(os.environ,**selected);env['PATH']=str(Path(d['native_executable']).parent)+os.pathsep+str(Path(tools['Qt5_DIR']).parents[2]/'bin')+os.pathsep+env['PATH']
cmake=tools['CMAKE_COMMAND']
args=[cmake,'-S',source/'Tests/Integration/Algorithms','-B',build,'-G','Ninja','-DCMAKE_BUILD_TYPE=Release','-DCMAKE_MAKE_PROGRAM='+tools['CMAKE_MAKE_PROGRAM'],'-DCMAKE_CXX_COMPILER='+tools['CMAKE_CXX_COMPILER'],'-DQt5_DIR='+tools['Qt5_DIR'],'-DGTest_DIR='+tools['GTest_DIR'],'-DCMAKE_EXPORT_COMPILE_COMMANDS=ON','-DFETCHCONTENT_FULLY_DISCONNECTED=ON']
run('configure',args,env);run('build',[cmake,'--build',build,'--target','Test_PulseLib_TrainingAlgorithms','--parallel','2'],env,1800)
exe=build/'runtime/Test_PulseLib_TrainingAlgorithms.exe';assert exe.is_file();before=file_record(exe)
listed=subprocess.run([str(exe),'--gtest_list_tests'],cwd=exe.parent,env=env,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=60,check=True);text=listed.stdout.decode('utf-8');(output/'test-inventory.log').write_text(text,encoding='utf-8');suite=None;ids=[]
for line in text.splitlines():
 value=line.split('#',1)[0].strip()
 if not value:continue
 if not line[0].isspace() and value.endswith('.'):suite=value[:-1]
 elif line[0].isspace() and suite:ids.append(suite+'.'+value)
expected={'MeasuredSynapseCountSearch.TwoMeasuredPointsProposeBeyondTheNearestNeighbour','MeasuredSynapseCountSearch.AdjacentIntegersAreNotAnUnmeasuredExactSolution','MeasuredSynapseCountSearch.KnownInconsistentNonmonotoneOrTimingInvalidMeasurementsUseFallback','MeasuredSynapseCountSearch.EffectiveBoundsLimitOnlyTheProposalNotItsVerdict','MeasuredSynapseCountSearch.ExtremeFiniteErrorsCannotOverflowTheSecant','BoundedTrainingMeasuredCount.ClassicNeedsFreshMeasurementsAndFinalCertificate','BoundedTrainingMeasuredCount.BranchNeedsFreshMeasurementsAndFinalCertificate','BoundedTrainingMeasuredCount.AGoodSearchPointDoesNotCertifyAChangedFinalResponse','BoundedTrainingMeasuredCount.AMeasuredWorseOvershootStillRefinesItsBracket','BoundedTrainingMeasuredCount.KnownUnstableRepeatsDoNotCreateAFittedJump'}
assert len(ids)==len(set(ids)) and expected<=set(ids),'new_production_tests_not_present';write('expected-tests.json',dict(ids=ids,new_ids=sorted(expected)))
run('test',[exe,'--gtest_output=xml:'+str(output/'native.xml')],env,900)
xml=ET.parse(output/'native.xml').getroot();cases=list(xml.iter('testcase'));actual=[v.attrib['classname']+'.'+v.attrib['name'] for v in cases]
assert set(actual)==set(ids) and len(actual)==len(ids) and all(not list(v.findall('failure')) and not list(v.findall('error')) and not list(v.findall('skipped')) and v.attrib.get('status')=='run' for v in cases),'decision_test_inventory_or_assertions_failed'
sources();assert file_record(exe)==before
write('decision-result.json',dict(kind='timelearner_measured_count_complete_decision_test_result',schema_version=1,root_commit=d['root'],pulse_commit=d['pulse'],build=str(build),executable=before,tests=len(actual),new_tests=len(expected),all_discovered_tests_executed=True,failures=0,errors=0,skipped=0,source_trees_unchanged=True,seconds=time.monotonic()-start,production_controller_compiled=True,controlled_observations_only=True,native_Rdk_storage_scheduler_not_verified=True,scientific_classification_not_assessed=True,scientific_verdict=None))

'''
 (c/'worker.py').write_text(worker,encoding='utf-8',newline='\n')
 env_source="import json,os\nkeys=('PATH','INCLUDE','LIB','LIBPATH','VSINSTALLDIR','VCINSTALLDIR','VCToolsInstallDir','WindowsSdkDir','WindowsSDKVersion','VSCMD_ARG_HOST_ARCH','VSCMD_ARG_TGT_ARCH')\nprint(json.dumps({k:os.environ[k] for k in keys if k in os.environ}))\n";(c/'selected-vs-environment.py').write_text(env_source,encoding='ascii')
 (c/'activate-and-describe.cmd').write_text('@echo off\r\ncall "'+str(vsdev)+'" -no_logo -arch=x64 -host_arch=x64 >nul\r\nif errorlevel 1 exit /b %errorlevel%\r\n'+subprocess.list2cmdline([sys.executable,'-B',str(c/'selected-vs-environment.py')])+'\r\nexit /b %errorlevel%\r\n',encoding='ascii',newline='')
 supervisor=r'''from pathlib import Path
import json,sys,traceback
c=Path(sys.argv[1]);d=json.loads((c/'specification.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
try:
 assert file_record(c/'worker.py')['sha256']==d['worker_sha256'];r=json.loads(Path(d['native_runtime']).read_bytes());backend=file_record(Path(d['actor'])/'Scripts/StructTrain/TimeLearner/windows_process.py');r.update(executable=file_record(Path(sys.executable)),app_ini=file_record(c/'specification.json'),compiler=file_record(Path(d['toolchain']['CMAKE_CXX_COMPILER'])),resolved_libraries=[],loaded_process_files=None,windows_backend=backend,build_flags=dict(r['build_flags'],role='Low priority isolated production controller build and all decision tests; no scientific model execution',windows_backend_sha256=backend['sha256'],decision_root=d['root'],decision_pulse=d['pulse']))
 r['runtime_identity']=runtime_content_identity(r);r['runtime_fingerprint']=digest_json(r['runtime_identity']);(c/'runtime.json').write_text(json.dumps(r,indent=2)+'\n')
 with _environment({k:r['loader_environment'].get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):result=execute(r,['-B','-X','utf8',str(c/'worker.py'),str(c)],c,c/'process',memory_bytes=4*1024**3,maximum_processes=64,maximum_wall_seconds=3600,lock_file=c/'isolated-decision-build.lock',cooperative_capture=False)
 (c/'process-result.json').write_text(json.dumps(result,indent=2)+'\n');assert result['returncode']==0 and result['all_processes_closed'] and result['execution'] in ('completed','descendants_remaining'),'bounded_decision_build_or_test_failed'
 record=json.loads((Path(d['output'])/'decision-result.json').read_bytes());(c/'terminal.json').write_text(json.dumps(dict(passed=True,process=result,decision=record,compiler_descendants_reaped_after_completed_test=bool(result['descendants_at_main_exit']),raw_kernel_execution_preserved=True,original_native_sources_and_runtimes_unchanged=True,scientific_verdict=None),indent=2)+'\n')
except BaseException as e:(c/'exception.json').write_text(json.dumps(dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None),indent=2)+'\n');raise
'''
 (c/'supervisor.py').write_text(supervisor,encoding='utf-8',newline='\n')
 original=b/'controls/windows-branch-count-m4-a3/runtime.json';native=json.loads(original.read_bytes())
 d=dict(actor=str(actor),source=str(source),root=head,pulse=pulse,toolchain=toolchain,native_runtime=str(original),native_executable=native['executable']['path'],output=str(o),build=str(build),worker_sha256=file_record(c/'worker.py')['sha256'],admission_available_physical_bytes=int(mem.available_physical),bounded_memory_bytes=4*1024**3,bounded_wall_seconds=3600,parallel_compile_jobs=2,existing_native_runtime_unchanged=True)
 (c/'specification.json').write_text(json.dumps(d,indent=2)+'\n');(c/'.gitattributes').write_text('* -text\n')
 line=subprocess.list2cmdline([sys.executable,'-B','-X','utf8',str(c/'supervisor.py'),str(c)]);(c/'launch.cmd').write_text('@echo off\r\n'+line+' 1>"'+str(c/'stdout.log')+'" 2>"'+str(c/'stderr.log')+'"\r\nexit /b %errorlevel%\r\n',encoding='ascii',newline='')
 git('init','-q',cwd=c);git('config','user.name','TimeLearner Agent',cwd=c);git('config','user.email','timelearner@local',cwd=c);git('add','-f','.',cwd=c);git('commit','-qm','Build actual production count/controller sources and execute complete decision inventory',cwd=c);commit=git('rev-parse','HEAD',cwd=c)
 text=(b/'controls/windows-long-threshold-independent-audit-a2/dispatch.ps1').read_text(encoding='utf-8-sig');assert 'windows-long-threshold-independent-audit-a2' in text;text=text.replace('windows-long-threshold-independent-audit-a2',name).replace('PT5H','PT2H');(c/'dispatch.ps1').write_text(text,encoding='utf-8-sig')
 p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',text],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30);assert p.returncode==0;task=json.loads(p.stdout.decode('utf-8-sig'));(c/'dispatch.json').write_text(json.dumps(task,indent=2)+'\n')
 print(json.dumps(dict(dispatched=True,job=name,controls_commit=commit,root_commit=head,pulse_commit=pulse,task=task,memory_bytes=4*1024**3,maximum_wall_seconds=3600,parallel_compile_jobs=2,no_scientific_model_run=True,actual_native_sources_runtimes_and_user_checkouts_unchanged=True,scientific_verdict=None)))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None)))
