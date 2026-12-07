from pathlib import Path
import sys,os,json,subprocess,shlex,shutil,traceback,xml.etree.ElementTree as ET
sys.dont_write_bytecode=True
base=Path('/media/user/Data/TimeLearnerRefactor');actor=base/'source-fourth-prefix-analysis-m40-fq9';sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
out=base/'readbacks/portable-data-native-fr27';out.mkdir();log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
sdk=base/'source-portable-data-native-fr27';build=base/'build-portable-data-native-fr27';deploy=base/'runtime-portable-data-native-fr27';old=base/'source-cyclic-selection-native-sdk-m40-ex28';oldbuild=base/'build-cyclic-selection-native237-m40-ex28';inputs=base/'portable-data-native-inputs-fr26';head='e7841a0765e0b92879414237db8fd15e086d2feb'

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def git(repo,*args):
 r=subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],capture_output=True,text=True,timeout=180)
 if r.returncode:raise RuntimeError('git '+repr(args)+': '+r.stderr)
 return r.stdout.strip()
def closure(root):
 result={'root':dict(head=git(root,'rev-parse','HEAD'),status=git(root,'status','--porcelain','--untracked-files=all','--ignore-submodules=none'))}
 for line in git(root,'ls-tree','-r','HEAD').splitlines():
  metadata,path=line.split('\t',1)
  if not metadata.startswith('160000 '):continue
  revision=metadata.split()[2];p=root/path;result[path]=dict(head=git(p,'rev-parse','HEAD'),recorded_gitlink=revision,status=git(p,'status','--porcelain','--untracked-files=all','--ignore-submodules=none'))
 return result
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),invocation_id=os.environ.get('INVOCATION_ID')))
 assert shutil.disk_usage(base).free>=32*1024**3
 assert int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024>=16*1024**3
 before=closure(old);assert before['root']['head']=='e6ed1b43c96e0ff69492ce19ba6106013188ca27' and all(not x['status'] for x in before.values());write(out/'unchanged-old-SDK-before.json',before)
 records=load(inputs/'bundle-records.json')
 for name,rec in records.items():
  actual=file_record(inputs/name);assert(actual['size'],actual['sha256'])==(rec['bytes'],rec['sha256'])
 for repo,name,revision in [(old,'root.bundle',head),(old/'Rdk','Rdk.bundle','6d28da665e769da2c67f3535c236fdd76f100fdd'),(old/'Libraries/Nmsdk-PulseLib','PulseLib.bundle','aba86b92f861b6b7c8d6fc1435c76a5a64c076df')]:
  git(repo,'bundle','verify',str(inputs/name));git(repo,'fetch',str(inputs/name),'HEAD:refs/heads/codex/portable-native-fr27-import');assert git(repo,'rev-parse','refs/heads/codex/portable-native-fr27-import')==revision
 git(old,'worktree','add','--detach',str(sdk),head)
 for line in git(sdk,'ls-tree','-r','HEAD').splitlines():
  metadata,path=line.split('\t',1)
  if not metadata.startswith('160000 '):continue
  target=sdk/path;assert target.resolve().is_relative_to(sdk.resolve())
  if target.exists():assert target.is_dir() and not any(target.iterdir());target.rmdir()
  git(old/path,'worktree','add','--detach',str(target),metadata.split()[2])
 newclosure=closure(sdk);assert newclosure['root']['head']==head and all(not x['status'] for x in newclosure.values());write(out/'SDK-closure.json',newclosure);write(out/'source-snapshot-before.json',_source_snapshot(sdk,head));assert closure(old)==before
 cmake=Path(shutil.which('cmake'));compiler=Path(shutil.which('c++'));resource=base/'resources-bin2c-physical-threshold-cc46';assert resource.is_dir();options={}
 for line in (oldbuild/'CMakeCache.txt').read_text().splitlines():
  if not line or line.startswith(('#','//')) or '=' not in line:continue
  keytype,value=line.split('=',1);key,kind=keytype.split(':',1)
  if kind=='BOOL' and key.startswith(('NMSDK_','RDK_','BUILD_')):options[key]=value
 options.update(BUILD_TESTING='ON',CMAKE_EXPORT_COMPILE_COMMANDS='ON',NMSDK_DEPLOY_ROOT=str(deploy),NMSDK_RESOURCE_ROOT=str(resource),NMSDK_BUILD_PARALLEL_JOBS='2',CMAKE_BUILD_TYPE='Release');configuration=['-S',str(sdk),'-B',str(build),'-G','Unix Makefiles',*[f'-D{k}={v}' for k,v in sorted(options.items())]]
 prereg=dict(kind='timelearner_portable_native_DATA_complete_Linux_SDK_build',schema_version=1,SDK_closure=newclosure,configure=configuration,build_targets=['NeuroModelerConsole','Test_PulseLib_StorageComponents'],build_parallel=2,memory_bytes=12*1024**3,minimum_free_bytes=24*1024**3,timeout_seconds=21600,first_filter='PortableNativeXml.*:NativePhysicalPortableData.*',regression_filter='NativePhysicalModelData.*:NativePhysicalDataConversion.*:NativePhysicalThresholdCandidate.*:TimeLearnerModelArchive.*',no_current_experiment_runtime_update=True,no_native_scientific_training=True,full_cross_compiler_and_actual_GCC_MSVC_primary_acceptance_pending=True,scientific_verdict=None);write(out/'preregistration.json',prereg)
 def runtime(executable,phase):
  r=dict(schema_version=2,source_closure=newclosure,executable=file_record(executable),app_ini=file_record(out/'preregistration.json'),compiler=file_record(compiler),resolved_libraries=resolved_libraries(executable),loaded_process_files=None,loader_environment={'QT_QPA_PLATFORM':'offscreen','LD_LIBRARY_PATH':str(deploy/'Lib.CMake')},build_flags=dict(phase=phase,preregistration=file_record(out/'preregistration.json')));r['runtime_identity']=runtime_content_identity(r);r['runtime_fingerprint']=digest_json(r['runtime_identity']);return r
 def run(phase,executable,args,cwd,seconds,memory=12*1024**3):
  def monitor(state):assert shutil.disk_usage(base).free>=24*1024**3,'portable_native_disk_guard'
  r=runtime(executable,phase);write(out/(phase+'-runtime.json'),r);result=execute(r,args,cwd,out/(phase+'-process'),seconds,memory_bytes=memory,tasks=256,cooperative_capture=False,monitor=monitor);write(out/(phase+'-result.json'),result);assert result['execution']=='completed' and result['returncode']==0 and result['all_processes_closed'] and result['runtime_provenance']=='loaded_files_captured',phase+'_failed';return result
 os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['LD_LIBRARY_PATH']=str(deploy/'Lib.CMake');os.environ.pop('LD_PRELOAD',None)
 run('configure',cmake,configuration,base,1200)
 run('build',cmake,['--build',str(build),'--target','NeuroModelerConsole','Test_PulseLib_StorageComponents','--parallel','2'],base,18000)
 binary=deploy/'Test_PulseLib_StorageComponents';assert binary.is_file();exe=deploy/'NeuroModelerConsole';assert exe.is_file();write(out/'targets.json',{p.name:file_record(p) for p in [binary,exe]})
 expected_new=['PortableNativeXml.KnownScalarSpellingsMatchInAllThreeTypeAttributes','PortableNativeXml.NativeScalarSerializationMatchesOtherCompilerSpellingWithoutMutation','PortableNativeXml.TypesValuesDimensionsClassesLinksAndUnknownAttributesStayDistinct','PortableNativeXml.AttributeOrderIsImmaterialButTextAndMixedContentRemainExact',*['NativePhysicalPortableData.'+x for x in ['ClassicN0ImportsConvertedAndThresholdDataWithOtherCompilerSpellings','ClassicN1ImportsConvertedAndThresholdDataWithOtherCompilerSpellings','BranchN0ImportsConvertedAndThresholdDataWithOtherCompilerSpellings','BranchN1ImportsConvertedAndThresholdDataWithOtherCompilerSpellings','ResignedDifferentXmlTypesAreRejectedInGraphAndStorageImages','OriginalArchiveAndXmlDigestsRemainMandatory']]]
 def check_suite(phase,selection,expected=None):
  run(phase+'-list',binary,['--gtest_list_tests','--gtest_filter='+selection],deploy,600,8*1024**3);names=[];suite=''
  for line in (out/(phase+'-list-process/stdout.log')).read_text().splitlines():
   if not line.strip() or line.startswith(('Running main','Note:')):continue
   value=line.split('#',1)[0].strip()
   if not line.startswith(' ') and value.endswith('.'):suite=value
   elif line.startswith('  ') and suite:names.append(suite+value)
  assert names and len(names)==len(set(names)),phase+'_inventory'
  if expected is not None:assert set(names)==set(expected),phase+'_declared_case_mismatch'
  write(out/(phase+'-expected.json'),names);xml=out/(phase+'.xml');run(phase,binary,['--gtest_filter='+selection,'--gtest_output=xml:'+str(xml)],deploy,3600,8*1024**3);document=ET.parse(xml).getroot();cases=list(document.iter('testcase'));assert len(cases)==len(names) and {x.attrib['classname']+'.'+x.attrib['name'] for x in cases}==set(names);assert all(not any(x.tag in ['failure','error','skipped'] for x in c) and c.attrib.get('status')=='run' and c.attrib.get('result','completed')=='completed' for c in cases);return dict(tests=len(cases),failures=0,skips=0,expected_tests=names)
 result_new=check_suite('portable10',prereg['first_filter'],expected_new);write(out/'new-tests-accepted.json',result_new);regressions=check_suite('archive-regression',prereg['regression_filter']);write(out/'regression-tests-accepted.json',regressions);write(out/'source-snapshot-after.json',_source_snapshot(sdk,head));assert closure(old)==before;write(out/'unchanged-old-SDK-after.json',closure(old));files={}
 for p in out.rglob('*'):
  if p.is_file() and not p.is_symlink() and p!=out/'worker.log':files[p.relative_to(out).as_posix()]=p
 for p in [binary,exe,deploy/'NeuroModelerConsole.ini',build/'CMakeCache.txt',build/'compile_commands.json']:
  assert p.is_file();files['build-and-runtime/'+p.name]=p
 for name in records:files['Git-sources/'+name]=inputs/name
 files['coordinator.py']=Path(__file__)
 for phase in ['configure','build','portable10-list','portable10','archive-regression-list','archive-regression']:
  for r in load(out/(phase+'-process/loaded-files.json')):
   p=Path(r['path']);assert file_record(p)==r;files['actual-loaded-bytes/'+r['sha256']]=p
 packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);write(out/'producer-result.json',dict(kind='timelearner_portable_native_DATA_Linux_SDK_and_tests_preparation',schema_version=1,SDK_closure=newclosure,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],objects={n:file_record(out/'packed'/n) for n in ['bundle.json','primary.tar.xz']},full_SDK_targets_built=True,new_tests=result_new,archive_regressions=regressions,all_process_groups_closed=True,all_actual_loaded_file_bytes_included=True,old_experiment_SDK_unchanged=True,actual_cross_compiler_DATA_transfer_pending=True,independent_restoration_pending=True,scientific_verdict=None));write(out/'terminal.json',dict(execution='completed',built=True,new_tests=result_new['tests'],regressions=regressions['tests'],failures=0,skips=0,publication_pending=True))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));traceback.print_exc();raise
