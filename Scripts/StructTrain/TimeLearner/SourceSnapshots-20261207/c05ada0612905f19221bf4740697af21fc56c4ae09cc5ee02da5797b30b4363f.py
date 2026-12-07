from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('/home/user/timelearner-refactor');j='rs-candidate-short-reset-target-last-elder11-20261130';O=B/'readbacks'/j;out={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json']if(O/n).is_file()};p=O/'result.json'
if p.is_file():
 v=json.loads(p.read_bytes());out['science']=dict(counts=v['metrics']['pooled_counts'],timing=v['actual_timing_and_events'])
print(json.dumps(out))
'''
print(json.dumps(remote('Rs-matched-reset-candidate-final11','11',s))[:3200])
