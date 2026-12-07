from pathlib import Path
import json
b=Path('C:/Projects/TimeLearnerWorker');name='windows-branch-count-two-sweeps-g2';c=b/'controls'/name;o=b/'jobs'/name;v=dict(job=name)
for n in('owner.json','state.json','previous-matrix-closure.json','resource-admission.json','orchestration-terminal.json','orchestration-exception.json'):
 if(c/n).exists():v[n]=json.loads((c/n).read_bytes())
if(o/'terminal.json').exists():v['training_terminal']=json.loads((o/'terminal.json').read_bytes())
if(o/'exception.json').exists():v['training_exception']=json.loads((o/'exception.json').read_bytes())
if(o/'cold-start-comparison.json').exists():v['cold_start_comparison']=json.loads((o/'cold-start-comparison.json').read_bytes())
for phase in('preflight','factor-preflight','train'):
 p=o/phase/'process/owned-process.json'
 if p.exists():v[phase+'_owner']=json.loads(p.read_bytes())
 result=o/phase/'process-result.json'
 if result.exists():v[phase+'_result']=json.loads(result.read_bytes())
print(json.dumps(v))
