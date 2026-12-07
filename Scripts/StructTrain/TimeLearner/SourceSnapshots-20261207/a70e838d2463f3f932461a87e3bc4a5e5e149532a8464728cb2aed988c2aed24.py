from pathlib import Path
import sys,os,json,subprocess,shutil,hashlib,traceback,time
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution,audit_run_manifest
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
def rec(p,raw):return dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def capture(label):
 rows=loaded_process_files(os.getpid(),Path(sys.executable));folder=out/'actual-reader-loaded-bytes';folder.mkdir(exist_ok=True)
 for r in rows:
  assert file_record(Path(r['path']))==r;p=folder/r['sha256']
  if not p.exists():shutil.copyfile(r['path'],p)
  a=file_record(p);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
 write(out/(label+'-loaded-files.json'),rows)
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));import matplotlib;matplotlib.use('Agg');from matplotlib.backends.backend_agg import FigureCanvasAgg
 before=_source_snapshot(source,q['source_commit']);write(out/'source-before.json',before);capture('before');root=Path(q['source_run']);begun=time.monotonic()
 while True:
  assert time.monotonic()-begun<3600 and not(root/'failure.json').exists()
  if(root/'terminal.json').is_file():
   z=load(root/'owner.json')
   try:live=Path('/proc/sys/kernel/random/boot_id').read_text().strip()==z['boot_id']and Path('/proc',str(z['pid']),'stat').read_text().rsplit(')',1)[1].split()[19]==str(z['start_ticks'])
   except OSError:live=False
   if not live:break
  time.sleep(5)
 assert load(root/'terminal.json')['observations']==64 and load(root/'terminal.json')['validity']=='valid';producer=load(Path(q['controls'])/'request.json');case_ids=[r['id']for r in producer['cases']];assert len(case_ids)==len(set(case_ids))==8;files={};rows=[];observations=[]
 for name in case_ids:
  folder=root/name;terminal=load(folder/'terminal.json');assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['frozen_model_verified'];assert inspect(folder/'run/process/contained')['all_processes_closed'];assert audit_run_manifest(folder/'run/run-manifest.json')['run_evidence_consistent'];native=folder/'run/native';job=load(native/'job.json');model=job['source_model_data'];assert model['model_revision']==q['model_revision'];audit=audit_execution('physical-model-evaluate',native,job,(model,));assert audit['frozen_model_verified']and audit['metrics']['pooled_counts']==terminal['counts']and audit['metrics']['effective_threshold']==q['threshold'];write(out/(name+'-audit.json'),audit)
  for p in folder.rglob('*'):
   if p.is_file():files[name+'/'+p.relative_to(folder).as_posix()]=p
  for r in load(folder/'run/process/loaded-files.json'):
   assert file_record(Path(r['path']))==r;files['actual-native-loaded-bytes/'+r['sha256']]=Path(r['path'])
  for i in range(8):
   observation=load(native/('trial-'+str(i)+'.json'));assert observation['complete']and observation['valid']and not observation['censored'];observations.append(dict(case=name,index=i,label=observation['label'],sample_id=observation['sample_id'],relative_spikes=observation['relative_spike_times'],relative_stimuli=observation['relative_stimulus_times'],actual_reset_policy=observation['reset_policy'],samples=len(observation['samples'])))
  rows.append(dict(case=name,counts=terminal['counts'],frozen_model_verified=True,final_quiet_tail_seconds=terminal['final_quiet_tail_seconds'],condition_fingerprint=terminal['condition_fingerprint']))
 for path in root.rglob('*'):
  if path.is_file():files['source/'+path.relative_to(root).as_posix()]=path
 for label,controls in [('producer',Path(q['controls'])),('publisher',c)]:
  if label=='producer':assert subprocess.check_output(['git','-C',str(controls),'rev-parse','HEAD']).decode().strip()==q['controls_commit']
  for name in subprocess.check_output(['git','-C',str(controls),'ls-files','-z']).split(b'\0'):
   if name:
    name=name.decode();assert(controls/name).read_bytes()==subprocess.check_output(['git','-C',str(controls),'show','HEAD:'+name]);files['controls/'+label+'/'+name]=controls/name
  bundle=out/(label+'-controls.bundle');subprocess.run(['git','-C',str(controls),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files['controls/'+label+'.bundle']=bundle
 write(out/'timing-analysis.json',dict(rows=rows,observations=observations,completed_cases=8,total_declared_cases=8,all_cases_completed=True,full_primary_independent_readback_pending=True,scientific_verdict=None));assert _source_snapshot(source,q['source_commit'])==before;write(out/'source-after.json',before);capture('after')
 for p in out.rglob('*'):
  if p.is_file()and p!=out/'worker.log':files['publisher/'+p.relative_to(out).as_posix()]=p
 packed=create_native_bundle(files,out/'primary-package',dictionary_bytes=8*1024**2,deduplicate_content=True);nas=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');catalog=dict(kind='complete_Classic_Count8_all_cadence64_primary',schema_version=1,objects={n:store(out/'primary-package'/n,nas)for n in['bundle.json','primary.tar.xz']},members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],rows=rows,observations=64,total_declared_observations=64,completed_cases_in_this_package=8,total_cases=8,model_revision=q['model_revision'],fixed_threshold=q['threshold'],new_Train=False,new_calibration=False,source_run_still_active=False,full_primary_independent_readback_pending=True,scientific_verdict=None);cp=nas/'experiments/2026-11-27/M40-Classic-Count8-cadence64-primary-fr608.json';assert not cp.exists();raw=(json.dumps(catalog,indent=2)+'\n').encode();cp.write_bytes(raw);assert cp.read_bytes()==raw;r=rec(cp,raw);write(out/'primary-published.json',r);cases=[]
 for row in rows:
  name=row['case'];cases.append(dict(id=name,scale_group='classic-count8-all-cadence-comparison',title_mode='pattern',native_directory=str(root/name/'run/native'),bundle=file_record(out/'primary-package/bundle.json'),primary=catalog['objects']['primary.tar.xz'],primary_member_prefix=name+'/run/native',source_catalog=dict(relative_path=str(cp.relative_to(nas)),bytes=r['size'],sha256=r['sha256'])))
 write(out/'gallery-plan.json',dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=cases));prepared=prepare(out/'gallery-plan.json',out/'gallery-input');assert prepared['observations']==64;figures=render(out/'gallery-input/sources.json',out/'report');assert len(figures['figures'])==64;assert sum(len(row['files'])+len(row['positive_full_view']['files'])for row in figures['figures'])==256;capture('after-render');assert _source_snapshot(source,q['source_commit'])==before
 selected={p.relative_to(out).as_posix():p for p in out.rglob('*')if p.is_file()and p!=out/'worker.log'and 'primary-package'not in p.relative_to(out).parts};gallery=create_native_bundle(selected,out/'gallery-package',dictionary_bytes=8*1024**2,deduplicate_content=True);gc=dict(kind='complete_Classic_Count8_all_cadence64_gallery',schema_version=1,objects={n:store(out/'gallery-package'/n,nas)for n in['bundle.json','primary.tar.xz']},members=len(gallery['members']),expanded_bytes=gallery['expanded_bytes'],source_primary=r,PNG=128,SVG=128,visual_review_complete=False,new_model_calculation=False,scientific_verdict=None);gp=nas/'experiments/2026-11-27/M40-Classic-Count8-cadence64-gallery-fr608.json';assert not gp.exists();raw=(json.dumps(gc,indent=2)+'\n').encode();gp.write_bytes(raw);assert gp.read_bytes()==raw;write(out/'terminal.json',dict(execution='completed',validity='valid',primary_catalog=r,gallery_catalog=rec(gp,raw),PNG=128,SVG=128,visual_review_complete=False,rows=rows,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
