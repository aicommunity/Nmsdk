from pathlib import Path
import hashlib,importlib.util,json,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');sdk=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(sdk));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
observer=b/'controls/windows-process-lifetime-ab-dn16/candidate.py';assert file_record(observer)['sha256']=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476';name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';spec=importlib.util.spec_from_file_location(name,observer);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel()
try:
 control=b/'controls/dimension-lifecycle-native-dn31';native=b/'jobs/native-dimension-lifecycle-closure-dn31';assert not live(api,k,json.loads((control/'owner.json').read_bytes()))
 assert all(not live(api,k,json.loads(p.read_bytes()))for p in native.rglob('owned-process.json'))
 gate=json.loads((native/'gate-result.json').read_bytes());assert gate['validity']=='valid'and gate['inventory']['expected']==gate['inventory']['observed']==50 and not gate['inventory']['failed_test_ids']
 files={}
 for root in [control,native,b/'controls/dimension-lifecycle-native-dn22',b/'controls/classic-third-pulse-sensitivity-dn23']:
  for p in root.rglob('*'):
   if '.git'in p.relative_to(root).parts:continue
   assert not p.is_symlink()and not p.is_junction()
   if p.is_file():files[root.relative_to(b).as_posix()+'/'+p.relative_to(root).as_posix()]=p
 code=sdk/'Tests/Integration/Libraries/Test_PulseLib_NativeModelEditor.cpp';assert file_record(code)['sha256']=='3fe83230b9675969ac995127c7df808a2eca889eb0e1ca8725a07285aed5b755';files['source/Test_PulseLib_NativeModelEditor.cpp']=code
 total=sum(p.stat().st_size for p in files.values())
 if total>128*1024**2:print(json.dumps(dict(needs_detached_pack=True,source_bytes=total,members=len(files),native50_passed=True,archive_complete=False)))
 else:
  out=b/'controls/native50-archive-dn52';assert not out.exists();out.mkdir();bundle=create_native_bundle(files,out/'package',dictionary_bytes=8*1024**2,deduplicate_content=True)
  result=dict(kind='timelearner_native50_closed_primary_archive',schema_version=1,primary=file_record(out/'package/primary.tar.xz'),bundle=file_record(out/'package/bundle.json'),members=len(files),expanded_bytes=total,native_sdk_root='891a75b39b2b020025aedc7e6158f89fd2f25ed2',native50_passed=True,original_setup_failures_preserved=True,new_native_execution=False,full_stage4_accepted=False,scientific_verdict=None);(out/'terminal.json').write_bytes((json.dumps(result,indent=2)+'\n').encode());print(json.dumps(result))
except BaseException as error:print(json.dumps(dict(operation_error=str(error),traceback=traceback.format_exc())))