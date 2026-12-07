from pathlib import Path
import json,os,sys,traceback
try:
 windows=os.name=='nt';m40=not windows and Path('/media/user/Data/TimeLearnerRefactor/source-diagnostic-memory-a1').is_dir();b=Path('C:/Projects/TimeLearnerWorker') if windows else Path('/media/user/Data/TimeLearnerRefactor') if m40 else Path('/home/user/timelearner-refactor');c=b/('controls/windows-long-threshold-independent-audit-a2' if windows else 'requests/s11-long-threshold-independent-audit-'+('m40' if m40 else 'elder')+'-a1');out=dict(controls=str(c))
 for n in ('terminal.json','exception.json','process-result.json','waiting.json'):
  p=c/n
  if p.exists():
   v=json.loads(p.read_bytes());out[n]={k:x for k,x in v.items() if k in ('audit_completed','counts','report_family_response_requirement_met','execution','reason','returncode','all_processes_closed','wall_seconds','traceback','waiting_for','wall_time')}
 p=c/'audit-result.json'
 if p.exists():
  v=json.loads(p.read_bytes());out['audit-result']={k:v.get(k) for k in ('kind','reason','traceback','complete_source_history_audited','all_input_bytes_unchanged','report_family_response_requirement_met','protocol')};out['metrics']=v.get('native_evidence',{}).get('metrics')
 if not windows and (c/'process/contained/owned-unit.json').exists():
  sys.path.insert(0,str(b/'source-diagnostic-memory-a1'));sys.dont_write_bytecode=True
  from Scripts.StructTrain.TimeLearner.contained_process import inspect
  state=inspect(c/'process/contained');out['kernel']={k:state.get(k) for k in ('execution','all_processes_closed','reason','binding')}
  if not state['all_processes_closed']:
   pid=state['binding']['initial_main_pid'];p=Path('/proc')/str(pid);out['memory']={x.split(':')[0]:x.split(':',1)[1].strip() for x in (p/'status').read_text().splitlines() if x.startswith(('VmRSS:','VmHWM:'))}
 print(json.dumps(out))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
