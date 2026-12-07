from pathlib import Path
import subprocess
import os,sys,json,traceback,shutil
sys.dont_write_bytecode=True;actor=Path('/home/user/Nmsdk-operators/Classic-fourth-fr41');sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.owned_native_job import _same_process
nas=Path('/mnt/nmsdk-structtrain-archive');out=Path('/home/user/Nmsdk-experiments/Classic-fourth-primary-jump12-fr151');out.mkdir();log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),invocation_id=os.environ.get('INVOCATION_ID')))
 root=Path('/home/user/Nmsdk-experiments/Classic-fourth-history-jump12-fr42');t=load(root/'native-terminal.json');assert load(root/'terminal.json')['execution']=='completed'and t['all32_observations_complete']and t['all16_reference_full_responses_preserved']and t['both_changed_cases_prefix_comparable'];owner=load(root/'owner.json');assert set(owner)=={'pid','start_ticks','boot_id','invocation_id'}and owner['boot_id']==Path('/proc/sys/kernel/random/boot_id').read_text().strip()
 try:owner_live=Path('/proc',str(owner['pid']),'stat').read_text().rsplit(')',1)[1].split()[19]==owner['start_ticks']
 except (FileNotFoundError,ProcessLookupError):owner_live=False
 assert not owner_live,'exact_old_driver_still_live';
 assert shutil.disk_usage(out).free>40*1024**3;files={};loaded=[];closures=[]
 for phase in ['reference-reset','reference-preserve','t560-reset','t560-preserve']:
  folder=root/phase/'run';state=inspect(folder/'process/contained');assert state['all_processes_closed'];closures.append(dict(phase=phase,binding=state['binding']));process=load(folder/'process/result.json');assert process['returncode']==0 and process['all_processes_closed']and process['runtime_provenance']=='loaded_files_captured'
  for r in load(folder/'process/loaded-files.json'):
   f=Path(r['path']);assert file_record(f)==r;member='actual-native-loaded-bytes/'+r['sha256'];files[member]=f;loaded.append(dict(phase=phase,record=r,primary_member=member))
 for f in root.rglob('*'):
  if '.git'in f.relative_to(root).parts or f.is_relative_to(root/'original')or f.is_relative_to(root/'source-package'):continue
  if f.is_symlink():
   link=Path(os.readlink(f));target=f.resolve(strict=True);assert f.name in ['NeuroModeler.INFO','NeuroModeler.WARNING','NeuroModeler.ERROR','NeuroModeler.FATAL']and not link.is_absolute()and link.parent==Path('.')and target.parent==f.parent
  if f.is_file():files['original-run/'+f.relative_to(root).as_posix()]=f
 files['previous-collector-failure.json']=Path('/home/user/Nmsdk-experiments/Classic-fourth-primary-jump12-fr145/failure.json')
 files['source-long0-job.json']=root/'original/source-long0-job.json';files['collector.py']=Path(__file__)
 write(out/'loaded-files-inventory.json',loaded);files['loaded-files-inventory.json']=out/'loaded-files-inventory.json';write(out/'original-closure.json',closures);files['original-closure.json']=out/'original-closure.json';assert sum(f.stat().st_size for f in files.values())<8*1024**3
 packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);objects={n:store(out/'packed'/n,nas)for n in ['bundle.json','primary.tar.xz']};catalog=nas/'experiments/2026-11-27/Classic-fourth280-jump12-collected-fr151.json';write(catalog,dict(kind='timelearner_Classic_frozen_fourth280_closed_native_primary',schema_version=1,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],objects=objects,source_catalog=dict(relative_path='experiments/2026-11-27/Elder-Classic-r3-fourth-source-fr39.json',bytes=12491,sha256='826937973fb81a1676af488f43cad494e187ef7d69dbd84a46437a79a07608c4'),cases=t['cases'],observations=32,all_native_processes_closed=True,all_actual_native_loaded_bytes_preserved=True,independent_readback_pending=True,all_pattern_visual_report_pending=True,new_training=False,threshold_changed=False,scientific_verdict=None));write(out/'terminal.json',dict(execution='completed',catalog=file_record(catalog),members=len(packed['members'])));assert shutil.disk_usage(out).free>33*1024**3
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
