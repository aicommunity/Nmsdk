from pathlib import Path
import sys,os,json,subprocess,hashlib,shutil,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path('/home/user/Nmsdk');sys.path.insert(0,str(source));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES,create_native_bundle
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
from Scripts.StructTrain.TimeLearner.job_source_transport import verify_envelope
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
def capture(label):
 rows=loaded_process_files(os.getpid(),Path(sys.executable));folder=out/'actual-reader-loaded-bytes';folder.mkdir(exist_ok=True)
 for r in rows:
  assert file_record(Path(r['path']))==r;path=folder/r['sha256']
  if not path.exists():shutil.copyfile(r['path'],path)
  actual=file_record(path);assert(actual['size'],actual['sha256'])==(r['size'],r['sha256'])
 write(out/(label+'-loaded-files.json'),rows)
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));assert shutil.disk_usage('/').free>35*1024**3;before=_source_snapshot(source,q['source_commit']);write(out/'source-before.json',before);capture('before');nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');marker=load(nas/'archive.root.json');assert marker['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive';catalogs={};roots={}
 for role,ref in q['catalogs'].items():
  path=nas/ref['relative_path'];raw=path.read_bytes();assert len(raw)==ref['bytes']and hashlib.sha256(raw).hexdigest()==ref['sha256'];catalog=json.loads(raw);catalogs[role]=catalog;folder=out/role;folder.mkdir();package=folder/'package';package.mkdir()
  for name in ['bundle.json','primary.tar.xz']:shutil.copyfile(resolve(catalog['objects'][name],nas),package/name)
  restored=restore_native_bundle(package/'bundle.json',folder/'restored',compatibility=RETAIN_ALIASES);assert restored['archive_members_verified']==catalog['members'];write(folder/'restoration.json',restored);roots[role]=folder/'restored';assert shutil.disk_usage('/').free>33*1024**3
 assert catalogs['primary']['members']==494 and catalogs['gallery']['members']==98;root=roots['primary'];analysis=load(root/'publisher/analysis.json');assert analysis==catalogs['primary']['analysis'];assert load(root/'publisher/source-before.json')==load(root/'publisher/source-after.json');assert load(root/'owner/source-before.json')==load(root/'owner/source-after.json');model=load(root/'inputs/model.json');envelope=load(root/'inputs/native-job-source.json');job=dict(envelope['job'],source_model_data=model);verify_envelope(envelope,job,root/'inputs/model.json',root/'inputs');audit=audit_execution('physical-model-evaluate',root/'native/native',job,(model,));assert audit['frozen_model_verified']and len(audit['metrics']['trials'])==8 and all(audit['metrics']['pooled_counts'][k]==v for k,v in dict(TP=1,FP=0,FN=0,TN=7).items());write(out/'native-audit.json',audit)
 previous=Path('/home/user/Nmsdk-experiments/Win8-current496-independent-fr607/primary/restored');oldmodel=file_record(previous/'inputs/model.json');newmodel=file_record(root/'inputs/model.json');assert(oldmodel['size'],oldmodel['sha256'])==(newmodel['size'],newmodel['sha256']);source_catalog_path=nas/q['qualified_control_catalog']['relative_path'];raw=source_catalog_path.read_bytes();assert len(raw)==q['qualified_control_catalog']['bytes']and hashlib.sha256(raw).hexdigest()==q['qualified_control_catalog']['sha256'];assert load(source_catalog_path)['analysis']['all_eight_responses_preserved_1e12']
 original_trial=load(previous/'native/native/trial-0.json');new_trial=load(root/'native/native/trial-4.json');assert original_trial['sample_id']!=new_trial['sample_id']and original_trial['pattern_isi']==new_trial['pattern_isi'];write(out/'target-original-control-comparison-scope.json',dict(status='same_identifier_comparison_not_applicable',source_sample_id=original_trial['sample_id'],observed_sample_id=new_trial['sample_id'],source_pattern_hash=original_trial['pattern_hash'],observed_pattern_hash=new_trial['pattern_hash'],pattern_isi_equal=True,model_document_identical=True,waveform_equality_not_claimed=True,original_observations_not_modified=True));events=[]
 predecessor=out/'predecessor';predecessor.mkdir();shutil.copyfile('/home/user/Nmsdk-experiments/Win8-fourth-pulse8-independent-fr639/failure.json',predecessor/'failure-fr639.json')
 for i,t4 in enumerate([.32,.36,.4,.44,.48,.52,.56,.64]):
  trial=load(root/'native/native'/('trial-'+str(i)+'.json'));assert trial['complete']and trial['valid']and not trial['censored']and len(trial['relative_stimulus_times'])==4;assert all(abs(x-y)<1e-9 for x,y in zip(trial['relative_stimulus_times'],[0,.08,.24,t4]));assert(trial['label']=='target')==(i==4);assert all(t>=trial['relative_stimulus_times'][3]for t in trial['relative_spike_times']);events.append(dict(index=i,label=trial['label'],stimuli=trial['relative_stimulus_times'],spikes=trial['relative_spike_times']))
 write(out/'actual-events.json',events);native_records=load(root/'native/process/loaded-files.json');assert len(native_records)==analysis['native_loaded_files']==48
 for record in native_records:
  actual=file_record(root/'actual-native-loaded-bytes'/record['sha256']);assert(actual['size'],actual['sha256'])==(record['size'],record['sha256'])
 for label in ['before','after']:
  for record in load(root/'publisher'/(label+'-loaded-files.json')):
   actual=file_record(root/'publisher/actual-reader-loaded-bytes'/record['sha256']);assert(actual['size'],actual['sha256'])==(record['size'],record['sha256'])

 control_rows=[]
 for record in analysis['controls']:
  role=record['role'];scratch=out/(role+'-controls.git');subprocess.run(['git','init','--bare',str(scratch)],check=True,capture_output=True);subprocess.run(['git','-C',str(scratch),'fetch',str(root/'control-bundles'/(role+'.bundle')),'HEAD:refs/heads/accepted'],check=True,capture_output=True);assert subprocess.check_output(['git','-C',str(scratch),'rev-parse','accepted']).decode().strip()==record['commit']
  names=subprocess.check_output(['git','-C',str(scratch),'ls-tree','-r','--name-only','accepted']).decode().splitlines()
  for name in names:assert(root/'controls'/role/name).read_bytes()==subprocess.check_output(['git','-C',str(scratch),'show','accepted:'+name])
  control_rows.append(dict(role=role,commit=record['commit'],files=len(names),all_bytes_verified=True))
 report=roots['gallery']/'report';manifest=load(report/'manifest.json');assert len(manifest['figures'])==8;images=[]
 for row in manifest['figures']:
  for record in [*row['files'],*row['positive_full_view']['files']]:
   raw=(report/record['name']).read_bytes();assert len(raw)==record['bytes']and hashlib.sha256(raw).hexdigest()==record['sha256'];images.append(record['name'])
 assert len(images)==32 and sum(name.endswith('.png')for name in images)==16 and sum(name.endswith('.svg')for name in images)==16;assert catalogs['gallery']['source_primary']==q['catalogs']['primary'];assert _source_snapshot(source,q['source_commit'])==before;write(out/'source-after.json',before);capture('after');assert shutil.disk_usage('/').free>33*1024**3
 result=dict(kind='actual_Win8_Classic_fourth_pulse8_complete_independent_readback',schema_version=1,source_catalogs=q['catalogs'],qualified_control_catalog=q['qualified_control_catalog'],primary_members=494,gallery_members=98,all_declared_members_restored=True,native_observations=8,counts=audit['metrics']['pooled_counts'],target_full_response_comparison_performed=False,target_sample_identity_differs=True,target_early_output=False,all_actual_input_times_checked=True,actual_native_loaded_files=48,actual_native_and_publisher_loaded_bytes_verified=True,all_four_controls_Git_verified=control_rows,source_before_after_equal=True,model_document_identical_to_previous_control=True,PNG_bytes_verified=16,SVG_bytes_verified=16,new_Train=False,new_calibration=False,original_closed_process_ownership_not_reattested=True,scientific_verdict=None);write(out/'analysis.json',result)
 files={path.relative_to(out).as_posix():path for path in out.rglob('*')if path.is_file()and path!=out/'worker.log'and not any(part in ['package','restored']or part.endswith('.git')for part in path.relative_to(out).parts)}
 for name in ['.gitattributes','worker.py','request.json']:files['controls/'+name]=c/name
 bundle=out/'controls.bundle';subprocess.run(['git','-C',str(c),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files['controls.bundle']=bundle;packed=create_native_bundle(files,out/'evidence',dictionary_bytes=8*1024**2,deduplicate_content=True);catalog=dict(kind='actual_Win8_fourth_pulse8_full_independent_reader_evidence',schema_version=1,objects={name:store(out/'evidence'/name,nas)for name in ['bundle.json','primary.tar.xz']},members=len(packed['members']),analysis=result,reader_controls_commit=subprocess.check_output(['git','-C',str(c),'rev-parse','HEAD']).decode().strip(),reader_loaded_maps_and_bytes_retained=True,acceptance_pending=True,scientific_verdict=None);target=nas/'experiments/2026-11-27/Windows8-Classic-fourth-pulse8-independent-fr646.json';assert not target.exists();raw=(json.dumps(catalog,indent=2)+'\n').encode();target.write_bytes(raw);assert target.read_bytes()==raw;write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=dict(path=str(target),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),primary_members=494,new_native_computation=False))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
