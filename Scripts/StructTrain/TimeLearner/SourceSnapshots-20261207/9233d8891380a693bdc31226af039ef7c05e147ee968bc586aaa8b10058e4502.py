from pathlib import Path
import sys,os,json,hashlib,subprocess,shutil,time,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;base=Path('C:/Projects/TimeLearnerWorker');out=base/'jobs/classic-cap24-closed-primary-fr650';out.mkdir();log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log;actor=base/'source-archived-repeat-fr283';sys.path.insert(0,str(actor))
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
 api,k=_kernel();write(out/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())));root=base/'jobs/classic-repaired-cap24-win14-fr395';audited=base/'jobs/classic-cap24-full-audit-fr629';controls=dict(training=base/'controls/classic-repaired-cap24-win14-fr395',audit=base/'controls/classic-cap24-full-audit-fr629',publisher=c);before=_source_snapshot(actor,'109c2ca194ce80df7d3bf8ffa0a156e9d6e29e52');write(out/'source-before.json',before);capture('before');assert load(root/'train/process/result.json')['all_processes_closed']and not live(api,k,load(root/'train/process/owned-process.json'));assert load(audited/'terminal.json')['validity']=='valid'and load(audited/'process-result.json')['all_processes_closed'];assert not live(api,k,load(audited/'owner.json'))and not live(api,k,load(audited/'process/owned-process.json'));assert load(audited/'source-before.json')==load(audited/'source-after.json');checked=load(audited/'worker-terminal.json');assert file_record(Path(checked['full_primary_audit']['path']))==checked['full_primary_audit'];assert file_record(Path(checked['compact']['path']))==checked['compact'];projection=checked['physical_projection'];assert file_record(Path(projection['source']['path']))==projection['source']and file_record(Path(projection['output']['path']))==projection['output'];assert checked['training_outcome']=='budget_exhausted'and not checked['completed_boundary']and not checked['classification_performed'];audit=load(audited/'full-primary-audit.json');assert audit['training_audit']['model_revision']==projection['model_revision']and audit['training_outcome']=='budget_exhausted'and audit['completed_boundary']is False;runtime=load(controls['training']/'runtime.json');assert source_closure(Path(runtime['windows_source_root']))==runtime['source_closure'];files={}
 for label,folder in [('training',root),('audit',audited)]:
  for path in folder.rglob('*'):
   if path.is_file()and not any(part in ['.git','packed']for part in path.relative_to(folder).parts):files[label+'/'+path.relative_to(folder).as_posix()]=path
 for label,folder in [('native',root/'train/process'),('audit',audited/'process')]:
  for record in load(folder/'loaded-files.json'):
   path=Path(record['path']);assert file_record(path)==record;files['actual-'+label+'-loaded-bytes/'+record['sha256']]=path
 control_rows=[]
 for label,folder in controls.items():
  commit=git(folder,'rev-parse','HEAD').decode().strip();bundle=out/(label+'-controls.bundle');subprocess.run(['git','-C',str(folder),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);files['control-bundles/'+label+'.bundle']=bundle
  for raw in git(folder,'ls-files','-z').split(b'\0'):
   if raw:
    name=raw.decode();assert(folder/name).read_bytes()==git(folder,'show','HEAD:'+name);files['controls/'+label+'/'+name]=folder/name
  control_rows.append(dict(role=label,commit=commit))
 assert _source_snapshot(actor,'109c2ca194ce80df7d3bf8ffa0a156e9d6e29e52')==before;write(out/'source-after.json',before);capture('after');write(out/'analysis.json',dict(kind='actual_closed_Windows14_Classic_cap24_full_training_and_audit',controls=control_rows,job_sha256='88328040fb5b7be7192b8398d7c35b6af02214b66b32826d92e19f47b4b1297e',training_outcome='budget_exhausted',completed_boundary=False,model_revision=projection['model_revision'],source_package=projection['source'],physical_projection=projection,actual_native_and_audit_loaded_bytes_preserved=True,training_certificate_verified=False,native_import_verified=False,classification_performed=False,new_Train=False,independent_full_history_audit_pending=True,scientific_verdict=None))
 shutil.copyfile(base/'jobs/classic-cap24-closed-primary-fr645/failure.json',out/'predecessor-fr645-failure.json')
 for path in out.rglob('*'):
  if path.is_file()and path!=out/'worker.log':files['publisher/'+path.relative_to(out).as_posix()]=path
 assert sum(path.stat().st_size for path in files.values())<8*1024**3;packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);nas=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');assert load(nas/'archive.root.json')['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive';catalog=dict(kind='actual_Windows14_Classic_cap24_closed_training_complete_primary',schema_version=1,objects={name:store(out/'packed'/name,nas)for name in ['bundle.json','primary.tar.xz']},members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],analysis=load(out/'analysis.json'),independent_readback_pending=True,scientific_verdict=None);target=nas/'experiments/2026-11-27/Windows14-Classic-cap24-closed-training-primary-fr650.json';assert not target.exists();raw=(json.dumps(catalog,indent=2)+'\n').encode();target.write_bytes(raw);assert target.read_bytes()==raw;write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=dict(path=str(target),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),members=len(packed['members'])))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
