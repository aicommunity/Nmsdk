from pathlib import Path
from io import BytesIO
import sys,os,json,time,runpy
sys.dont_write_bytecode=True
actor=Path('/home/user/Nmsdk');sys.path.insert(0,str(actor))
out=Path('/home/user/Nmsdk-experiments/Branch-followups-independent-fr378')
os.environ['MPLCONFIGDIR']=str(out/'mpl-cache')
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import numpy,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.backends.backend_svg,matplotlib.backends.backend_agg
f=plt.figure();f.savefig(BytesIO(),format='png');f.savefig(BytesIO(),format='svg');plt.close(f)
assert sys.argv[-2]=='--timelearner-capture-directory'
capture=Path(sys.argv[-1]);phase=sys.argv[1]
identity=dict(kind='native_runtime_capture_ready',schema_version=1,pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19])
(capture/'reader-ready-maps.txt').write_text(Path('/proc/self/maps').read_text())
(capture/'capture-ready.pending').write_text(json.dumps(identity));(capture/'capture-ready.pending').rename(capture/'capture-ready.json')
deadline=time.monotonic()+30
while not(capture/'capture-ack.json').is_file() and time.monotonic()<deadline:time.sleep(.01)
assert json.loads((capture/'capture-ack.json').read_bytes())==dict(identity,kind='native_runtime_capture_ack')
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8')as s:json.dump(v,s,ensure_ascii=False,indent=2,allow_nan=False);s.write('\n')
from Scripts.StructTrain.TimeLearner.runtime import file_record
if phase=='prepare':
 from Scripts.StructTrain.TimeLearner.archived_physical_evaluation import read_source
 from Scripts.StructTrain.TimeLearner.prepared_physical_repeat import compare_closed
 from Scripts.StructTrain.TimeLearner.prepared_physical_study import declare
 from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
 from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
 from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
 from Scripts.StructTrain.TimeLearner.closed_physical_gallery import prepare
 nas=Path('/mnt/nmsdk-structtrain-archive');fixture=load(Path('/home/user/Nmsdk-builds/archive-repeat-validation-fr288/fixture.json'))
 source=read_source(fixture['source']);observed=read_source(fixture['observed'])
 b=dict(source_records=source['records'],model_revision=source['model']['model_revision'],absolute_tolerance=1e-12,source_counts=source['metrics']['pooled_counts'],threshold=source['metrics']['effective_threshold'],training_certificate_transferred=False,calibration_confirmed=False)
 proof=compare_closed(source,observed,b);write(out/'source-eight-response-recheck.json',proof)
 meta_pack=nas/'operations/timelearner/Branch-proof-metadata-transfer-fr300';meta_result=load(meta_pack/'producer-result.json')
 assert load(meta_pack/'terminal.json')['execution']=='completed' and meta_result['members']==25
 for n,r in meta_result['objects'].items():
  a=file_record(meta_pack/n);assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
 receipt=restore_native_bundle(meta_pack/'bundle.json',out/'source-proof-metadata',compatibility=RETAIN_ALIASES);assert receipt['archive_members_verified']==25;write(out/'source-proof-metadata-restoration.json',receipt)
 meta=out/'source-proof-metadata';root=out/'restored';cat=load(out/'input-package/source-catalog.json');prereg=load(root/'coordinator/preregistration.json');assert prereg['source_model_revision']==observed['model']['model_revision']=='007f82de139e7c4e3bfdbc7a8351b306003dcd8eeb39854e66b3ec39ee8b6970'
 assert load(root/'source-current-repeat-binding.json')==load(meta/'actual-repeat-controls/repeat-binding.json')
 assert load(meta/'actual-repeat/repeat-terminal.json')['comparisons']==proof['comparisons']
 available={}
 for folder in [root,Path(fixture['observed']['restored_root']),meta]:
  for p in folder.rglob('*'):
   if p.is_file():
    a=file_record(p);available.setdefault((a['size'],a['sha256']),[]).append(str(p))
 for row in load(root/'loaded-files-inventory.json'):
  a=file_record(root/row['primary_member']);r=row['record'];assert(a['size'],a['sha256'])==(r['size'],r['sha256'])
 roles=load(root/'process-role-states.json');assert len(roles)==4
 for row in roles:
  assert(row['runtime_provenance'],row['captured_files'])==(('loaded_files_captured',47)if row['role']=='process'else('not_captured',0))
 analyses=[];cases=[];all_patterns={}
 for declaration in prereg['phases']:
  phase_id=declaration['phase'];native=root/'runs'/phase_id/'native';control=root/'controls'/phase_id;spec=load(control/'specification.json');runtime=load(control/'runtime.json');job=load(native/'job.json');model=load(native/'model.json')
  assert model==load(native/'model-after.json')==job['source_model_data']==observed['model']==load(root/'inputs'/phase_id/'model.json')
  expected,design,condition=declare(observed['job'],declaration['name'],spec['study'],runtime,threshold=spec['threshold'],memory_bytes=spec['memory_bytes'],wall_seconds=spec['maximum_wall_seconds'])
  assert expected==job==load(root/'inputs'/phase_id/'job.json') and design==load(control/'design.json') and condition==load(control/'condition.json')
  assert job['sha256']==declaration['job_sha256']==spec['job_sha256'] and condition['condition_fingerprint']==declaration['condition_fingerprint']==spec['condition_fingerprint']
  bound=[]
  for p,r in spec['source_records'].items():
   assert p==r['path'] and(r['size'],r['sha256'])in available
   bound.append(dict(original=r,matching_archived_files=available[(r['size'],r['sha256'])]))
  audit=audit_execution('physical-model-evaluate',native,job,(model,));assert audit==load(root/'runs'/phase_id/'audit.json') and audit['frozen_model_verified'] and audit['metrics']['validity']=='valid'
  metrics=audit['metrics'];assert len(metrics['trials'])==declaration['expected_trials'] and metrics['effective_threshold']==prereg['threshold']
  assert metrics['pooled_counts']==next(p['counts']for p in cat['phases']if p['phase']==phase_id)
  source_target=next(load(observed['output']/'native'/('trial-'+str(i)+'.json'))for i,t in enumerate(observed['job']['trials'])if t['label']=='target')
  target_i=next(i for i,t in enumerate(job['trials'])if t['label']=='target');target=load(native/('trial-'+str(target_i)+'.json'))
  with trial_response_comparison(model,physical_data=True)as compare:target_comparison=compare(source_target,target)
  assert target_comparison['response_preserved'] and len(target['samples'])==4001
  rows=[]
  for i,(t,m)in enumerate(zip(job['trials'],metrics['trials'])):
   trial=load(native/('trial-'+str(i)+'.json'));assert trial['trial_id']==t['trial_id']==m['trial_id']
   all_patterns.setdefault(trial['pattern_hash'],[]).append(dict(phase=phase_id,index=i,label=t['label'],classification=m['classification']))
   rows.append(dict(index=i,trial_id=t['trial_id'],sample_id=t['sample_id'],label=t['label'],pattern_hash=trial['pattern_hash'],pattern_isi=trial['pattern_isi'],relative_stimulus_ms=[(x-trial['stimulus_onset'])*1000 for x in trial['stimulus_times']],relative_spike_ms=[(x-trial['stimulus_onset'])*1000 for x in trial['spike_times']],classification=m['classification'],sample_count=len(trial['samples'])))
  analyses.append(dict(phase=phase_id,counts=metrics['pooled_counts'],threshold=metrics['effective_threshold'],target_index=target_i,condition_fingerprint=condition['condition_fingerprint'],target_full_response=target_comparison,source_records_content_verified=bound,trials=rows))
  cases.append(dict(id=phase_id,scale_group='branch-007f-fixed-model',title_mode='pattern',native_directory=str(native),bundle=file_record(out/'input-package/bundle.json'),primary=cat['objects']['primary.tar.xz'],primary_member_prefix='runs/'+phase_id+'/native',source_catalog=dict(relative_path='experiments/2026-11-27/Branch-Windows14-followups35-primary-fr376.json',bytes=4249,sha256='4d120e1ee5681938c7e81ea9010fedcb0f64070cd999391265e9a635f08a11c6')))
 overlaps=[dict(pattern_hash=h,occurrences=v)for h,v in all_patterns.items()if len(v)>1]
 assert len(analyses)==2 and sum(len(a['trials'])for a in analyses)==35
 write(out/'independent-analysis.json',dict(kind='timelearner_Branch_fixed_model_followups_independent_analysis',schema_version=1,source_model_revision=prereg['source_model_revision'],threshold=prereg['threshold'],analyses=analyses,overlapping_patterns=overlaps,counts_not_pooled=True,original_target_is_positive_control=True,independent_positive_holdout=False,new_training=False,new_calibration=False,all_main_native_loaded_bytes_verified=True,auxiliary_CLI_capture_gap_retained=True,original_process_ownership_reattested=False,scientific_verdict=None))
 write(out/'plan.json',dict(kind='timelearner_closed_physical_gallery_plan',schema_version=1,cases=cases));prepared=prepare(out/'plan.json',out/'report');assert prepared['observations']==35
elif phase=='render':
 sys.argv=['Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials','--sources',str(out/'report/sources.json'),'--output',str(out/'report/figures')];runpy.run_module(sys.argv[0],run_name='__main__')
 assert len(list((out/'report/figures').glob('*.png')))==70 and len(list((out/'report/figures').glob('*.svg')))==70
else:raise ValueError('unknown phase')
write(capture/'python-modules.json',{n:file_record(Path(m.__file__))for n,m in list(sys.modules.items())if getattr(m,'__file__',None)and Path(m.__file__).is_file()})
