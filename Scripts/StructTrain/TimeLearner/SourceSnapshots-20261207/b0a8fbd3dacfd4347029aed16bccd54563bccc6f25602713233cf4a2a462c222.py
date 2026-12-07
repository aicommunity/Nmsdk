from tl_remote_api_20261130 import *
for name in ['jump12-current-runtime','elder-build-cache']:
 p=T/('tl-cycle-'+name+'-20261130.json');v=json.loads(p.read_bytes());print(name,'rc',v['rc'],'error',v['stderr'][-1500:]);d=json.loads(v['stdout'])if v['rc']==0 else None
 if name.startswith('elder'):print(json.dumps(d)[:5000])
 else:print('runtime count',len(d['runtimes'])if d else None);print([(r['record'],r['source_closure_matches'])for r in d['runtimes']] if d else '')
s=r'''from pathlib import Path
import json
N=Path('/media/user/Data/TimeLearnerRefactor/readbacks/stockpsi10-ns-classic-m40-20261130/train/native');s=json.loads((N/'train_stopped_summary.json').read_bytes());e=json.loads((N/'execution.json').read_bytes());h=s['historical_summary'];print(json.dumps(dict(summary_keys=list(s),historical_keys=list(h),execution_keys=list(e),summary={k:v for k,v in s.items()if k!='historical_summary'},historical={k:v for k,v in h.items()if k in ['archive_counters','attempt_counters','reason','inputs','input_states','outcome']},execution={k:v for k,v in e.items()if k in ['native_execution_counts','source_measurements','model_revision','training_outcome']})))
'''
r=remote('classic11-fields','17',s);print(json.dumps(r)[:7500])
