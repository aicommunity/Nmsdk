from pathlib import Path
import json,traceback
try:
 v=json.loads(Path('C:/Projects/TimeLearnerWorker/jobs/windows-branch-count-m4-a3/train/native/train_stopped_summary.json').read_bytes());h=v['historical_summary'];event=v['terminal_event']
 out=dict(reason=v['reason'],parameters=v['parameters'],historical={k:a for k,a in h.items() if a is None or isinstance(a,(str,int,float,bool))},history_shapes={})
 for k in ('candidates','applied_edits','references','rejections','search_probes','tolerances','final_group_ids'):
  a=h[k];out['history_shapes'][k]=dict(type=type(a).__name__,count=len(a) if hasattr(a,'__len__') else None,keys=list(a) if isinstance(a,dict) else (list(a[-1]) if isinstance(a,list) and a and isinstance(a[-1],dict) else None))
 out['terminal_event']={k:a for k,a in event.items() if a is None or isinstance(a,(str,int,float,bool))}
 if h['candidates']:out['last_candidate_scalars']={k:a for k,a in h['candidates'][-1].items() if a is None or isinstance(a,(str,int,float,bool))}
 print(json.dumps(out))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc())))
