from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,subprocess,shutil
B=Path('/home/user/timelearner-refactor');j='rs-candidate-short-continuous-target-first-elder11-20261130';O=B/'readbacks'/j;v={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).is_file()};p=O/'result.json'
if p.is_file():
 r=json.loads(p.read_bytes());target=next(x for x in r['actual_timing_and_events']if x['sample_id']=='phasea-row-0');v['science']=dict(counts=r['metrics']['pooled_counts'],target=target)
v['free_gib']=shutil.disk_usage(B).free/1024**3;v['old_waiter_journal']=subprocess.check_output(['journalctl','--user','-u','timelearner-rs-candidate-short-continuous-rotation2-elder11-20261130.service','-n','7','--no-pager','-o','cat'],text=True)[-2200:];print(json.dumps(v))
'''
print(json.dumps(remote('Elder-Rs-target-first-actual-result-and-waiter-rejection','11',s))[:4500])
