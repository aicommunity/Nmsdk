from pathlib import Path
import os,sys,json,subprocess,shutil,hashlib,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2)+'\n').encode())
def capture(label):
 records=loaded_process_files(os.getpid(),Path(sys.executable));folder=out/'actual-reader-loaded-bytes';folder.mkdir(exist_ok=True)
 for r in records:
  assert file_record(Path(r['path']))==r;p=folder/r['sha256']
  if not p.exists():shutil.copyfile(r['path'],p)
  a=file_record(p);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
 write(out/(label+'-loaded-files.json'),records)
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));before=_source_snapshot(source,q['source_commit']);write(out/'source-before.json',before);capture('before');nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');cp=nas/'experiments/2026-11-27/Linux-owner4-replay16-primary-fr512.json';raw=cp.read_bytes();assert len(raw)==1357 and hashlib.sha256(raw).hexdigest()=='61ecabe1032fba9a90a33a36e4eaf0315276da6f68a23273720d77ff6adb8d68';catalog=json.loads(raw);assert catalog['members']==176;package=out/'package';package.mkdir()
 for n in ['bundle.json','primary.tar.xz']:shutil.copyfile(resolve(catalog['objects'][n],nas),package/n)
 restoration=restore_native_bundle(package/'bundle.json',out/'restored',compatibility=RETAIN_ALIASES);assert restoration['archive_members_verified']==176;root=out/'restored';native=root/'output';assert load(native/'source-before.json')==load(native/'source-after.json')and load(native/'sdk-before.json')==load(native/'sdk-after.json');tests=load(native/'unit-tests.json');assert tests['tests_run']==4 and not tests['failures']and not tests['errors']and not tests['skipped'];rows=[]
 for topology in ['Classic','Branch']:
  directory=native/topology/'run/native';job=load(directory/'job.json');model=job['source_model_data'];assert job['owner_class']=='NNeuronTimeLearner'+('Branch'if topology=='Branch'else'');audit=audit_execution('physical-model-evaluate',directory,job,(model,));assert audit['frozen_model_verified'];write(out/(topology+'-audit.json'),audit);comparisons=[]
  with trial_response_comparison(model,physical_data=True)as compare:
   for i in range(8):
    original=load(root/'inputs'/topology/('trial-'+str(i)+'.json'));observed=load(directory/('trial-'+str(i)+'.json'));assert observed['complete']and observed['valid']and not observed['censored']and len(observed['samples'])==4001;comparisons.append(compare(original,observed))
  assert all(r['response_preserved']for r in comparisons);write(out/(topology+'-comparisons.json'),comparisons)
  for r in load(native/topology/'run/process/loaded-files.json'):
   a=file_record(native/'actual-native-loaded-bytes'/r['sha256']);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
  rows.append(dict(topology=topology,observations=8,all_responses_preserved=True,counts=audit['metrics']['pooled_counts']))
 for label in ['before','after']:
  for r in load(native/(label+'-loaded-files.json')):
   a=file_record(native/'actual-reader-loaded-bytes'/r['sha256']);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
 git=out/'controls.git';subprocess.run(['git','init','--bare',str(git)],check=True,capture_output=True);subprocess.run(['git','-C',str(git),'fetch',str(root/'controls.bundle'),'HEAD:refs/heads/accepted'],check=True,capture_output=True);assert subprocess.check_output(['git','-C',str(git),'rev-parse','accepted']).decode().strip()==catalog['original_controls_commit']
 for name in subprocess.check_output(['git','-C',str(git),'ls-tree','-r','--name-only','accepted']).decode().splitlines():assert(root/'controls'/name).read_bytes()==subprocess.check_output(['git','-C',str(git),'show','accepted:'+name])
 after=_source_snapshot(source,q['source_commit']);assert before==after;write(out/'source-after.json',after);capture('after');write(out/'analysis.json',dict(kind='actual_owner4_replay16_complete_independent_readback',schema_version=1,source_catalog=q['catalog'],members=176,unit_tests=4,observations=16,rows=rows,all_full_responses_preserved=True,actual_native_and_original_reader_bytes_verified=True,source_and_original_SDK_unchanged=True,original_controls_Git_verified=True,independent_source_unchanged=True,new_model_calculation=False,new_calibration=False,scientific_verdict=None));write(out/'terminal.json',dict(execution='completed',validity='valid',members=176,observations=16,all_full_responses_preserved=True,evidence_archival_pending=True,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
