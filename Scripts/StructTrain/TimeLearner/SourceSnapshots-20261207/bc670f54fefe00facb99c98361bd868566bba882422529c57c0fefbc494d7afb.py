from pathlib import Path
import json,datetime
c=Path('C:/Projects/TimeLearnerWorker/controls/classic-policy4-primary-audit-dj4');d=json.loads((c/'restored/science/train/native/train_stopped_summary.json').read_bytes());h=d['historical_summary'];t=d['terminal_event'];r=dict(observed_host_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),outer_parameters=d['parameters'],terminal={k:t[k]for k in ('actual_model_epoch','search_terminal_epoch','actual_parameters','search_terminal_parameters','fresh_all_input_verification','status','stopped_outcome','stopped_reason','reason','wall_seconds')},historical={k:h[k]for k in ('accepted_parameters','actual_parameters','applied_edits','search_probes','composite_counters','final_group_ids','reference_group_ids','outcome','reason','tolerances')},candidate_count=len(h['candidates']),candidate_keys=list(h['candidates'][0])if h['candidates']else[],candidates=[],full_primary_audit_not_inferred=True)
for v in h['candidates']:
 row={}
 for k,x in v.items():
  if x is None or type(x)in(str,int,float,bool):row[k]=x
  elif k in ('parameters','full_parameters','capacitance'):row[k]=x
 r['candidates'].append(row)
print(json.dumps(r))