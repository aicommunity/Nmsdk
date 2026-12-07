from pathlib import Path
import json,os,sys,traceback
try:
 windows=os.name=='nt';m40=not windows and Path('/media/user/Data/TimeLearnerRefactor/source-diagnostic-memory-a1').is_dir();b=Path('C:/Projects/TimeLearnerWorker') if windows else Path('/media/user/Data/TimeLearnerRefactor') if m40 else Path('/home/user/timelearner-refactor');name='windows-prepared-long-model-threshold-a2' if windows else 's11-prepared-long-model-threshold-m40-a1' if m40 else 's11-prepared-long-model-threshold-elder-a1';r=b/('jobs' if windows else 'readbacks')/name;out=dict(job=name,exists=r.exists())
 for n in ('terminal.json','exception.json','process-result.json','native/execution.json'):
  p=r/n
  if p.exists() and p.stat().st_size<512000:
   v=json.loads(p.read_bytes());out[n]={k:x for k,x in v.items() if k in ('native_process_completed','observations_independently_audited','reason','traceback','execution','validity','all_processes_closed','returncode','wall_seconds','runtime_provenance','model_revision','kind','sha256','job_sha256')}
 out['trial_packets']=len(list((r/'native').glob('trial-*.json')));out['native_files']=[dict(name=p.name,bytes=p.stat().st_size) for p in (r/'native').glob('*') if p.is_file() and not p.name.endswith('.csv')][:24]
 if not windows and (r/'process/contained/owned-unit.json').exists():
  sys.path.insert(0,str(b/'source-diagnostic-memory-a1'));sys.dont_write_bytecode=True
  from Scripts.StructTrain.TimeLearner.contained_process import inspect
  state=inspect(r/'process/contained');out['kernel']={k:state.get(k) for k in ('execution','all_processes_closed','reason','binding')}
 print(json.dumps(out))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
