from pathlib import Path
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
