from pathlib import Path
import os,sys,json,hashlib,subprocess,shutil,traceback,time
sys.dont_write_bytecode=True
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
def live(z):
 try:return Path('/proc/sys/kernel/random/boot_id').read_text().strip()==z['boot_id']and Path('/proc',str(z['pid']),'stat').read_text().rsplit(')',1)[1].split()[19]==str(z['start_ticks'])
 except OSError:return False
def capture(label):
 rows=loaded_process_files(os.getpid(),Path(sys.executable));folder=out/'actual-reader-loaded-bytes';folder.mkdir(exist_ok=True)
 for r in rows:
  assert file_record(Path(r['path']))==r;p=folder/r['sha256']
  if not p.exists():shutil.copyfile(r['path'],p)
  a=file_record(p);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
 write(out/(label+'-loaded-files.json'),rows)
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 import matplotlib
 matplotlib.use('Agg')
 from matplotlib.backends.backend_agg import FigureCanvasAgg
 write(out/'renderer-preflight.json',dict(version=matplotlib.__version__,Agg_ready=True))
 base=Path('/media/user/Data/TimeLearnerRefactor');parent=base/'readbacks/classic-count8-recognition-fr487';originalcontrols=base/'requests/classic-count8-recognition-fr487';begun=time.monotonic()
 while live(q['predecessor']):
  assert time.monotonic()-begun<5400;time.sleep(10)
 assert not(originalcontrols/'exception.json').exists();terminal=load(parent/'terminal.json');assert terminal['execution']=='completed'and terminal['validity']=='valid'and not terminal['new_Train']
 write(out/'predecessor-renderer-failure.json',load(base/'readbacks/classic-count8-recognition-publication-fr508/failure.json'));before=_source_snapshot(source,q['source_commit']);write(out/'source-before.json',before);capture('before');files={};maps=[];observations=[];audits=[]
 folders=[('controller',parent)]+[(phase,base/'readbacks'/('classic-count8-recognition-fr487-'+phase))for phase in ['conversion','baseline','threshold','confirmation']]
 for label,folder in folders:
  for p in folder.rglob('*'):
   rel=p.relative_to(folder)
   if p.is_file()and '.git'not in rel.parts:files[label+'/'+rel.as_posix()]=p
  if label!='controller':
   group=folder/'process/contained';assert inspect(group)['all_processes_closed'];process=load(folder/'process/result.json');assert process['all_processes_closed']and process['runtime_provenance']=='loaded_files_captured';records=load(folder/'process/loaded-files.json');assert len(records)==28
   for r in records:
    a=file_record(Path(r['path']));assert(a['size'],a['sha256'])==(r['size'],r['sha256']);files['actual-native-loaded-bytes/'+r['sha256']]=Path(r['path'])
   maps.append(dict(path=label+'/process/loaded-files.json',files=len(records)))
 for phase in ['baseline','confirmation']:
  native=base/'readbacks'/('classic-count8-recognition-fr487-'+phase)/'native';job=load(native/'job.json');model=job['source_model_data'];assert job['owner_class']=='NNeuronTimeLearner';audit=audit_execution('physical-model-evaluate',native,job,(model,));assert audit['frozen_model_verified'];expected=terminal['baseline'if phase=='baseline'else 'actual_evaluation']['counts'];assert audit['metrics']['pooled_counts']==expected;write(out/(phase+'-audit.json'),audit);audits.append(dict(phase=phase,counts=expected))
  for i in range(8):
   obs=load(native/('trial-'+str(i)+'.json'));assert obs['complete']and obs['valid']and not obs['censored']and len(obs['samples'])==4001
   observations.append(dict(phase=phase,index=i,label=obs['label'],sample_id=obs['sample_id'],relative_spikes=obs['relative_spike_times'],relative_stimuli=obs['relative_stimulus_times'],model_revision=obs['model_before']))
 for label,folder in [('original',originalcontrols),('publisher',c)]:
  for item in subprocess.check_output(['git','-C',str(folder),'ls-files','-z']).split(b'\0'):
   if item:
    name=item.decode();assert(folder/name).read_bytes()==subprocess.check_output(['git','-C',str(folder),'show','HEAD:'+name]);files['controls/'+label+'/'+name]=folder/name
  bundle=out/(label+'-controls.bundle');subprocess.run(['git','-C',str(folder),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files['controls/'+label+'.bundle']=bundle
 write(out/'timing-analysis.json',dict(observations=observations,source_training_completed=False,diagnostic_only=True,scientific_verdict=None));write(out/'actual-native-loaded-inventory.json',maps);after=_source_snapshot(source,q['source_commit']);assert before==after;write(out/'source-after.json',after);capture('after')
 for p in out.rglob('*'):
  if p.is_file()and p!=out/'worker.log':files['publisher/'+p.relative_to(out).as_posix()]=p
 packed=create_native_bundle(files,out/'primary-package',dictionary_bytes=8*1024**2,deduplicate_content=True);nas=Path('/media/user/Data/Nmsdk-StructTrainExpArchive')
 catalog=dict(kind='actual_Classic_Count8_recognition16_primary',schema_version=1,objects={n:store(out/'primary-package'/n,nas)for n in ['bundle.json','primary.tar.xz']},members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],observations=16,native_capture_inventory=maps,baseline_counts=terminal['baseline']['counts'],confirmation_counts=terminal['actual_evaluation']['counts'],threshold=load(parent/'baseline/threshold-proposal.json')['threshold'],training_outcome='budget_exhausted',completed_boundary=False,actual_source=terminal['actual_source'],timing=load(out/'timing-analysis.json'),protocol='historical_same_matrix',independent_evaluation=False,new_Train=False,independent_primary_readback_pending=True,scientific_verdict=None)
 cp=nas/'experiments/2026-11-27/M40-Classic-Count8-recognition16-primary-fr517.json';assert not cp.exists();write(cp,catalog);write(out/'primary-published.json',dict(catalog=file_record(cp),members=len(packed['members'])));cases=[];r=file_record(cp)
 for phase in ['baseline','confirmation']:
  native=base/'readbacks'/('classic-count8-recognition-fr487-'+phase)/'native';cases.append(dict(id='classic-count8-'+phase,scale_group='classic-count8-'+phase,title_mode='pattern',native_directory=str(native),bundle=file_record(out/'primary-package/bundle.json'),primary=catalog['objects']['primary.tar.xz'],primary_member_prefix=phase+'/native',source_catalog=dict(relative_path=str(cp.relative_to(nas)),bytes=r['size'],sha256=r['sha256'])))
 write(out/'gallery-plan.json',dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=cases));prepared=prepare(out/'gallery-plan.json',out/'gallery-input');assert prepared['observations']==16;figures=render(out/'gallery-input/sources.json',out/'report');assert len(figures['figures'])==16;assert sum(len(r['files'])+len(r['positive_full_view']['files'])for r in figures['figures'])==64;capture('after-render');assert before==_source_snapshot(source,q['source_commit'])
 gallery_files={p.relative_to(out).as_posix():p for p in out.rglob('*')if p.is_file()and p!=out/'worker.log'and 'primary-package'not in p.relative_to(out).parts};gallery=create_native_bundle(gallery_files,out/'gallery-package',dictionary_bytes=8*1024**2,deduplicate_content=True);gc=dict(kind='actual_Classic_Count8_recognition16_complete_gallery',schema_version=1,objects={n:store(out/'gallery-package'/n,nas)for n in ['bundle.json','primary.tar.xz']},members=len(gallery['members']),expanded_bytes=gallery['expanded_bytes'],source_primary=file_record(cp),PNG=32,SVG=32,visual_review_complete=False,new_model_calculation=False,scientific_verdict=None);gp=nas/'experiments/2026-11-27/M40-Classic-Count8-gallery-fr517.json';assert not gp.exists();write(gp,gc);write(out/'terminal.json',dict(execution='completed',validity='valid',primary_catalog=file_record(cp),gallery_catalog=file_record(gp),counts=terminal['actual_evaluation']['counts'],PNG=32,SVG=32,visual_review_complete=False,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
