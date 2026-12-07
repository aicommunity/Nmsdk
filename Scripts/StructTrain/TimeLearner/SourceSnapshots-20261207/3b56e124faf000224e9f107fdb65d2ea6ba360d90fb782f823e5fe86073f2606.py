import sys,os,json
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''import json,subprocess
from pathlib import Path
j='Jump12-matched-ClassicRs-legacy-complete-primary-20261204-r2';O=Path('/home/user/Nmsdk-experiments/readbacks')/j
r=dict(parent=subprocess.run(['systemctl','--user','show','tl-'+j+'.service','-p','MainPID','-p','ActiveState','-p','Result'],capture_output=True,text=True).stdout)
for n in ['terminal.json','failure.json','reservations.json']:
 p=O/n
 if p.exists():r[n]=json.loads(p.read_bytes())
print(json.dumps(r))
'''
r=remote('ClassicRs-primary-archive-actual-state-20261204','12',s,timeout=45);(T/'tl-ClassicRs-primary-archive-actual-state-r2-20261204.json').write_text(json.dumps(r,indent=2),'utf8')
print(json.dumps({k:v for k,v in r.items()if k!='reservations.json'}));print(json.dumps(dict(reservations_confirmed='reservations.json'in r)))
