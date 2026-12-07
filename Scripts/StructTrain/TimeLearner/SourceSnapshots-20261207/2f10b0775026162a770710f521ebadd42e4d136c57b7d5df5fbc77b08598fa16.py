from pathlib import Path
import os,sys,json,subprocess,hashlib,shutil,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sys.path.insert(0,str(source));out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution,audit_run_manifest
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store

def load(p):return json.loads(p.read_bytes())
def write(p,z):p.write_bytes((json.dumps(z,indent=2,allow_nan=False)+'\n').encode())
def closed(owner):
 try:s=Path('/proc',str(owner['pid']),'stat').read_text().rsplit(')',1)[1].split();return s[19]!=str(owner['start_ticks'])or s[0]in('Z','X')or Path('/proc/sys/kernel/random/boot_id').read_text().strip()!=owner['boot_id']
 except FileNotFoundError:return True
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));before=_source_snapshot(source,q['source_commit']);write(out/'source-before.json',before);previous=Path(q['original_output']);remainder=Path(q['remainder_output']);request=load(Path(q['remainder_controls'])/'request.json');assert closed(load(previous/'owner.json'))and closed(load(remainder/'owner.json'));terminal=load(remainder/'terminal.json');assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['observations']==128 and len(terminal['rows'])==16;assert(previous/'failure.json').is_file();assert shutil.disk_usage(out).free>5*1024**3;model_path=Path(q['model_path']);model=load(model_path);assert model['model_revision']==request['model_revision'];files={};rows=[]
 for label,root in [('original',previous),('remainder',remainder)]:
  for p in root.rglob('*'):
   if p.is_file():files['source-runs/'+label+'/'+p.relative_to(root).as_posix()]=p
 for path,record in load(remainder/'source-file-records.json').items():
  assert file_record(Path(path))==record;files['declared-inputs/'+record['sha256']+'-'+Path(path).name]=Path(path)
 for row in terminal['rows']:
  case=row['case'];old=previous/case;new=remainder/case;actual=old if(old/'terminal.json').is_file()else new;role='original'if actual==old else'remainder';assert inspect(actual/'run/process/contained')['all_processes_closed'];assert audit_run_manifest(actual/'run/run-manifest.json')['run_evidence_consistent'];job=load(actual/'job.json');audit=audit_execution('physical-model-evaluate',actual/'run/native',job,(model,));assert audit['frozen_model_verified']and audit['metrics']['pooled_counts']==row['counts']and audit['metrics']['effective_threshold']==request['threshold'];write(out/(case+'-audit.json'),audit);_,observations=load_physical_model_data_evaluation(actual/'run/native/evaluation.json');by_id={z['trial_id']:z for z in observations};ordered=[by_id[z['trial_id']]for z in job['trials']];assert len(ordered)==len(by_id)==8
  timing=[dict(trial_id=z['trial_id'],sample_id=z['sample_id'],reset_policy=z['reset_policy'],stimulus_times=z['stimulus_times'],spike_times=z['spike_times'])for z in ordered];assert timing==row['actual_timing_and_events'];target=[z for z in ordered if z['label']=='target'];assert len(target)==1;target=target[0];last=target['stimulus_times'][-1];first=target['stimulus_times'][0]
  for record in load(actual/'run/process/loaded-files.json'):
   p=(previous if role=='original'else remainder)/'actual-native-loaded-bytes'/record['sha256'];assert file_record(p)['sha256']==record['sha256']and p.stat().st_size==record['size']
  rows.append(dict(case=case,source_role=role,relative_native='source-runs/'+role+'/'+case+'/run/native',counts=row['counts'],target_position=row['design']['target_position'],following_trial_reset_policy=row['design']['following_trial_reset_policy'],target_spike_times_from_first_input=[t-first for t in target['spike_times']],target_output_before_fourth=any(t<last for t in target['spike_times']),actual_onset_intervals=[b['stimulus_times'][0]-a['stimulus_times'][0]for a,b in zip(ordered,ordered[1:])],final_quiet_tail_seconds=row['final_quiet_tail_seconds'],observations=8,frozen_model_verified=True))
  write(out/'progress.json',dict(complete_cases=len(rows),total_cases=16,observations=len(rows)*8));assert shutil.disk_usage(out).free>4.5*1024**3
 assert {z['target_position']for z in rows}==set(range(8))and all(sum(r['target_position']==i for r in rows)==2 for i in range(8));assert sum(r['source_role']=='original'for r in rows)==9 and sum(r['source_role']=='remainder'for r in rows)==7
 controls={ 'original':Path(q['original_controls']),'remainder':Path(q['remainder_controls']),'publisher':c};control_rows=[]
 for role,folder in controls.items():
  head=subprocess.check_output(['git','-C',str(folder),'rev-parse','HEAD']).decode().strip();bundle=out/(role+'-controls.bundle');subprocess.run(['git','-C',str(folder),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files['control-bundles/'+role+'.bundle']=bundle
  for name in subprocess.check_output(['git','-C',str(folder),'ls-tree','-r','--name-only','HEAD']).decode().splitlines():assert(folder/name).read_bytes()==subprocess.check_output(['git','-C',str(folder),'show','HEAD:'+name]);files['controls/'+role+'/'+name]=folder/name
  control_rows.append(dict(role=role,commit=head))
 result=dict(kind='Classic_frozen_all_target_positions_short_cadence_complete128_primary',schema_version=1,rows=rows,observations=128,original_observations_reused=72,new_observations=56,source_model_revision=request['model_revision'],fixed_threshold=request['threshold'],frequency_hz=2000,pattern_count_per_condition=8,controls=control_rows,all16_production_audits_valid=True,all_process_groups_closed=True,all_actual_native_loaded_bytes_verified=True,new_Train=False,new_calibration=False,new_patterns=False,independent_stochastic_repetitions=False,all_temporal_figures_pending=True,independent_readback_pending=True,scientific_verdict=None);write(out/'analysis.json',result);assert _source_snapshot(source,q['source_commit'])==before;write(out/'source-after.json',before);loaded=loaded_process_files(os.getpid(),Path(sys.executable));write(out/'publisher-loaded-files.json',loaded)
 for record in loaded:assert file_record(Path(record['path']))==record;files['actual-publisher-loaded-bytes/'+record['sha256']]=Path(record['path'])
 for p in out.iterdir():
  if p.is_file()and p.name!='worker.log':files['publisher/'+p.name]=p
 packed=create_native_bundle(files,out/'evidence',dictionary_bytes=8*1024**2,deduplicate_content=True);assert shutil.disk_usage(out).free>4*1024**3;nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert load(nas/'archive.root.json')['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive';cat=dict(kind=result['kind'],schema_version=1,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],objects={name:store(out/'evidence'/name,nas)for name in ['bundle.json','primary.tar.xz']},analysis=result,source_before_after_equal=True,main_native_loaded_maps_and_actual_bytes_preserved=True,auxiliary_publisher_loaded_map_captured=True,independent_readback_pending=True,all_temporal_figures_pending=True,scientific_verdict=None);p=nas/'experiments/2026-11-28/Elder-Classic-all-target-positions128-primary-fr744.json';assert not p.exists();raw=(json.dumps(cat,indent=2)+'\n').encode();p.write_bytes(raw);assert p.read_bytes()==raw;write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),observations=128,members=len(packed['members'])))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
