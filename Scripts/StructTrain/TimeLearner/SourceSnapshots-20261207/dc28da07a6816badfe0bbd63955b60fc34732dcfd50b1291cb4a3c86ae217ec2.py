from pathlib import Path
import hashlib,json,math
import os
if os.name=='nt':b=Path('C:/Projects/TimeLearnerWorker');r=b/'jobs/windows-prepared-long-model-baseline-a5'
else:b=Path('/media/user/Data/TimeLearnerRefactor');r=b/'readbacks/s11-prepared-long-model-baseline-m40-a3'
native=r/'native';e=json.loads((native/'execution.json').read_bytes());s=json.loads((native/'evaluation.json').read_bytes());assert e['execution']=='completed' and len(s['trials'])==8;records={v['path']:v for v in e['artifacts']};rows=[]
for t in s['trials']:
 p=native/t['observation'];raw=p.read_bytes();assert len(raw)==records[p.name]['bytes'] and hashlib.sha256(raw).hexdigest()==records[p.name]['sha256'];v=json.loads(raw);assert v['complete'] and v['valid'] and not v['censored'] and v['spike_count']==len(v['spike_times']);assert v['model_before']==v['model_after']==s['model_revision'];assert all(v[k]==t[k] for k in ('trial_id','sample_id','label','pattern_hash'))
 values=[x['lt_potential'] for x in v['samples']];assert values and all(type(x) in (int,float) and math.isfinite(x) for x in values);somas=[x['soma'] for x in v['samples']];assert all(len(x)==len(somas[0]) and len(x)>0 and all(math.isfinite(n) for n in x) for x in somas)
 frame=max(range(len(values)),key=values.__getitem__);rows.append(dict(trial_id=v['trial_id'],sample_id=v['sample_id'],label=v['label'],pattern_hash=v['pattern_hash'],begin=v['begin'],end=v['end'],samples=len(values),spike_count=v['spike_count'],spike_times=v['spike_times'],lt_maximum=values[frame],maximum_time=v['samples'][frame]['time'],soma_maxima=[max(x[i] for x in somas) for i in range(len(somas[0]))],threshold_potential_source=v['threshold_potential_source']))
assert len({x['trial_id'] for x in rows})==8 and sum(x['label']=='target' for x in rows)==1;target=next(x['lt_maximum'] for x in rows if x['label']=='target');foils=[x['lt_maximum'] for x in rows if x['label']=='foil'];below=[x for x in foils if x<target];proposal=None
if below:
 low=max(below);threshold=low+(target-low)/2;proposal=dict(threshold=threshold,target_maximum=target,lower_foil_maximum=low,full_matrix_margin=target-max(foils),nonspiking_proxy=dict(TP=1,FN=0,FP=sum(x>=threshold for x in foils),TN=sum(x<threshold for x in foils)),actual_threshold_confirmation_required=True)
print(json.dumps(dict(kind='timelearner_complete_native_primary_readback',schema_version=1,job=r.name,model_revision=s['model_revision'],execution_kind=e['kind'],evaluation_spec_keys=list(s),rows=rows,proposal=proposal,primary_sha256_checked=True,full_model_source_analysis_still_pending=True,classification_verdict=None,training_completed=False,scientific_verdict=None)))
