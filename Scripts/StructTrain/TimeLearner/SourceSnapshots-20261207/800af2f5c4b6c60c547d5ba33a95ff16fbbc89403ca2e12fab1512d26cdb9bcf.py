from pathlib import Path
import os,sys,json,subprocess,shutil,hashlib,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.n1_protocol_robustness import _inventory
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
def capture(label):
 rows=loaded_process_files(os.getpid(),Path(sys.executable));folder=out/'actual-reader-loaded-bytes';folder.mkdir(exist_ok=True)
 for r in rows:
  assert file_record(Path(r['path']))==r;p=folder/r['sha256']
  if not p.exists():shutil.copyfile(r['path'],p)
  a=file_record(p);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
 write(out/(label+'-loaded-files.json'),rows)
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 write(out/'predecessor-failure.json',load(Path('/home/user/timelearner-refactor/readbacks/Classic1408-independent-fr520/failure.json')));before=_source_snapshot(source,q['source_commit']);write(out/'source-before.json',before);capture('before');nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');cp=nas/'experiments/2026-11-27/M40-Classic-Count8-complete-Train-primary-fr504.json';raw=cp.read_bytes();assert len(raw)==7689 and hashlib.sha256(raw).hexdigest()=='f5330509609ec11ac0e9fc75047fd75cc917f289b156102a68e3736f3c043ee0';catalog=json.loads(raw);assert catalog['members']==1408;assert shutil.disk_usage(out).free>catalog['expanded_bytes']+4*1024**3
 package=Path('/home/user/timelearner-refactor/readbacks/Classic1408-independent-fr520/package');root=Path('/home/user/timelearner-refactor/readbacks/Classic1408-independent-fr520/restored');bundle=load(package/'bundle.json');assert _inventory(root)=={n:r['sha256']for n,r in bundle['members'].items()};assert len(bundle['members'])==1408 and all((root/n).stat().st_size==r['bytes']for n,r in bundle['members'].items());assert not any(x.is_symlink()for x in root.rglob('*'));write(out/'restoration.json',dict(archive_members_verified=1408,existing_closed_restore_fully_rehashed=True,source=str(root)));native=root/'train-output/train/native';job=load(native/'job.json');assert job['sha256']=='5e4d30866adfd414e7cc19ddda0a828a21af4c17d7637a67252250633eea069b';audit=audit_execution('train',native,job);assert audit==load(root/'audit-output/full-primary-audit.json')and audit['training_outcome']=='budget_exhausted'and not audit['completed_boundary'];assert audit['training_audit']['source_audit']['logical_groups']==60 and audit['training_audit']['source_audit']['native_probes']==358;write(out/'full-primary-audit.json',audit)
 assert load(root/'audit-output/source-before.json')==load(root/'audit-output/source-after.json');assert _inventory(native)==load(root/'audit-output/native-before.json')==load(root/'audit-output/native-after.json')
 maps=load(root/'train-output/train/process/loaded-files.json');assert len(maps)==28
 for r in maps:
  a=file_record(root/'actual-native-loaded-bytes'/r['sha256']);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
 for label in ['before','after']:
  for r in load(root/'audit-output'/(label+'-loaded-files.json')):
   a=file_record(root/'audit-output/actual-reader-loaded-bytes'/r['sha256']);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
 for label in ['train-controls','audit-controls']:
  git=out/(label+'.git');subprocess.run(['git','init','--bare',str(git)],check=True,capture_output=True);subprocess.run(['git','-C',str(git),'fetch',str(root/(label+'.bundle')),'HEAD:refs/heads/accepted'],check=True,capture_output=True)
  for name in subprocess.check_output(['git','-C',str(git),'ls-tree','-r','--name-only','accepted']).decode().splitlines():assert(root/label/name).read_bytes()==subprocess.check_output(['git','-C',str(git),'show','accepted:'+name])
 after=_source_snapshot(source,q['source_commit']);assert before==after;write(out/'source-after.json',after);capture('after');write(out/'analysis.json',dict(kind='actual_Classic_Count8_full1408_independent_readback',schema_version=1,source_catalog=q['catalog'],members=1408,logical_groups=60,native_probes=358,training_outcome='budget_exhausted',completed_boundary=False,actual_model_revision=audit['training_audit']['model_revision'],actual_native_loaded_bytes_verified=True,full_production_audit_reproduced=True,original_controls_Git_verified=True,source_before_after_equal=True,original_native_process_ownership_not_reattested=True,new_model_calculation=False,scientific_verdict=None));write(out/'terminal.json',dict(execution='completed',validity='valid',members=1408,analysis=file_record(out/'analysis.json'),independent_evidence_archival_pending=True,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
