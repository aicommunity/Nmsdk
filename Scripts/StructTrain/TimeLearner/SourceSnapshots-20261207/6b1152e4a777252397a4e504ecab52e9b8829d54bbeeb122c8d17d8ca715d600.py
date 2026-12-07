from pathlib import Path
import sys,json
base=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(base/'source-cross-platform-recognition-images-a2'))
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_diagnostic_evaluation
root=base/'jobs/windows-elder-frozen-heldout4-a1'
result=load(root/'native-process-result.json');assert result['execution']=='completed' and result['validity']=='valid' and result['all_processes_closed']
spec,observations=load_diagnostic_evaluation(root/'native/evaluation.json')
revision='3e7234958d0539f9ee022580ab6149ea4255cb5536a6c9123e75f226ba9d7985'
assert len(observations)==4 and spec['model_revision']==revision
rows=[];counts=dict(TP=0,FP=0,FN=0,TN=0)
for observation in observations:
    o=observation;assert o['complete'] and o['valid'] and not o['censored'] and len(o['samples'])==4001 and o['model_before']==o['model_after']==revision
    inputs=o['stimulus_times'];spikes=o['spike_times'];assert len(inputs)==4 and len(spikes)==o['spike_count']
    key=('TP' if spikes else 'FN') if o['label']=='target' else ('FP' if spikes else 'TN');counts[key]+=1
    rows.append(dict(sample_id=o['sample_id'],label=o['label'],classification_from_actual_spikes=key,spike_times=spikes,stimulus_times=inputs,
        delays_after_last_input=[v-inputs[-1] for v in spikes],complete=True,valid=True,samples=len(o['samples'])))
print(json.dumps(dict(scope='raw actual native observations; full common source/model/scorer audit is separate and still pending',model_revision=revision,
    threshold=.09874840158355691,counts=counts,rows=rows,files=[file_record(root/'native'/trial['observation']) for trial in spec['trials']],
    seen_target_control=True,unseen_foils=3,training_completed=False,full_common_audit_accepted=False,scientific_verdict=None)))
