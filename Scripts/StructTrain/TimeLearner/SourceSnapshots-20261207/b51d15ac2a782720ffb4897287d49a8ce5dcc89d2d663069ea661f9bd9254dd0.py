from pathlib import Path
import sys,os,json,hashlib,subprocess,shutil,time,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;base=Path('D:/Projects/TimeLearnerWorker');out=base/'jobs/classic-count8-fourth-pulse-primary-fr623';out.mkdir();log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log;actor=base/'source-current-actor-fr581';sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot

def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
def git(path,*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(path),*args],creationflags=subprocess.CREATE_NO_WINDOW)
def capture(label):
 h=k.OpenProcess(0x101410,False,os.getpid());assert h
 try:rows=[file_record(p)for p in api.modules(h)]
 finally:k.CloseHandle(h)
 folder=out/'actual-reader-loaded-bytes';folder.mkdir(exist_ok=True)
 for r in rows:
  assert file_record(Path(r['path']))==r;target=folder/r['sha256']
  if not target.exists():shutil.copyfile(r['path'],target)
  actual=file_record(target);assert(actual['size'],actual['sha256'])==(r['size'],r['sha256'])
 write(out/(label+'-loaded-files.json'),rows)
try:
 api,k=_kernel();h=k.OpenProcess(0x101410,False,os.getpid());assert h
 try:write(out/'owner.json',dict(pid=os.getpid(),**api.identity(h)))
 finally:k.CloseHandle(h)
 bootstrap=base/'jobs/current-runtime-bootstrap-fr581';owner=base/'jobs/classic-count8-fourth-pulse-owner-fr601';evaluation=base/'jobs/classic-count8-fourth-pulse-win8-fr601';begun=time.monotonic()
 while True:
  assert time.monotonic()-begun<1800 and not(owner/'failure.json').exists()
  if(owner/'terminal.json').is_file():
   identity=dict(load(owner/'owner.json'),executable=sys.executable)
   if not live(api,k,identity):break
  time.sleep(5)
 terminal=load(owner/'terminal.json');assert terminal['validity']=='valid'and terminal['observations']==8 and terminal['previously_seen_target']and terminal['new_negative_patterns']==7 and not terminal['new_Train']and not terminal['new_calibration'];runtime=load(bootstrap/'runtime.json');sdk=Path(runtime['windows_source_root']);controls=dict(bootstrap=base/'controls/current-runtime-bootstrap-fr581',owner=base/'controls/classic-count8-fourth-pulse-owner-fr601',native=base/'controls/classic-count8-fourth-pulse-win8-fr601',publisher=c);scopes=[actor,*controls.values(),*[sdk if r=='root'else sdk/r for r in runtime['source_closure']]];start=int(os.environ.get('GIT_CONFIG_COUNT','0'))
 for i,path in enumerate(scopes,start):os.environ['GIT_CONFIG_KEY_'+str(i)]='safe.directory';os.environ['GIT_CONFIG_VALUE_'+str(i)]=path.absolute().as_posix()
 os.environ['GIT_CONFIG_COUNT']=str(start+len(scopes));before=_source_snapshot(actor,'4f6d79606288332816d2e7fb50f756e56662f9cd');write(out/'source-before.json',before);capture('before');assert source_closure(sdk)==runtime['source_closure'];assert load(bootstrap/'old-SDK-before.json')==load(bootstrap/'old-SDK-after.json');assert load(bootstrap/'terminal.json')['native_CLI_passed'];process=load(evaluation/'process-result.json');assert process['all_processes_closed']and process['returncode']==0 and process['runtime_provenance']=='loaded_files_captured'and not live(api,k,load(evaluation/'process/owned-process.json'));spec=load(controls['native']/'specification.json');inputs=Path(spec['inputs']);model=load(inputs/'model.json');envelope=load(inputs/'native-job-source.json');job=dict(envelope['job'],source_model_data=model);audit=audit_execution('physical-model-evaluate',evaluation/'native',job,(model,));assert audit['frozen_model_verified']and len(audit['metrics']['trials'])==8 and all(audit['metrics']['pooled_counts'][key]==value for key,value in dict(TP=1,FP=0,FN=0,TN=7).items());write(out/'native-audit.json',audit)
 roots=dict(bootstrap=bootstrap,owner=owner,native=evaluation,inputs=inputs);files={}
 for label,folder in roots.items():
  for path in folder.rglob('*'):
   relative=path.relative_to(folder)
   if any(v in ['restored','package','.git']for v in relative.parts):continue
   assert not path.is_symlink()and not path.is_junction()
   if path.is_file():files[label+'/'+relative.as_posix()]=path
 loaded=load(evaluation/'process/loaded-files.json');assert loaded
 for row in loaded:
  path=Path(row['path']);assert file_record(path)==row;files['actual-native-loaded-bytes/'+row['sha256']]=path
 control_rows=[]
 for label,directory in controls.items():
  commit=git(directory,'rev-parse','HEAD').decode().strip();bundle=out/(label+'-controls.bundle');subprocess.run(['git','-C',str(directory),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);files['control-bundles/'+label+'.bundle']=bundle
  for raw in git(directory,'ls-files','-z').split(b'\0'):
   if raw:
    name=raw.decode();assert(directory/name).read_bytes()==git(directory,'show','HEAD:'+name);files['controls/'+label+'/'+name]=directory/name
  control_rows.append(dict(role=label,commit=commit))
 for path in (actor/'Scripts/StructTrain/TimeLearner').glob('*.py'):files['reader-code/'+path.name]=path
 files['runtime/deployed.ini']=Path(runtime['app_ini']['path']);assert file_record(files['runtime/deployed.ini'])==runtime['app_ini'];files['runtime/compiler-origin.exe']=Path(runtime['compiler']['path']);assert file_record(files['runtime/compiler-origin.exe'])==runtime['compiler'];assert _source_snapshot(actor,'4f6d79606288332816d2e7fb50f756e56662f9cd')==before and source_closure(sdk)==runtime['source_closure'];write(out/'source-after.json',before);capture('after');write(out/'analysis.json',dict(kind='actual_Win8_Classic_frozen_fourth_pulse8',schema_version=1,controls=control_rows,current_source_closure=runtime['source_closure'],native_loaded_files=len(loaded),native_actual_bytes_preserved=True,counts=audit['metrics']['pooled_counts'],model_revision=model['model_revision'],model_document_sha256=model['sha256'],runtime_fingerprint=runtime['runtime_fingerprint'],old_SDK_unchanged=True,new_build_performed=False,new_Train=False,new_calibration=False,fourth_pulse_ms=[320,360,400,440,480,520,560,640],fixed_first_three_ms=[0,80,240],target_position=4,previously_seen_positive=True,new_negative_patterns=7,qualified_original_control=load(controls['owner']/'request.json')['qualified_control'],source_origin_catalog=load(controls['bootstrap']/'request.json')['catalog'],source_control_catalog=dict(relative_path='experiments/2026-11-27/Windows8-current-runtime-Classic-control8-primary-fr598.json',bytes=4689,sha256='2260b0233b168b20258e2252e2d78eaec90ae918a4719b7d535626e5184520bd'),full_independent_readback_pending=True,scientific_verdict=None))
 for path in out.rglob('*'):
  if path.is_file()and path!=out/'worker.log':files['publisher/'+path.relative_to(out).as_posix()]=path
 assert sum(path.stat().st_size for path in files.values())<4*1024**3;packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);nas=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');marker=load(nas/'archive.root.json');assert marker['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive';catalog=dict(kind='actual_Windows8_frozen_Classic_fourth_pulse8_complete_primary',schema_version=1,objects={name:store(out/'packed'/name,nas)for name in ['bundle.json','primary.tar.xz']},members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],analysis=load(out/'analysis.json'),independent_readback_pending=True,auxiliary_old_bootstrap_CLI_loaded_maps_only_as_originally_recorded=True,no_reattestation_of_old_process_ownership=True,scientific_verdict=None);target=nas/'experiments/2026-11-27/Windows8-Classic-Count8-fourth-pulse8-primary-fr623.json';assert not target.exists();raw=(json.dumps(catalog,indent=2)+'\n').encode();target.write_bytes(raw);assert target.read_bytes()==raw;write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=dict(path=str(target),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),members=len(packed['members'])))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
