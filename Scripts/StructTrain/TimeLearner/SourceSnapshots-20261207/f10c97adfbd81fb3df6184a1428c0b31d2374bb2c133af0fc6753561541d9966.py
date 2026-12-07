from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,collections
N=Path('C:/Projects/TimeLearnerWorker/jobs/classic-rs-traversal-matched-cold-pair-win14-20261130/round-robin/train/native');s=json.loads((N/'train_stopped_summary.json').read_bytes());h=s['historical_summary'];cs=h['candidates'];out=dict(reason=s['reason'],parameters=s['parameters'],search_probes=h['search_probes'],applied_edits=h['applied_edits'],references=len(h['references']),final_group_ids=h['final_group_ids'],candidates_type=type(cs).__name__,candidates_count=len(cs),first_candidate_keys=list(cs[0])if type(cs)is list and cs else None,small_values={k:v for k,v in h.items()if k not in ['candidates','references','resistance_domains','runtime_plan','recovery_ledger']and len(str(v))<2200});
if type(cs)is list and cs:
 out['first_candidate_small']={k:v for k,v in cs[0].items()if len(str(v))<1500};out['by_input']=dict(collections.Counter(str(c.get('input_index','unknown'))for c in cs))
print(json.dumps(out))
'''
print(json.dumps(remote('Win14-Rs-roundrobin-search-distribution','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'))[:8900])
