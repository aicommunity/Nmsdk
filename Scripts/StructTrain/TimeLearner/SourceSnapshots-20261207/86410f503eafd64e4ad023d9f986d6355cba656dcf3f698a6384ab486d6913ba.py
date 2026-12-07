from pathlib import Path
import os,sys,json,subprocess,shutil,hashlib,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2)+'\n').encode())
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
  for name in ['bundle.json','primary.tar.xz']:shutil.copyfile(resolve(catalog['objects'][name],nas),package/name)
  restoration=restore_native_bundle(package/'bundle.json',folder/'restored',compatibility=RETAIN_ALIASES);assert restoration['archive_members_verified']==catalog['members'];write(folder/'restoration.json',restoration);roots[role]=folder/'restored'
 assert catalogs['primary']['members']==332 and catalogs['gallery']['members']==145 and catalogs['primary']['observations']==16;root=roots['primary'];rows=[]
 for phase,expected in [('baseline',dict(TP=0,FP=0,FN=1,TN=7)),('confirmation',dict(TP=1,FP=1,FN=0,TN=6))]:
  directory=root/phase/'native';job=load(directory/'job.json');assert job['owner_class']=='NNeuronTimeLearner';audit=audit_execution('physical-model-evaluate',directory,job,(job['source_model_data'],));assert audit['frozen_model_verified']and all(audit['metrics']['pooled_counts'][k]==v for k,v in expected.items());write(out/(phase+'-audit.json'),audit);rows.append(dict(phase=phase,counts=audit['metrics']['pooled_counts'],observations=8))
  for i in range(8):
   obs=load(directory/('trial-'+str(i)+'.json'));assert obs['complete']and obs['valid']and not obs['censored']and len(obs['samples'])==4001
 target=load(root/'confirmation/native/trial-0.json');foil=load(root/'confirmation/native/trial-4.json');assert target['relative_spike_times']==[.4835]and abs(foil['relative_spike_times'][0]-.4815)<1e-12
 for row in catalogs['primary']['native_capture_inventory']:
  records=load(root/row['path']);assert len(records)==row['files']==28
  for r in records:
   a=file_record(root/'actual-native-loaded-bytes'/r['sha256']);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
 assert len(catalogs['primary']['native_capture_inventory'])==4
 for label in ['before','after']:
  for r in load(root/'publisher'/(label+'-loaded-files.json')):
   a=file_record(root/'publisher/actual-reader-loaded-bytes'/r['sha256']);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
 assert load(root/'publisher/source-before.json')==load(root/'publisher/source-after.json');report=roots['gallery']/'report';manifest=load(report/'manifest.json');assert len(manifest['figures'])==16;images=[]
 for row in manifest['figures']:
  for r in [*row['files'],*row['positive_full_view']['files']]:
   raw=(report/r['name']).read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256'];images.append(r['name'])
 assert len(images)==64 and sum(n.endswith('.png')for n in images)==32 and sum(n.endswith('.svg')for n in images)==32;assert catalogs['gallery']['source_primary']['sha256']==q['catalogs']['primary']['sha256'];after=_source_snapshot(source,q['source_commit']);assert before==after;write(out/'source-after.json',after);capture('after');write(out/'analysis.json',dict(kind='actual_Classic_Count8_recognition332_gallery145_independent_readback',schema_version=1,source_catalogs=q['catalogs'],primary_members=332,gallery_members=145,observations=16,rows=rows,PNG_bytes_verified=32,SVG_bytes_verified=32,actual_four_main_native_byte_sets_verified=True,actual_primary_reader_bytes_verified=True,original_source_unchanged=True,independent_source_unchanged=True,target_response_ms=483.5,only_FP_response_ms=481.5,last_input_ms=480,original_process_ownership_not_reattested=True,new_model_calculation=False,scientific_verdict=None));write(out/'terminal.json',dict(execution='completed',validity='valid',members=477,observations=16,all_primary_audits_passed=True,evidence_archival_pending=True,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
