from pathlib import Path
import json,os,sys,traceback
try:
 windows=os.name=='nt';b=Path('C:/Projects/TimeLearnerWorker') if windows else Path('/media/user/Data/TimeLearnerRefactor') if Path('/media/user/Data/TimeLearnerRefactor/source-diagnostic-memory-a1').is_dir() else Path('/home/user/timelearner-refactor');elder=not windows and b.as_posix().startswith('/home/');c=b/('controls/windows-long-threshold-independent-audit-a2' if windows else 'requests/s11-classic-recognition-data-replay-elder-a1' if elder else 'requests/s11-n4-branch-long-threshold-render-m40-a1');out=dict(controls=str(c))
 for name in ('terminal.json','exception.json','process-result.json','outer-result.json','worker-exception.json','supervisor-exception.json','comparison.json'):
  p=c/name
  if p.exists() and p.stat().st_size<1000000:
   v=json.loads(p.read_bytes());out[name]={k:x for k,x in v.items() if k in ('audit_completed','render_completed','counts','report_family_response_requirement_met','kind','execution','reason','returncode','all_processes_closed','wall_seconds','traceback','output','figures','all_eight_waveforms_and_events_preserved','rows','model_revision')}
 p=c/'audit-result.json'
 if p.exists():
  v=json.loads(p.read_bytes());m=v.get('native_evidence',{}).get('metrics',{});out['audit']={k:v.get(k) for k in ('kind','reason','protocol','complete_source_history_audited','all_input_bytes_unchanged','report_family_response_requirement_met')};out['metrics']={k:m.get(k) for k in ('validity','reason','pooled_counts','effective_threshold','model_revision','source_training_evidence_checked','invalid_trial_ids','trials')}
 if not windows:
  sys.path.insert(0,str(b/'source-diagnostic-memory-a1'));sys.dont_write_bytecode=True
  from Scripts.StructTrain.TimeLearner.contained_process import inspect
  group=c/('outer-process/contained' if elder else 'process/contained')
  if (group/'owned-unit.json').exists():
   v=inspect(group);out['kernel']={k:v.get(k) for k in ('execution','all_processes_closed','reason','binding')}
  if not elder:
   output=Path('/media/user/Data/Nmsdk-StructTrainExpArchive/report-cache/2026-11-21/n4-branch-long-threshold-m40-a1');out['png_files']=len(list(output.rglob('*.png')))
   for n in ('process/contained/stderr.log','supervisor.log'):
    p=c/n
    if p.exists():
     with p.open('rb') as s:s.seek(max(0,p.stat().st_size-4000));out[n]=s.read().decode(errors='replace')
 print(json.dumps(out))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
