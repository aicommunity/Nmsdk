from pathlib import Path
import os,sys,json,traceback,xml.etree.ElementTree as ET
sys.dont_write_bytecode=True
base=Path('/media/user/Data/TimeLearnerRefactor');actor=base/'source-fourth-prefix-analysis-m40-fq9';sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
out=base/'readbacks/portable-data-native-regression-fr54';out.mkdir();log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
old=base/'readbacks/portable-data-native-fr27';deploy=base/'runtime-portable-data-native-fr27';sdk=base/'source-portable-data-native-fr27';head='e7841a0765e0b92879414237db8fd15e086d2feb'
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),invocation_id=os.environ.get('INVOCATION_ID')))
 assert load(old/'build-result.json')['returncode']==0 and load(old/'build-result.json')['all_processes_closed']
 assert load(old/'failure.json')['error']=='portable10-list_failed'
 source_before=_source_snapshot(sdk,head);write(out/'source-before.json',source_before)
 target_records=load(old/'targets.json');binary=deploy/'Test_PulseLib_StorageComponents'
 assert file_record(binary)==target_records[binary.name]
 expected=['PortableNativeXml.KnownScalarSpellingsMatchInAllThreeTypeAttributes','PortableNativeXml.NativeScalarSerializationMatchesOtherCompilerSpellingWithoutMutation','PortableNativeXml.TypesValuesDimensionsClassesLinksAndUnknownAttributesStayDistinct','PortableNativeXml.AttributeOrderIsImmaterialButTextAndMixedContentRemainExact',*['NativePhysicalPortableData.'+x for x in ['ClassicN0ImportsConvertedAndThresholdDataWithOtherCompilerSpellings','ClassicN1ImportsConvertedAndThresholdDataWithOtherCompilerSpellings','BranchN0ImportsConvertedAndThresholdDataWithOtherCompilerSpellings','BranchN1ImportsConvertedAndThresholdDataWithOtherCompilerSpellings','ResignedDifferentXmlTypesAreRejectedInGraphAndStorageImages','OriginalArchiveAndXmlDigestsRemainMandatory']]]
 prereg=dict(kind='timelearner_portable_native_tests_retry',schema_version=1,source_commit=head,unchanged_built_executable=target_records[binary.name],previous_attempt=old.as_posix(),previous_failure='short_test_listing_completed_without_loaded_mapping_capture',cooperative_capture=True,expected_new_tests=expected,regression_filter='NativePhysicalModelData.*:NativePhysicalDataConversion.*:NativePhysicalThresholdCandidate.*:TimeLearnerModelArchive.*',no_rebuild=True,no_scientific_runtime_update=True,actual_cross_compiler_transfer_pending=True,scientific_verdict=None);write(out/'preregistration.json',prereg)
 os.environ['QT_QPA_PLATFORM']='offscreen';os.environ['LD_LIBRARY_PATH']=str(deploy/'Lib.CMake');os.environ.pop('LD_PRELOAD',None)
 def run(phase,args):
  runtime=dict(schema_version=2,source_closure=load(old/'SDK-closure.json'),executable=file_record(binary),app_ini=file_record(out/'preregistration.json'),compiler=load(old/'portable10-list-runtime.json')['compiler'],resolved_libraries=resolved_libraries(binary),loaded_process_files=None,loader_environment={'QT_QPA_PLATFORM':'offscreen','LD_LIBRARY_PATH':str(deploy/'Lib.CMake')},build_flags={'phase':phase,'cooperative_capture':True});runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(out/(phase+'-runtime.json'),runtime)
  result=execute(runtime,args,deploy,out/(phase+'-process'),3600,memory_bytes=8*1024**3,tasks=128,cooperative_capture=True);write(out/(phase+'-result.json'),result)
  assert result['execution']=='completed'and result['returncode']==0 and result['all_processes_closed']and result['runtime_provenance']=='loaded_files_captured',phase+'_failed'
 def suite(phase,selection,expected_names=None):
  run(phase+'-list',['--gtest_list_tests','--gtest_filter='+selection]);names=[];prefix=''
  for line in (out/(phase+'-list-process/stdout.log')).read_text().splitlines():
   if not line.strip()or line.startswith(('Running main','Note:')):continue
   value=line.split('#',1)[0].strip()
   if not line.startswith(' ')and value.endswith('.'):prefix=value
   elif line.startswith('  ')and prefix:names.append(prefix+value)
  assert names and len(names)==len(set(names))
  if expected_names is not None:assert set(names)==set(expected_names)
  write(out/(phase+'-expected.json'),names);xml=out/(phase+'.xml');run(phase,['--gtest_filter='+selection,'--gtest_output=xml:'+str(xml)])
  cases=list(ET.parse(xml).getroot().iter('testcase'));assert len(cases)==len(names)and{x.attrib['classname']+'.'+x.attrib['name']for x in cases}==set(names)
  assert all(c.attrib.get('status')=='run'and c.attrib.get('result','completed')=='completed'and not any(x.tag in ['failure','error','skipped']for x in c)for c in cases)
  result=dict(tests=len(cases),failures=0,skips=0,expected_tests=names);write(out/(phase+'-accepted.json'),result);return result
 new=load(base/'readbacks/portable-data-native-tests-fr46/portable10-accepted.json');prior=base/'readbacks/portable-data-native-tests-fr46';expected_reg=load(prior/'archive-regression-expected.json');assert expected_reg.count('TimeLearnerModelArchive.FreshProcessImport')==1;expected_reg.remove('TimeLearnerModelArchive.FreshProcessImport');write(out/'regression-role-declaration.json',dict(previous_failure=file_record(prior/'failure.json'),child_role='TimeLearnerModelArchive.FreshProcessImport',reason='requires parent-supplied archive; executed inside substantive fresh-process parent controls',expected_top_level_cases=expected_reg,previous_top_level_helper_skip_retained=True));reg=suite('archive-regression',prereg['regression_filter']+'-TimeLearnerModelArchive.FreshProcessImport',expected_reg);assert _source_snapshot(sdk,head)==source_before and file_record(binary)==target_records[binary.name]
 write(out/'terminal.json',dict(execution='completed',new_tests=new,regressions=reg,all_native_groups_closed=True,source_and_runtime_unchanged=True,independent_restoration_pending=True,actual_cross_compiler_transfer_pending=True,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));traceback.print_exc();raise
