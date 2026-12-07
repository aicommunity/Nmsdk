from pathlib import Path
import sys,os,json,hashlib,subprocess,shutil,traceback,ctypes,datetime
sys.dont_write_bytecode=True;base=Path('C:/Projects/TimeLearnerWorker');c=Path(__file__).resolve().parent;out=base/'jobs/runtime-export-win8-fr579';out.mkdir();log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log;actor=base/'source-archived-repeat-fr283';sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
def git(where,*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(where),*args],creationflags=subprocess.CREATE_NO_WINDOW)
try:
 k=ctypes.WinDLL('kernel32',use_last_error=True);k.GetCurrentProcess.restype=ctypes.c_void_p;k.GetProcessTimes.argtypes=[ctypes.c_void_p]+[ctypes.POINTER(ctypes.c_ulonglong)]*4;t=[ctypes.c_ulonglong()for _ in range(4)];assert k.GetProcessTimes(k.GetCurrentProcess(),*[ctypes.byref(v)for v in t]);write(out/'owner.json',dict(pid=os.getpid(),creation_filetime=str(t[0].value)))
 nas=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');marker=load(nas/'archive.root.json');assert marker['kind']=='nmsdk_structtrain_external_experiment_archive'and marker['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive';runtime_path=base/'controls/classic-repaired-cap24-win14-fr395/runtime.json';runtime=load(runtime_path);assert runtime['executable']['sha256']=='e315c36e7f5a69c539c5ed95da872c174c49660d52ca679d778f2f736d7c84af'and runtime['runtime_fingerprint']=='4dca686197bd024f08363dc8dc57956028a2a9f2d73713121f5005e8e81d30e4';sdk=Path(runtime['windows_source_root']);scopes=[c,*[sdk if name=='root'else sdk/name for name in runtime['source_closure']]];inherited=int(os.environ.get('GIT_CONFIG_COUNT','0'))
 for i,path in enumerate(scopes,inherited):os.environ['GIT_CONFIG_KEY_'+str(i)]='safe.directory';os.environ['GIT_CONFIG_VALUE_'+str(i)]=path.resolve(strict=True).as_posix()
 os.environ['GIT_CONFIG_COUNT']=str(inherited+len(scopes));write(out/'Git-reader-scope.json',dict(scope='this exporter process and children only',trusted_frozen_project_paths=[str(v)for v in scopes],global_configuration_changed=False,wildcard_trust=False));closure=source_closure(sdk);assert closure==runtime['source_closure']and closure['root']['head']=='cde0b851a3c156b3c31e6dbadc27b320de9a3884';runtime_root=Path(runtime['executable']['path']).parent
 included=[p for p in runtime_root.iterdir()if p.is_file()];assert included and all(p.suffix.lower()not in['.lib','.pdb']for p in included);records={p.name:dict(bytes=p.stat().st_size,sha256=file_record(p)['sha256'])for p in included};assert len(records)<100
 for r in[runtime['executable'],runtime['app_ini'],*runtime['resolved_libraries']]:
  p=Path(r['path']);assert file_record(p)==r and p.parent==runtime_root and p.name in records
 compiler=Path(runtime['compiler']['path']);assert file_record(compiler)==runtime['compiler'];namespace={};repos=[]
 for relative,state in closure.items():
  directory=sdk if relative=='root'else sdk/relative;head=state['head'];assert git(directory,'rev-parse','HEAD').decode().strip()==head;paths=[]
  for raw in git(directory,'ls-files','-s','-z').split(b'\0'):
   if not raw:continue
   metadata,name=raw.split(b'\t',1)
   if metadata.split()[0]==b'160000':continue
   name=name.decode();p=directory/name
   if not p.is_file():continue
   assert not p.is_symlink();paths.append('/'+name);key=p.relative_to(sdk).as_posix();record=file_record(p);namespace[key]=dict(bytes=record['size'],sha256=record['sha256'])
  repos.append(dict(relative=relative,head=head,sparse_paths=sorted(paths)))
 assert len(repos)==8 and len(namespace)>1000;inventory=dict(kind='actual_current_win14_runtime_and_Git_source_namespace_for_win8',schema_version=1,origin_source_closure=closure,origin_source=str(sdk),origin_runtime_root=str(runtime_root),runtime_inventory=records,included_runtime_files=sorted(records),repositories=repos,source_namespace=namespace,origin_runtime_fingerprint=runtime['runtime_fingerprint'],new_build_performed=False,new_native_experiment=False,excluded_build_directory='Lib.CMake');write(out/'origin-inventory.json',inventory);write(out/'origin-runtime.json',runtime);files={'origin-inventory.json':out/'origin-inventory.json','origin-runtime.json':out/'origin-runtime.json','compiler-origin/cl.exe':compiler}
 for p in included:files['runtime/'+p.name]=p
 for name in['failure.json']:
  files['previous-refused-export/'+name]=base/'jobs/runtime-export-win8-fr572'/name
 files['previous-Git-context-failure/failure.json']=base/'jobs/runtime-export-win8-fr573/failure.json'
 files['previous-Git-context-failure/result.json']=base/'controls/runtime-export-context-fr574/result.json'
 files['previous-explicit-stdio/failure.json']=base/'jobs/runtime-export-win8-fr578/failure.json'
 files['previous-explicit-stdio/git-stderr.log']=base/'controls/runtime-export-win8-fr578/launch-stderr.log'
 files['exporter-Git-reader-scope.json']=out/'Git-reader-scope.json'
 for name in['worker.py','request.json']:
  files['previous-refused-export/'+name]=base/'controls/runtime-export-win8-fr572'/name
 for name in['worker.py','request.json','.gitattributes']:assert(c/name).read_bytes()==git(c,'show','HEAD:'+name);files['controls/'+name]=c/name
 controlbundle=out/'controls.bundle';subprocess.run(['git','-C',str(c),'bundle','create',str(controlbundle),'HEAD'],check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);files['controls.bundle']=controlbundle;packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);assert source_closure(sdk)==closure
 for name,r in records.items():actual=file_record(runtime_root/name);assert(actual['size'],actual['sha256'])==(r['bytes'],r['sha256'])
 catalog=dict(kind='current_Windows14_runtime_subset_for_Windows8',schema_version=1,objects={name:store(out/'packed'/name,nas)for name in['bundle.json','primary.tar.xz']},members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],runtime_files=len(records),source_namespace_files=len(namespace),source_closure=closure,origin_runtime_fingerprint=runtime['runtime_fingerprint'],origin_executable=runtime['executable'],controls_commit=git(c,'rev-parse','HEAD').decode().strip(),no_rebuild=True,no_model_calculation=True,Win14_active_Train_unchanged=True,Win8_admission_pending=True,auxiliary_exporter_loaded_map='unknown',scientific_verdict=None);target=nas/'experiments/2026-11-27/Windows14-current-runtime-for-Win8-fr579.json';assert not target.exists();raw=(json.dumps(catalog,indent=2)+'\n').encode();target.write_bytes(raw);assert target.read_bytes()==raw;write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=dict(path=str(target),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),runtime_files=len(records),source_namespace_files=len(namespace),members=len(packed['members'])))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
