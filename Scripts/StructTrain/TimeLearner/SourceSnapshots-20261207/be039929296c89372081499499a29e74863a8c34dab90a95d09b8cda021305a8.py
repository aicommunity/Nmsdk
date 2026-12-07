from pathlib import Path
import sys,os,json,shutil,hashlib,subprocess,traceback
sys.dont_write_bytecode=True
source=Path('/home/user/timelearner-refactor/source-traversal-native-sdk-elder-dv7');sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
base=Path('/home/user/timelearner-refactor');out=base/'readbacks/branch-count24-closed-primary-fr435';out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
try:
 native=base/'readbacks/branch-current-count24-elder-fr372';controller=Path(str(native)+'-controller');audit=base/'readbacks/branch-count24-full-audit-fr429';auditcontrols=base/'requests/branch-count24-full-audit-fr429';controls=base/'requests/branch-current-count24-elder-fr372'
 assert inspect(native/'train/process/contained')['all_processes_closed']and inspect(controller/'process/contained')['all_processes_closed']
 assert inspect(audit/'process/contained')['all_processes_closed']and load(auditcontrols/'terminal.json')['returncode']==0
 assert load(audit/'source-before.json')==load(audit/'source-after.json')
 files={}
 for label,folder in [('train-output',native),('train-controller',controller),('train-controls',controls),('audit-output',audit),('audit-controls',auditcontrols)]:
  for p in folder.rglob('*'):
   rel=p.relative_to(folder)
   if p.is_file()and '.git'not in rel.parts:files[label+'/'+rel.as_posix()]=p
 maps=load(native/'train/process/loaded-files.json');target=out/'actual-native-loaded-bytes';target.mkdir()
 for r in maps:
  observed=file_record(Path(r['path']));assert(observed['size'],observed['sha256'])==(r['size'],r['sha256'])
  p=target/r['sha256']
  if not p.exists():shutil.copyfile(r['path'],p)
  copied=file_record(p);assert(copied['size'],copied['sha256'])==(r['size'],r['sha256']);files['actual-native-loaded-bytes/'+r['sha256']]=p
 for label,folder in [('train-controls',controls),('audit-controls',auditcontrols)]:
  bundle=out/(label+'.bundle');subprocess.run(['git','-C',str(folder),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files[label+'.bundle']=bundle
 files['publisher.py']=Path(__file__)
 packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True)
 nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert load(nas/'archive.root.json')['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive';stage=nas/'operations/timelearner/Branch-Count24-closed-primary-fr435';stage.mkdir();objects={}
 for name in ['bundle.json','primary.tar.xz']:
  sourcefile=out/'packed'/name;r=file_record(sourcefile);p=stage/name;shutil.copyfile(sourcefile,p);digest=hashlib.sha256()
  with p.open('rb')as stream:
   for chunk in iter(lambda:stream.read(1024**2),b''):digest.update(chunk)
  assert p.stat().st_size==r['size']and digest.hexdigest()==r['sha256'];objects[name]=r
 request=dict(kind='timelearner_Branch_Count24_closed_primary_publication',schema_version=1,objects=objects,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],actual_native_loaded_files=len(maps),terminal=load(native/'terminal.json'),full_audit_terminal=load(audit/'worker-terminal.json'),compact=load(audit/'compact-training-readback.json'),complete_primary_independent_readback_pending=True,scientific_verdict=None)
 write(stage/'request.json',request);assert load(stage/'request.json')==request;write(out/'terminal.json',dict(execution='completed',stage=str(stage),members=len(packed['members']),primary_bytes=packed['archive_bytes'],scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
