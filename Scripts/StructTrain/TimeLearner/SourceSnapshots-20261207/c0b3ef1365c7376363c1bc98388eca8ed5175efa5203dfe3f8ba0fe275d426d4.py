from pathlib import Path
import json,hashlib,math
base=Path('C:/Projects/TimeLearnerWorker/jobs/windows-elder-fixed-threshold8-a1');root=base/'native'
result=json.loads((base/'native-process-result.json').read_bytes())
assert result['execution']=='completed' and result['all_processes_closed'] and result['cooperative_capture']=='completed'
spec=json.loads((root/'evaluation.json').read_bytes());rows=[];files=[]
for design in spec['trials']:
    path=root/design['observation'];raw=path.read_bytes();o=json.loads(raw)
    assert all(o[k]==design[k] for k in ('sample_id','trial_id','label','pattern_hash'))
    assert o['complete'] and o['valid'] and not o['censored'] and len(o['samples'])==4001
    assert o['model_before']==o['model_after']==spec['model_revision'] and o['frequency_hz']==2000
    assert o['spike_count']==len(o['spike_times']) and all(math.isfinite(v) for v in o['spike_times'])
    events=[t for sample in o['samples'] for t in sample['stimulus_history']]
    assert len(events)==4 and all(b>a for a,b in zip(events,events[1:]))
    rows.append(dict(sample_id=o['sample_id'],label=o['label'],spike_count=o['spike_count'],spike_times=o['spike_times'],
        stimulus_times=events,last_input=events[-1],spike_after_last_input=[t-events[-1] for t in o['spike_times']],
        begin=o['begin'],end=o['end'],complete=o['complete'],valid=o['valid']))
    files.append(dict(path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
assert len(rows)==8 and sum(r['label']=='target' for r in rows)==1
counts=dict(TP=0,FP=0,FN=0,TN=0)
for r in rows:counts[('TP' if r['spike_count'] else 'FN') if r['label']=='target' else ('FP' if r['spike_count'] else 'TN')]+=1
print(json.dumps(dict(scope='raw actual native responses; common full-source audit is still separate',model_revision=spec['model_revision'],
    rows=rows,raw_any_spike_counts=counts,files=files,threshold=0.09874840158355691,
    source_and_model_audit_accepted=False,threshold_reselected=False,scientific_verdict=None)))
