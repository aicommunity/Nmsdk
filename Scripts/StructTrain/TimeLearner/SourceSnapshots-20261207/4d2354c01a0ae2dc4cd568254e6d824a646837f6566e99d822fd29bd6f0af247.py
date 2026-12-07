from pathlib import Path
import os,sys,json,traceback
sys.dont_write_bytecode=True;base=Path('/media/user/Data/TimeLearnerRefactor');actor=base/'source-fourth-prefix-analysis-m40-fq9';sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
nas=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');out=nas/'operations/timelearner/Portable-native-Linux-observed-fr77';out.mkdir();log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),invocation_id=os.environ.get('INVOCATION_ID')))
 scopes=['portable-data-native-fr27','portable-data-native-tests-fr46','portable-data-native-regression-fr54','portable-native-fresh-process-fr61','original-Windows-DATA-import-fr64','native-image-rest-AB-fr67','native-image-rest-fresh-single-fr75','direct-import-diagnostic-fr72','original-msvc-native-reconversion-fr72','original-msvc-native-reconversion-fr72-inputs'];files={};loaded=[];processes=[];aliases=[]
 for scope in scopes:
  folder=base/'readbacks'/scope;assert folder.is_dir()
  for p in folder.rglob('*'):
   if p.is_symlink():
    link=p.readlink();target=p.resolve(strict=True);assert p.name=='NeuroModeler.INFO'and not link.is_absolute()and link.parent==Path('.')and target.parent==p.parent and target.is_file()and not target.is_symlink();aliases.append(dict(logical_member='scopes/'+scope+'/'+p.relative_to(folder).as_posix(),original_link=str(link),verified_target=file_record(target),restoration='explicit regular glog alias bytes'))
   if p.is_file():files['scopes/'+scope+'/'+p.relative_to(folder).as_posix()]=p
   if p.is_file()and p.name.endswith('result.json'):
    try:v=load(p)
    except (ValueError,UnicodeDecodeError):continue
    if v.get('kind')=='timelearner_process_result':assert v['all_processes_closed'];processes.append(dict(record=file_record(p),execution=v['execution'],returncode=v['returncode'],runtime_provenance=v['runtime_provenance']))
   if p.is_file()and p.name=='loaded-files.json':
    for r in load(p):
     f=Path(r['path']);assert file_record(f)==r;member='actual-loaded-bytes/'+r['sha256'];files[member]=f;loaded.append(dict(process_scope=scope,record=r,primary_member=member))
 controls=base/'requests/original-msvc-native-reconversion-fr72'
 for p in controls.rglob('*'):
  if p.is_file():files['controls/original-msvc-native-reconversion-fr72/'+p.relative_to(controls).as_posix()]=p
 for p in(base/'portable-data-native-inputs-fr26').iterdir():
  if p.is_file():files['source-bundles-and-coordinators/'+p.name]=p
 deploy=base/'runtime-portable-data-native-fr27'
 for n in ['NeuroModelerConsole','NeuroModelerConsole.ini','Test_PulseLib_StorageComponents']:files['runtime/'+n]=deploy/n
 build=base/'build-portable-data-native-fr27'
 for n in ['CMakeCache.txt','compile_commands.json']:files['build/'+n]=build/n
 write(out/'glog-aliases.json',aliases);files['glog-aliases.json']=out/'glog-aliases.json';files['previous-collector-failure.json']=nas/'operations/timelearner/Portable-native-Linux-observed-fr74/failure.json'
 write(out/'loaded-files-inventory.json',loaded);write(out/'closed-process-results.json',processes);files['loaded-files-inventory.json']=out/'loaded-files-inventory.json';files['closed-process-results.json']=out/'closed-process-results.json';files['collector.py']=Path(__file__)
 assert len(processes)>=10 and sum(p.stat().st_size for p in files.values())<=8*1024**3
 packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);objects={n:store(out/'packed'/n,nas)for n in ['bundle.json','primary.tar.xz']};new=load(base/'readbacks/portable-data-native-tests-fr46/portable10-accepted.json');reg=load(base/'readbacks/portable-data-native-regression-fr54/terminal.json')['regressions'];ab=load(base/'readbacks/native-image-rest-AB-fr67/terminal.json');catalog=nas/'experiments/2026-11-27/Portable-native-Linux-observed-gates-fr77.json';write(catalog,dict(kind='timelearner_portable_native_Linux_observed_positive_and_negative_gates',schema_version=1,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],objects=objects,root_commit='e7841a0765e0b92879414237db8fd15e086d2feb',PulseLib_commit='aba86b92f861b6b7c8d6fc1435c76a5a64c076df',Rdk_commit='6d28da665e769da2c67f3535c236fdd76f100fdd',full_SDK_build_completed=True,new_tests=new,archive_regressions=reg,fresh_process_parent_tests=dict(total=16,passed=14,failed=['NativeImageRestSnapshot.RepeatedArchiveAndPoolReuseAt2000','NativeImageRestSnapshot.RepeatedArchiveAndPoolReuseAt20000']),old_new_image_rest_AB=[dict(case=x['case'],cases=x['cases'],passed=x['passed'],failed=x['failed'])for x in ab['observations']],fresh_single_frequency_checks=load(base/'readbacks/native-image-rest-fresh-single-fr75/terminal.json')['observations'],original_MSVC_DATA2_direct_import=dict(execution='process_error',returncode=2,reason='physical_model_native_conversion_mismatch',complete_observations=0),original_DATA1_reconversion_diagnostic=dict(execution='not_started',reason='reservation_capacity_exhausted'),all_recorded_native_process_groups_closed=True,all_actual_loaded_file_bytes_preserved=True,candidate_accepted=False,independent_restoration_pending=True,scientific_verdict=None));write(out/'terminal.json',dict(execution='completed',catalog=file_record(catalog),candidate_accepted=False,independent_restoration_pending=True))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));traceback.print_exc();raise
