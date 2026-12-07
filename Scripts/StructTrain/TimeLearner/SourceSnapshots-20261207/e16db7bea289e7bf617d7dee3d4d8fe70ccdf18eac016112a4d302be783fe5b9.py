from pathlib import Path
import json,hashlib
root=Path('C:/Projects/TimeLearnerWorker/jobs/windows-elder-single-sweep-baseline8-a1/native')
evaluation=json.loads((root/'evaluation.json').read_bytes())
rows=[];files=[]
for design in evaluation['trials']:
    path=root/design['observation'];assert path.is_file() and path.stat().st_size<8*1024**2
    raw=path.read_bytes();item=json.loads(raw)
    assert all(item[k]==design[k] for k in ('trial_id','sample_id','label','pattern_hash'))
    assert item['complete'] and item['valid'] and not item['censored'] and len(item['samples'])==4001
    assert item['model_before']==item['model_after']==evaluation['model_revision']
    assert item['reset_policy']=='reset_per_trial' and item['frequency_hz']==2000
    assert item['spike_count']==len(item['spike_times'])
    values=[sample['lt_potential'] for sample in item['samples']]
    assert all(isinstance(v,(int,float)) and v==v and abs(v)!=float('inf') for v in values)
    index=max(range(len(values)),key=values.__getitem__)
    rows.append({'sample_id':item['sample_id'],'label':item['label'],'spike_count':item['spike_count'],
        'spike_times':item['spike_times'],'lt_maximum':values[index],'lt_peak_time':item['samples'][index]['time'],
        'pattern_isi':item['pattern_isi'],'pattern_hash':item['pattern_hash']})
    files.append({'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
assert len(rows)==8 and sum(row['label']=='target' for row in rows)==1
target=next(row['lt_maximum'] for row in rows if row['label']=='target')
lower=[row['lt_maximum'] for row in rows if row['label']=='foil' and row['lt_maximum']<target]
proposal=None
if target>0 and lower:
    boundary=max(lower);value=boundary+(target-boundary)/2
    assert boundary<value<target
    proposal={'rule':'midpoint_of_target_maximum_and_highest_strictly_lower_foil_maximum',
        'threshold':value,'lower_peak':boundary,'upper_peak':target,
        'nonspiking_proxy':{'TP':1,'FN':0,'FP':sum(row['lt_maximum']>=value for row in rows if row['label']=='foil'),
            'TN':sum(row['lt_maximum']<value for row in rows if row['label']=='foil')}}
print(json.dumps({'scope':'raw retained complete trial facts; full source/recognition audit still separate',
    'model_revision':evaluation['model_revision'],'rows':rows,'retained_trial_files':files,
    'threshold_hypothesis':proposal,'source_training_audit_accepted':False,'calibrated':False,
    'protocol':'historical_same_matrix','scientific_verdict':None}))
