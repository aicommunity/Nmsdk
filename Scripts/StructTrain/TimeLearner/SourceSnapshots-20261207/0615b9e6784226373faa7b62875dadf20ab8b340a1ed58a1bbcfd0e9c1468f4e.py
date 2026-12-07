from pathlib import Path
import json,os,traceback
try:
 windows=os.name=='nt';b=Path('C:/Projects/TimeLearnerWorker') if windows else (Path('/media/user/Data/TimeLearnerRefactor') if Path('/media/user/Data/TimeLearnerRefactor/source-diagnostic-memory-a1').is_dir() else Path('/home/user/timelearner-refactor'));c=b/('controls/windows-prepared-long-model-threshold-a1' if windows else ('requests/s11-prepared-long-model-threshold-m40-a1' if b.as_posix().startswith('/media/') else 'requests/s11-prepared-long-model-threshold-elder-a1'));out=dict(controls=str(c),exists=c.exists())
 for name in ('prepare-result.json','prepared.json','prepare-exception.json','prepare-process/result.json'):
  p=c/name
  if p.exists():
   v=json.loads(p.read_bytes());out[name]={k:x for k,x in v.items() if k in ('prepared','job','threshold','nonspiking_proxy','execution','reason','traceback','all_processes_closed','runtime_provenance','returncode','wall_seconds','scientific_verdict')}
 if not (c/'prepare-result.json').exists():
  for name in ('prepare-supervisor.log','prepare-process/stderr.log'):
   p=c/name
   if p.exists():
    with p.open('rb') as s:s.seek(max(0,p.stat().st_size-8000));out[name]=s.read().decode('utf-8',errors='replace')
 print(json.dumps(out))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
