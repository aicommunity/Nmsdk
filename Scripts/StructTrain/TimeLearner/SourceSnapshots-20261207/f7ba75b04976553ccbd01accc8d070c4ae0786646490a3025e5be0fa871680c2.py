from pathlib import Path
import json,os,sys
if os.name=='nt':b=Path('C:/Projects/TimeLearnerWorker');r=b/'jobs/windows-prepared-long-model-baseline-a5'
else:
 b=Path('/media/user/Data/TimeLearnerRefactor') if Path('/media/user/Data/TimeLearnerRefactor/source-diagnostic-memory-a1').is_dir() else Path('/home/user/timelearner-refactor');r=b/'readbacks'/('s11-prepared-long-model-baseline-m40-a3' if b.as_posix().startswith('/media/') else 's11-prepared-long-model-baseline-elder-a2')
out={'job':r.name,'exists':r.exists()}
for n in ('terminal.json','exception.json','process-result.json','native/execution.json','cli.json'):
 p=r/n
 if p.exists() and p.stat().st_size<512000:
  v=json.loads(p.read_bytes());out[n]={k:x for k,x in v.items() if k in ('native_process_completed','observations_independently_audited','reason','traceback','execution','validity','all_processes_closed','returncode','wall_seconds','runtime_provenance','operation','model_revision','model_semantic_hash','kind','source_package_sha256','sha256')}
out['native_files']=[{'name':p.name,'bytes':p.stat().st_size} for p in (r/'native').glob('*') if p.is_file() and not p.name.endswith('.csv')][:30]
out['trial_packets']=len(list((r/'native').glob('*trial*.json')))
if os.name=='posix':
 sys.path.insert(0,str(b/'source-diagnostic-memory-a1'))
 from Scripts.StructTrain.TimeLearner.contained_process import inspect
 if (r/'process/contained/owned-unit.json').exists():
  k=inspect(r/'process/contained');out['kernel']={x:k.get(x) for x in ('execution','all_processes_closed','reason','binding')}
print(json.dumps(out))
