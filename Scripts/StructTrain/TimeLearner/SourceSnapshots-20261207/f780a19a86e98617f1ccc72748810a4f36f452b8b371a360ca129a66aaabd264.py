from pathlib import Path
import os,sys,json,traceback
sys.dont_write_bytecode=True
b=Path('/media/user/Data/TimeLearnerRefactor');actor=b/'source-portable-data-native-fr27';sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.owned_native_job import _same_process
nas=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');out=nas/'operations/timelearner/M40-sequential-closed-Train-primary-fr132';out.mkdir();log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),invocation_id=os.environ.get('INVOCATION_ID')))
 root=b/'readbacks/classic-fresh-selection-sequential-m40-ez17';controller=root.with_name(root.name+'-controller');controls=b/'requests'/root.name;terminal=load(root/'terminal.json');execution=load(root/'train/native/execution.json');assert terminal['execution']=='completed'and terminal['training_outcome']=='budget_exhausted'and not terminal['completed_boundary'];assert terminal['job_sha256']=='e6e050e4a5bf8b97a5d2457fd8f41f8e0b1505b843c0525f705b9632b9047ce1'and terminal['native_execution_sha256']==execution['sha256'];assert not _same_process(load(controller/'supervisor-identity.json'))
 units=[controller/'process/contained',*[root/phase/'process/contained'for phase in ['preflight','factor-preflight','train']]]
 closure=[]
 for path in units:
  state=inspect(path);assert state['all_processes_closed'];closure.append(dict(directory=str(path),binding=state['binding']))
 sources={};aliases=[];loaded=[]
 for label,folder in [('training-result',root),('original-controller',controller),('original-controls',controls)]:
  for path in folder.rglob('*'):
   if '.git'in path.relative_to(folder).parts:continue
   if path.is_symlink():
    link=Path(os.readlink(path));target=path.resolve(strict=True);assert path.name in ['NeuroModeler.INFO','NeuroModeler.WARNING','NeuroModeler.ERROR','NeuroModeler.FATAL']and not link.is_absolute()and link.parent==Path('.')and target.parent==path.parent and target.is_file()and not target.is_symlink();aliases.append(dict(logical_member=label+'/'+path.relative_to(folder).as_posix(),original_link=str(link),verified_target=file_record(target),restoration='regular retained bytes'))
   if path.is_file():sources[label+'/'+path.relative_to(folder).as_posix()]=path
 for phase in ['preflight','factor-preflight','train']:
  process=load(root/phase/'process/result.json');assert process['execution']=='completed'and process['returncode']==0 and process['all_processes_closed']and process['runtime_provenance']=='loaded_files_captured'
  for r in load(root/phase/'process/loaded-files.json'):
   f=Path(r['path']);assert file_record(f)==r;logical='actual-native-loaded-bytes/'+r['sha256'];sources[logical]=f;loaded.append(dict(phase=phase,record=r,primary_member=logical))
 request=load(controls/'request.json')
 for role in ['runtime','original_job','original_initial_state']:
  r=request[role];f=Path(r['path']);assert file_record(f)==r;sources['declared-source-inputs/'+role+'.json']=f
 for role,value in [('original-closure.json',closure),('glog-aliases.json',aliases),('loaded-files-inventory.json',loaded)]:write(out/role,value);sources[role]=out/role
 sources['collector.py']=Path(__file__);assert sum(f.stat().st_size for f in sources.values())<4*1024**3
 packed=create_native_bundle(sources,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);assert packed['archive_bytes']<1024**3
 for path,old in zip(units,closure):state=inspect(path);assert state['all_processes_closed']and state['binding']==old['binding']
 objects={n:store(out/'packed'/n,nas)for n in ['bundle.json','primary.tar.xz']};catalog=nas/'experiments/2026-11-27/M40-sequential-actual-Train-collected-fr132.json';write(catalog,dict(kind='timelearner_actual_sequential_Classic_closed_Train_primary',schema_version=1,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],objects=objects,job_sha256=terminal['job_sha256'],native_execution_sha256=execution['sha256'],native_artifacts=len(execution['artifacts']),model_revision=execution['model_revision'],training_outcome='budget_exhausted',completed_boundary=False,all_original_process_groups_closed=True,all_actual_native_loaded_bytes_preserved=True,independent_full_primary_restoration_pending=True,full_training_audit_separate=True,recognition_not_yet_measured=True,original_Train_restarted=False,scientific_verdict=None));write(out/'terminal.json',dict(execution='completed',catalog=file_record(catalog),members=len(packed['members']),independent_readback_pending=True,recognition_not_yet_measured=True))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
