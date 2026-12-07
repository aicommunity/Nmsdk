from pathlib import Path
import sys,os,json,subprocess,hashlib,shutil,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;source=Path('/home/user/Nmsdk-operators/shared-sdk-recognition-fr555');sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,create_native_bundle,ALIAS_ADAPTER
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
out=Path('/home/user/Nmsdk-experiments/Classic-cap24-original16-independent-fr725');out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 before=_source_snapshot(source,'122b27b51655941d36198d78d5a7ff0aba80840e');write(out/'source-before.json',before)
 nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert load(nas/'archive.root.json')['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive'
 specs=[dict(role='primary',relative_path='experiments/2026-11-28/Windows8-Classic-cap24-baseline-confirmation-primary-fr705.json',bytes=4975,sha256='cf26ec0b10575915557f027d52bd15ee27135f9e70f2f3fcf2f125f651253870',members=644),dict(role='gallery',relative_path='experiments/2026-11-28/Classic-cap24-original16-gallery-fr723.json',bytes=7477,sha256='e24bd6c9118bc86f50b24b2b7c8735638d0b6272c98803b2b2d4b6bdacda6e07',members=145)]
 cats={};roots={}
 for spec in specs:
  raw=(nas/spec['relative_path']).read_bytes();assert(len(raw),hashlib.sha256(raw).hexdigest())==(spec['bytes'],spec['sha256']);cat=json.loads(raw);assert cat['members']==spec['members'];cats[spec['role']]=cat;folder=out/spec['role'];folder.mkdir();package=folder/'package';package.mkdir();assert shutil.disk_usage(out).free>8*1024**3+cat.get('expanded_bytes',0)
  for n in ['bundle.json','primary.tar.xz']:shutil.copyfile(resolve(cat['objects'][n],nas),package/n)
  restored=restore_native_bundle(package/'bundle.json',folder/'restored',compatibility=ALIAS_ADAPTER);assert restored['archive_members_verified']==spec['members'];write(folder/'restoration.json',restored);roots[spec['role']]=folder/'restored'
 primary=roots['primary'];gallery=roots['gallery'];assert load(primary/'publisher/source-before.json')==load(primary/'publisher/source-after.json')and load(gallery/'source-before.json')==load(gallery/'source-after.json')
 checked=[]
 for row in cats['primary']['analysis']['controls']:
  role=row['role'];scratch=out/(role+'-controls.git');subprocess.run(['git','init','--bare',str(scratch)],check=True,capture_output=True);subprocess.run(['git','-C',str(scratch),'fetch',str(primary/'control-bundles'/(role+'.bundle')),'HEAD:refs/heads/verified'],check=True,capture_output=True);assert subprocess.check_output(['git','-C',str(scratch),'rev-parse','verified']).decode().strip()==row['commit']
  for name in subprocess.check_output(['git','-C',str(scratch),'ls-tree','-r','--name-only','verified']).decode().splitlines():assert(primary/'controls'/role/name).read_bytes()==subprocess.check_output(['git','-C',str(scratch),'show','verified:'+name])
  checked.append(row)
 loaded=[]
 for role in ['conversion','baseline','threshold','confirmation']:
  records=load(primary/role/'process/loaded-files.json');assert records
  for r in records:
   raw=(primary/'actual-native-loaded-bytes'/r['sha256']).read_bytes();assert(len(raw),hashlib.sha256(raw).hexdigest())==(r['size'],r['sha256'])
  loaded.append(dict(role=role,files=len(records)))
 for r in load(primary/'publisher/publisher-loaded-files.json'):
  raw=(primary/'actual-publisher-loaded-bytes'/r['sha256']).read_bytes();assert(len(raw),hashlib.sha256(raw).hexdigest())==(r['size'],r['sha256'])
 rows=[];events=[]
 for role,expected in [('baseline',dict(TP=0,FP=0,FN=1,TN=7)),('confirmation',dict(TP=1,FP=2,FN=0,TN=5))]:
  native=primary/role/'native';job=load(native/'job.json');model=job['source_model_data'];audit=audit_execution('physical-model-evaluate',native,job,(model,));write(out/(role+'-audit.json'),audit);assert audit['frozen_model_verified']and len(audit['metrics']['trials'])==8 and all(audit['metrics']['pooled_counts'][k]==v for k,v in expected.items());rows.append(dict(role=role,counts=audit['metrics']['pooled_counts'],model_revision=model['model_revision'],threshold=audit_physical_model_data(model,frozen=True)['effective_threshold']))
  for row in audit['metrics']['trials']:
   obs=load(native/('trial-'+str(row['presentation_index'])+'.json'));events.append(dict(role=role,index=row['presentation_index'],label=obs['label'],sample_id=obs['sample_id'],classification=row['classification'],stimulus_times=obs['relative_stimulus_times'],spike_times=obs['relative_spike_times'],early_output=any(t<obs['relative_stimulus_times'][3]for t in obs['relative_spike_times'])))
 assert len(list((gallery/'report').rglob('*.png')))==len(list((gallery/'report').rglob('*.svg')))==32
 scratch=out/'gallery-controls.git';subprocess.run(['git','init','--bare',str(scratch)],check=True,capture_output=True);subprocess.run(['git','-C',str(scratch),'fetch',str(gallery/'controls.bundle'),'HEAD:refs/heads/verified'],check=True,capture_output=True);assert subprocess.check_output(['git','-C',str(scratch),'rev-parse','verified']).decode().strip()=='c4829e387a90b4f1f60fccbd88832678053ee1e8'
 for name in subprocess.check_output(['git','-C',str(scratch),'ls-tree','-r','--name-only','verified']).decode().splitlines():assert(gallery/'controls'/name).read_bytes()==subprocess.check_output(['git','-C',str(scratch),'show','verified:'+name])
 assert cats['gallery']['source_primary']=={k:v for k,v in specs[0].items()if k not in ['role','members']}
 assert load(gallery/'actual-events.json')==events
 for r in load(gallery/'reader-loaded-files.json'):
  raw=(gallery/'reader-loaded-bytes'/r['sha256']).read_bytes();assert(len(raw),hashlib.sha256(raw).hexdigest())==(r['size'],r['sha256'])
 result=dict(kind='Classic_cap24_original16_full_primary_and_gallery_independent_readback',schema_version=1,source_catalogs={r['role']:{k:v for k,v in r.items()if k not in ['role','members']}for r in specs},all_primary_members_restored=644,all_gallery_members_restored=145,rows=rows,events=events,native_observations=16,PNG_bytes_verified=32,SVG_bytes_verified=32,controls_Git_verified=checked,loaded_file_sets_verified=loaded,auxiliary_publisher_loaded_bytes_verified=True,gallery_loaded_bytes_verified=True,producer_events_exactly_equal=True,visual_review_complete=False,training_outcome='budget_exhausted',completed_boundary=False,new_Train=False,new_calibration=False,new_native_calculation=False,original_closed_ownership_not_reattested=True,scientific_verdict=None)
 write(out/'analysis.json',result);assert _source_snapshot(source,'122b27b51655941d36198d78d5a7ff0aba80840e')==before;write(out/'source-after.json',before)
 records=loaded_process_files(os.getpid(),Path(sys.executable));write(out/'reader-loaded-files.json',records);folder=out/'reader-loaded-bytes';folder.mkdir()
 for r in records:
  assert file_record(Path(r['path']))==r;target=folder/r['sha256']
  if not target.exists():shutil.copyfile(r['path'],target)
  assert(target.stat().st_size,hashlib.sha256(target.read_bytes()).hexdigest())==(r['size'],r['sha256'])
 files={p.relative_to(out).as_posix():p for p in out.rglob('*')if p.is_file()and p.name!='worker.log'and not any(a in ['package','restored']or a.endswith('.git')for a in p.relative_to(out).parts)}
 for name in ['.gitattributes','worker.py']:files['controls/'+name]=c/name
 bundle=out/'controls.bundle';subprocess.run(['git','-C',str(c),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files['controls.bundle']=bundle
 packed=create_native_bundle(files,out/'evidence',dictionary_bytes=8*1024**2,deduplicate_content=True);cat=dict(kind=result['kind']+'_evidence',schema_version=1,objects={n:store(out/'evidence'/n,nas)for n in ['bundle.json','primary.tar.xz']},members=len(packed['members']),analysis=result,controls_commit=subprocess.check_output(['git','-C',str(c),'rev-parse','HEAD']).decode().strip(),acceptance_pending=True,scientific_verdict=None)
 target=nas/'experiments/2026-11-28/Classic-cap24-original16-independent-fr725.json';assert not target.exists();raw=(json.dumps(cat,indent=2)+'\n').encode();target.write_bytes(raw);assert target.read_bytes()==raw;write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=dict(path=str(target),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),observations=16,PNG=32,SVG=32))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
