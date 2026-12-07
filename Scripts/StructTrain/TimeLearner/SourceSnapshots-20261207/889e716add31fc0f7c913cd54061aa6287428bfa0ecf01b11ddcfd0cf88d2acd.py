from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,subprocess,time
B=Path('/media/user/Data/TimeLearnerRefactor');j='COn-closed-figure-publication-17-20261130';O=B/'readbacks'/j;owner=json.loads((O/'owner.json').read_bytes());p=Path('/proc')/str(owner['pid']);r=dict(unit=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','SubState','-p','InvocationID'],text=True),archive_published=(O/'archive-published.json').exists())
if p.exists():
 s=(p/'stat').read_text().rsplit(')',1)[1].split();r['same_owner']=s[19]==str(owner['start_ticks']);r['process_state']=s[0];r['wchan']=(p/'wchan').read_text()
print(json.dumps(r))
'''
print(remote('M40-cache-copy-owner-diagnosis','17',s))
