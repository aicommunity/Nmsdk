from pathlib import Path
import sys,os,json,shutil,hashlib,traceback,pyexpat,lzma,subprocess
sys.dont_write_bytecode=True
root=Path('/home/user/Nmsdk');sys.path.insert(0,str(root))
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES,create_native_bundle
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
out=Path('/home/user/Nmsdk-experiments/Branch-Count24-recognition-independent-fr465');out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log;nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
def capture(stage):
 records=loaded_process_files(os.getpid(),Path(sys.executable));write(out/(stage+'-loaded-files.json'),records);d=out/'actual-reader-loaded-bytes';d.mkdir(exist_ok=True)
 for r in records:
  assert file_record(Path(r['path']))==r;p=d/r['sha256']
  if not p.exists():shutil.copyfile(r['path'],p)
  a=file_record(p);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
try:
 before=_source_snapshot(root,'d809534aa62ec0ce2a783d4d954b0e24e5081b49');write(out/'source-before.json',before);write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));capture('before')
 cp=nas/'experiments/2026-11-27/Elder-Branch-Count24-recognition16-primary-fr462.json';content=cp.read_bytes();assert len(content)==9532 and hashlib.sha256(content).hexdigest()=='0b8b42f17dd5c729afb3fec20a7480d0f55c382d98a5ab5382dd7e3da5d5e519';catalog=json.loads(content);assert catalog['members']==221 and catalog['observations']==16
 package=out/'package';package.mkdir()
 for name in ['bundle.json','primary.tar.xz']:shutil.copyfile(resolve(catalog['objects'][name],nas),package/name)
 restoration=restore_native_bundle(package/'bundle.json',out/'restored',compatibility=RETAIN_ALIASES);assert restoration['archive_members_verified']==221;write(out/'restoration.json',restoration);restored=out/'restored';native_maps=0
 for label in ['conversion-parent','baseline','confirmation']:
  assert load(restored/label/'source-before.json')==load(restored/label/'source-after.json')
 for row in catalog['native_capture_inventory']:
  manifest=restored/row['path'];records=load(manifest);assert len(records)==row['files'];process=load(manifest.parent/'result.json');assert process['all_processes_closed']and process['runtime_provenance']=='loaded_files_captured'
  for r in records:
   a=file_record(restored/'actual-native-loaded-bytes'/r['sha256']);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
  native_maps+=1
 expected=['conversion/process/loaded-files.json','baseline/run/process/loaded-files.json','threshold/process/loaded-files.json','confirmation/run/process/loaded-files.json'];assert set(expected)<={r['path']for r in catalog['native_capture_inventory']}
 audits=[];cases=[]
 for phase,expected_counts in [('baseline',dict(TP=0,FP=0,FN=1,TN=7)),('confirmation',dict(TP=1,FP=5,FN=0,TN=2))]:
  directory=restored/phase/'run/native';job=load(directory/'job.json');assert job['owner_class']=='NNeuronTimeLearnerBranch';model=job['source_model_data'];audit=audit_execution('physical-model-evaluate',directory,job,(model,));metrics=audit['metrics'];assert all(metrics['pooled_counts'][k]==v for k,v in expected_counts.items())and audit['frozen_model_verified'];write(out/(phase+'-audit.json'),audit);audits.append(dict(phase=phase,counts=metrics['pooled_counts'],observations=8))
  for i in range(8):
   obs=load(directory/('trial-'+str(i)+'.json'));assert obs['complete']and obs['valid']and not obs['censored']and len(obs['samples'])==4001
  cases.append(dict(id='branch-count24-'+phase,scale_group='branch-count24-'+phase,title_mode='pattern',native_directory=str(directory),bundle=file_record(package/'bundle.json'),primary=catalog['objects']['primary.tar.xz'],primary_member_prefix=phase+'/run/native',source_catalog=dict(relative_path=str(cp.relative_to(nas)),bytes=len(content),sha256=hashlib.sha256(content).hexdigest())))
 target=load(restored/'confirmation/run/native/trial-0.json');assert target['relative_spike_times']==[.252]and target['relative_stimulus_times'][-1]==.48
 plan=out/'gallery-plan.json';write(plan,dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=cases));prepared=prepare(plan,out/'gallery-input');assert prepared['observations']==16;figures=render(out/'gallery-input/sources.json',out/'report');assert len(figures['figures'])==16
 assert sum(len(r['files'])+len(r['positive_full_view']['files'])for r in figures['figures'])==64
 capture('after');after=_source_snapshot(root,'d809534aa62ec0ce2a783d4d954b0e24e5081b49');assert before==after;write(out/'source-after.json',after)
 analysis=dict(prior_reader_attempt='Worker4/fr463 complete primary audits then ModuleNotFoundError matplotlib at renderer; retained unchanged',kind='timelearner_actual_stopped_Branch16_complete_independent_readback_and_figures',schema_version=1,source_members=221,observations=16,rows=audits,all_declared_main_native_loaded_bytes_verified=True,native_capture_lists=native_maps,target_response_seconds=.252,last_target_stimulus_seconds=.48,target_response_precedes_fourth_stimulus=True,source_training_outcome='invalid_observation',diagnostic_only=True,threshold_protocol='historical_same_matrix',PNG=32,SVG=32,visual_review_complete=False,original_process_ownership_not_reattested=True,new_model_execution=False,scientific_verdict=None);write(out/'analysis.json',analysis)
 files={}
 for p in out.rglob('*'):
  rel=p.relative_to(out)
  if p.is_file()and not any(part in('restored','package','packed')for part in rel.parts)and p!=out/'worker.log':files[rel.as_posix()]=p
 files['reader.py']=Path(__file__);packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True)
 stage=nas/'operations/timelearner/Branch-Count24-independent-gallery-fr465';stage.mkdir();objects={}
 for name in ['bundle.json','primary.tar.xz']:
  source=out/'packed'/name;destination=stage/name;shutil.copyfile(source,destination);r=file_record(source);h=hashlib.sha256()
  with destination.open('rb')as stream:
   for block in iter(lambda:stream.read(1024**2),b''):h.update(block)
  assert destination.stat().st_size==r['size']and h.hexdigest()==r['sha256'];objects[name]=r
 write(stage/'request.json',dict(kind='timelearner_Branch16_independent_gallery_publication_request',schema_version=1,objects=objects,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],analysis=analysis));write(out/'terminal.json',dict(execution='completed',observations=16,members=len(packed['members']),staging=str(stage),PNG=32,SVG=32,visual_review_complete=False,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
