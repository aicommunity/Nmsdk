from pathlib import Path
import os,sys,json,subprocess,time,shutil,re,traceback
sys.dont_write_bytecode=True;source=Path('/home/user/Nmsdk');sys.path.insert(0,str(source));out=Path('/home/user/Nmsdk-experiments/Structured-native-runtime-jump12-fr186');build=Path('/home/user/Nmsdk-builds/structured-types-native-fr168');deploy=build/'runtime';out.mkdir();log=(out/'coordinator.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),invocation_id=os.environ.get('INVOCATION_ID')));owner=load(build/'owner.json');begun=time.monotonic()
 while True:
  assert time.monotonic()-begun<36000 and not(out/'cancel.request').exists(),'runtime_collection_wait_budget_or_cancel'
  try:live=Path('/proc/sys/kernel/random/boot_id').read_text().strip()==owner['boot_id']and Path('/proc',str(owner['pid']),'stat').read_text().rsplit(')',1)[1].split()[19]==owner['start_ticks']
  except(FileNotFoundError,ProcessLookupError):live=False
  if not live:
   terminal=load(build/'terminal.json');assert terminal['execution']=='completed'and terminal['new_tests']==16 and terminal['failures']==0 and terminal['skips']==0;break
  pending=out/'waiting.pending';pending.write_text(json.dumps(dict(waiting_for='exact_CPP_build_tests_and_primary_collector_closed',build_owner_live=live))+'\n');os.replace(pending,out/'waiting.json');time.sleep(30)
 assert shutil.disk_usage(out).free>=40*1024**3;closure=source_closure(source);assert closure==load(build/'SDK-closure.json')and closure['root']['head']=='eab050bdaa969bc9fdfd36e0a4e6f33cad0e1c2c';assert load(build/'new-tests-accepted.json')['tests']==16 and load(build/'regression-tests-accepted.json')['failures']==0
 files={};targets=load(build/'targets.json')
 for name in ['NeuroModelerConsole','Test_PulseLib_StorageComponents']:
  assert file_record(deploy/name)==targets[name];files['runtime/'+name]=deploy/name
 files['runtime/NeuroModelerConsole.ini']=deploy/'NeuroModelerConsole.ini'
 for name in ['SDK-closure.json','targets.json','new-tests-accepted.json','regression-tests-accepted.json','preregistration.json','build-runtime.json','build-result.json','terminal.json','source-switch.json']:
  files['build-origin/'+name]=build/name
 for name in ['CMakeCache.txt','compile_commands.json']:files['build-origin/'+name]=build/'build'/name
 compiler=load(build/'build-runtime.json')['compiler'];path=Path(compiler['path']);assert file_record(path)==compiler;files['build-origin/compiler/'+path.name]=path
 excluded={'libc.so.6','libm.so.6','libpthread.so.0','libdl.so.2','librt.so.1','libresolv.so.2','ld-linux-x86-64.so.2','libutil.so.1','libanl.so.1'};dependencies={};system_core=[]
 plugins=[Path('/usr/lib/x86_64-linux-gnu/qt6/plugins/platforms/libqoffscreen.so')];plugins=[p for p in plugins if p.is_file()]
 for binary in [deploy/'NeuroModelerConsole',deploy/'Test_PulseLib_StorageComponents',*plugins]:
  response=subprocess.run(['ldd',str(binary)],capture_output=True,text=True,timeout=30,env=dict(os.environ,LD_LIBRARY_PATH=str(deploy/'Lib.CMake')));assert response.returncode==0 and 'not found'not in response.stdout
  for line in response.stdout.splitlines():
   match=re.match(r'\s*(\S+)\s+=>\s+(/\S+)\s+\(',line)
   if not match:continue
   soname,location=match.groups();record=file_record(Path(location))
   if soname in excluded:system_core.append(dict(soname=soname,source_record=record));continue
   if soname in dependencies:assert dependencies[soname]['source_record']==record
   dependencies[soname]=dict(soname=soname,source_record=record,primary_member='runtime/dependencies/'+soname);files['runtime/dependencies/'+soname]=Path(record['path'])
 for path in plugins:files['runtime/plugins/platforms/'+path.name]=path
 write(out/'deployment.json',dict(kind='timelearner_compatible_native_runtime_collection',schema_version=1,source_closure=closure,source_targets=targets,source_ini=file_record(deploy/'NeuroModelerConsole.ini'),source_compiler=compiler,dependencies=list(dependencies.values()),source_system_core_records=system_core,system_glibc_not_copied=True,target_system_core_must_be_registered_and_validated=True,resources=dict(repository='Bin',commit=closure['Bin']['head'],required_target_path='/home/user/Nmsdk/Bin'),original_build_closed=True,source_native16_passed=True,source_regressions=load(build/'regression-tests-accepted.json')['tests'],no_build_objects_or_caches_included=True,target_native_validation_pending=True,scientific_verdict=None));files['deployment.json']=out/'deployment.json';files['coordinator.py']=Path(__file__);packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True)
 assert source_closure(source)==closure and all(file_record(deploy/name)==targets[name]for name in targets);nas=Path('/mnt/nmsdk-structtrain-archive');objects={n:store(out/'packed'/n,nas)for n in ['bundle.json','primary.tar.xz']};cp=nas/'experiments/2026-11-27/Jump12-structured-native-runtime-fr186.json';write(cp,dict(kind='timelearner_structured_native_runtime_from_compatible_Linux_worker',schema_version=1,source_closure=closure,objects=objects,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],source_tests=16,source_regressions=load(build/'regression-tests-accepted.json')['tests'],source_build_and_all_tests_closed=True,target_worker='10.245.1.4',target_registration_and_native_gates_pending=True,contains_no_build_object_cache=True,new_scientific_Train=False,scientific_verdict=None));write(out/'terminal.json',dict(execution='completed',catalog=file_record(cp),members=len(packed['members']),target_validation_pending=True))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
