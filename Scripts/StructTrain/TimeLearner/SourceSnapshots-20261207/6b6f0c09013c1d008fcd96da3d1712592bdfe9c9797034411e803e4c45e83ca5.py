from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json,subprocess
B=Path('/home/user/timelearner-refactor');j='Elder-closed-quota-six-full-primary-audit-20261130';r={}
for d in ['requests','readbacks']:
 for n in ['failure.json','owner.json','terminal.json','progress.json']:
  p=B/d/j/n
  if p.is_file():r[d+'/'+n]=json.loads(p.read_bytes())
p=subprocess.run(['journalctl','--user','-u','timelearner-'+j+'.service','-n','22','--no-pager'],capture_output=True,text=True);r['journal']=p.stdout;print(json.dumps(r))
'''
print(json.dumps(remote('elder-six-audit-initial','11',s))[:5000])
s=r'''from pathlib import Path
import json
B=Path('/home/user/Nmsdk-experiments');j='M40-ClassicNs-PSI10-closed-audit4-20261130';O=B/'readbacks'/j;r={n:json.loads((O/n).read_bytes())for n in ['terminal.json','failure.json','progress.json']if(O/n).is_file()};print(json.dumps(r))
'''
print(json.dumps(remote('worker4-audit11-now','4',s))[:5000])
