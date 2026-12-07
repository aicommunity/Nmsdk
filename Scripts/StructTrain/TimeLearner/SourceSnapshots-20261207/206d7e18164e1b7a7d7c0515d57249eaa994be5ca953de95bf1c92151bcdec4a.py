from pathlib import Path
import json
r=Path('C:/Projects/TimeLearnerWorker/jobs/windows-offline-n4-branch-on-a2');n=r/'science-train/native';v=dict(native=str(n),files=[])
for p in n.iterdir():
 if p.is_file() and not p.name.startswith(('raw-trial','train_stopped_trial','train_state_trial')):v['files'].append(dict(name=p.name,bytes=p.stat().st_size))
p=n/'execution.json';assert p.is_file() and p.stat().st_size<16*1024**2;x=json.loads(p.read_bytes());v['execution']={k:a for k,a in x.items() if k not in ('artifacts','composite_archive','terminal_boundary','terminal_selection')};v['execution_fields']=list(x)
v['model_files']=[dict(name=p.name,bytes=p.stat().st_size) for p in n.glob('*state.json')]
v['saved_trial_packets']={prefix:len(list(n.glob(prefix+'*.json'))) for prefix in ('raw-trial-','train_stopped_trial_','train_state_trial_')}
for relative in ('terminal.json','exception.json','science-train/audit.json','science-train/process-result.json'):
 p=r/relative
 if p.is_file() and p.stat().st_size<4*1024**2:
  x=json.loads(p.read_bytes());v[relative]={k:a for k,a in x.items() if k not in ('analysis','artifacts','preflight','process','runtime','metrics')}
print(json.dumps(v))
