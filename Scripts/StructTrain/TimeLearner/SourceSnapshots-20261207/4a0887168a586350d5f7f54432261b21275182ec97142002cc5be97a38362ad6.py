from pathlib import Path
import json,sys,traceback
c=Path(sys.argv[1]);d=json.loads((c/'declaration.json').read_bytes());sys.path.insert(0,d['actor']);sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job
from Scripts.StructTrain.TimeLearner.native_evidence import require
from Scripts.StructTrain.TimeLearner.runtime import file_record
try:
 inputs=Path(d['inputs']);require(file_record(inputs/'job.json')['sha256']==d['job_file_sha256'] and file_record(inputs/'model.json')['sha256']==d['source_file_sha256'],'data_replay_inputs_changed');policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=d['native_memory_bytes'],tasks=128,cooperative_capture=True);result=run_job('physical-model-evaluate',inputs/'job.json',inputs/'model.json',c/'runtime.json',Path(d['output']),d['maximum_native_wall_seconds'],process_policy=policy);require(result['execution']=='completed' and result['validity']=='valid','data_replay_pipeline_invalid');metrics=result['analysis']['metrics'];require(metrics['model_revision']==d['source_model_revision'] and metrics['data_only'] and len(metrics['trials'])==8,'data_replay_scope_changed');native=Path(d['output'])/'native';original=Path(d['source_original']);rows=[]
 for index in range(8):
  a=json.loads((original/f'trial-{index}.json').read_bytes());z=json.loads((native/f'trial-{index}.json').read_bytes());require(all(a[k]==z[k] for k in ('trial_id','sample_id','label','pattern_hash','pattern_isi','stimulus_times','spike_times','spike_count','model_before','model_after')),'data_replay_identity_or_events_changed');require(len(a['samples'])==len(z['samples']),'data_replay_sample_count_changed');maximum=0.
  for left,right in zip(a['samples'],z['samples']):
   require(set(left)==set(right),'data_replay_sample_shape_changed')
   for key in left:
    x,y=left[key],right[key];require(type(x)==type(y),'data_replay_sample_type_changed')
    if isinstance(x,list):require(len(x)==len(y),'data_replay_vector_changed');maximum=max(maximum,max([abs(u-v) for u,v in zip(x,y)],default=0.))
    elif isinstance(x,(int,float)):maximum=max(maximum,abs(x-y))
    else:require(x==y,'data_replay_sample_metadata_changed')
  require(maximum<=1e-12,'data_replay_waveform_changed');rows.append(dict(trial_id=z['trial_id'],samples=len(z['samples']),maximum_absolute_sample_difference=maximum,spike_count=z['spike_count']))
 (c/'comparison.json').write_text(json.dumps(dict(kind='actual_classic_recognition_DATA_replay_comparison',schema_version=1,counts=metrics['pooled_counts'],model_revision=metrics['model_revision'],source_model_data_sha256=d['source_package_sha256'],rows=rows,all_eight_waveforms_and_events_preserved=True,original_capture_failure_reclassified=False,training_certificate_transferred=False,independently_heldout_evaluation=False,scientific_verdict=None),indent=2)+'\n')
except BaseException as error:
 (c/'worker-exception.json').write_text(json.dumps(dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None),indent=2)+'\n');raise
