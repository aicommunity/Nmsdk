from pathlib import Path
import os,sys,json,subprocess,shutil,hashlib,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES,create_native_bundle
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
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
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));before=_source_snapshot(source,q['source_commit']);write(out/'source-before.json',before);capture('before');nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');catalogs={};roots={}
 for role,ref in q['catalogs'].items():
  p=nas/ref['relative_path'];raw=p.read_bytes();assert len(raw)==ref['bytes']and hashlib.sha256(raw).hexdigest()==ref['sha256'];catalog=load(p);catalogs[role]=catalog;folder=out/role;folder.mkdir();package=folder/'package';package.mkdir()
  for name in['bundle.json','primary.tar.xz']:shutil.copyfile(resolve(catalog['objects'][name],nas),package/name)
  restoration=restore_native_bundle(package/'bundle.json',folder/'restored',compatibility=RETAIN_ALIASES);assert restoration['archive_members_verified']==catalog['members'];write(folder/'restoration.json',restoration);roots[role]=folder/'restored'
 assert catalogs['primary']['observations']==18 and catalogs['primary']['new_negative_patterns']==7 and catalogs['primary']['known_negative_controls']==2;root=roots['primary'];rows=[]
 for case,N,expected in [('control',8,dict(TP=1,FP=1,FN=0,TN=6)),('second-pulse',10,dict(TP=1,FP=6,FN=0,TN=3))]:
  native=root/case/'run/native';job=load(native/'job.json');model=job['source_model_data'];assert model['model_revision']==q['model_revision'];audit=audit_execution('physical-model-evaluate',native,job,(model,));assert audit['frozen_model_verified']and all(audit['metrics']['pooled_counts'][k]==v for k,v in expected.items())and audit['metrics']['effective_threshold']==q['threshold'];write(out/(case+'-audit.json'),audit);rows.append(dict(case=case,counts=audit['metrics']['pooled_counts'],observations=N))
  for i in range(N):
   observation=load(native/('trial-'+str(i)+'.json'));assert observation['complete']and observation['valid']and not observation['censored']
  records=load(root/case/'run/process/loaded-files.json');assert len(records)==28
  for r in records:
   actual=file_record(root/'actual-native-loaded-bytes'/r['sha256']);assert(actual['size'],actual['sha256'])==(r['size'],r['sha256'])
 for label in['before','after']:
  for r in load(root/'publisher'/(label+'-loaded-files.json')):
   actual=file_record(root/'publisher/actual-reader-loaded-bytes'/r['sha256']);assert(actual['size'],actual['sha256'])==(r['size'],r['sha256'])
 design=load(root/'controls/producer/request.json');known={r['pattern_hash']for r in design['control_patterns']};unseen={r['pattern_hash']for r in design['patterns']}-known;assert len(unseen)==7;second=load(out/'second-pulse-audit.json')['metrics']['trials'];declared={r['sample_id']:r for r in load(root/'second-pulse/run/native/job.json')['trials']};new_rows=[r for r in second if declared[r['sample_id']]['pattern_hash']in unseen];assert len(new_rows)==7 and sum(r['classification']=='FP'for r in new_rows)==5 and sum(r['classification']=='TN'for r in new_rows)==2;write(out/'heldout-negative-seven.json',dict(rows=new_rows,FP=5,TN=2,threshold_not_retuned=True,previously_seen_positive=True))
 old_catalog_path=nas/'experiments/2026-11-27/M40-Classic-Count8-recognition16-primary-fr517.json';raw=old_catalog_path.read_bytes();assert len(raw)==9828 and hashlib.sha256(raw).hexdigest()=='54bdee06361776eb48675b27a816189c6969127507b30541d17a104455b95418';old_catalog=json.loads(raw);old_bundle=load(resolve(old_catalog['objects']['bundle.json'],nas));reference=Path('/home/user/Nmsdk-experiments/Classic-recognition-independent-fr541/primary/restored/confirmation/native');model=load(root/'source-physical-model.json')
 from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
 with trial_response_comparison(model,physical_data=True)as compare:
  comparisons=[]
  for i in range(8):
   ref=reference/('trial-'+str(i)+'.json');record=old_bundle['members']['confirmation/native/'+ref.name];actual=file_record(ref);assert(actual['size'],actual['sha256'])==(record['bytes'],record['sha256']);comparisons.append(compare(load(ref),load(root/'control/run/native'/ref.name)))
 assert all(r['response_preserved']for r in comparisons);write(out/'control-eight-source-comparisons.json',comparisons)
 assert load(root/'publisher/source-before.json')==load(root/'publisher/source-after.json');report=roots['gallery']/'report';manifest=load(report/'manifest.json');assert len(manifest['figures'])==18;images=[]
 for row in manifest['figures']:
  for r in[*row['files'],*row['positive_full_view']['files']]:
   raw=(report/r['name']).read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256'];images.append(r['name'])
 assert len(images)==72 and sum(n.endswith('.png')for n in images)==36 and sum(n.endswith('.svg')for n in images)==36;assert catalogs['gallery']['source_primary']['sha256']==q['catalogs']['primary']['sha256'];assert _source_snapshot(source,q['source_commit'])==before;write(out/'source-after.json',before);capture('after');analysis=dict(kind='actual_Classic_Count8_second_pulse18_independent_readback',source_catalogs=q['catalogs'],primary_members=catalogs['primary']['members'],gallery_members=catalogs['gallery']['members'],observations=18,rows=rows,PNG_bytes_verified=36,SVG_bytes_verified=36,actual_native_loaded_byte_sets_verified=2,actual_primary_reader_bytes_verified=True,independent_source_unchanged=True,original_process_ownership_not_reattested=True,new_model_calculation=False,all_18_observations_completed=True,scientific_verdict=None);write(out/'analysis.json',analysis)
 files={p.relative_to(out).as_posix():p for p in out.rglob('*')if p.is_file()and p!=out/'worker.log'and not any(part in['package','restored']for part in p.relative_to(out).parts)}
 for name in['.gitattributes','worker.py','request.json']:files['controls/'+name]=c/name
 controlbundle=out/'controls.bundle';subprocess.run(['git','-C',str(c),'bundle','create',str(controlbundle),'HEAD'],check=True,capture_output=True);files['controls.bundle']=controlbundle
 packed=create_native_bundle(files,out/'evidence',dictionary_bytes=8*1024**2,deduplicate_content=True);catalog=dict(kind='Classic_Count8_second_pulse18_primary_and_gallery_independently_read',schema_version=1,analysis=analysis,reader_controls_commit=subprocess.check_output(['git','-C',str(c),'rev-parse','HEAD']).decode().strip(),reader_evidence={name:store(out/'evidence'/name,nas)for name in['bundle.json','primary.tar.xz']},reader_members=len(packed['members']),reader_loaded_maps_and_bytes_retained=True,visual_review_complete=False,scientific_verdict=None);target=nas/'experiments/2026-11-27/Classic-Count8-second-pulse18-independent-fr586.json';assert not target.exists();raw=(json.dumps(catalog,indent=2)+'\n').encode();target.write_bytes(raw);assert target.read_bytes()==raw;write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=dict(path=str(target),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),observations=18))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
