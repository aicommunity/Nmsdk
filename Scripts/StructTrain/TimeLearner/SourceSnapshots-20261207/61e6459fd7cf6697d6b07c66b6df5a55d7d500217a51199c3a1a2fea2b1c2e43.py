from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,datetime,subprocess
B=Path('/home/user/Nmsdk-experiments');j='Win14-ClassicRs-roundrobin-cold-independent-full-audit4-20261130-r2';O=B/'readbacks'/j;out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
for n in ['terminal.json','failure.json','progress.json']:
 p=O/n
 if p.is_file():out[n]=json.loads(p.read_bytes())
out['systemd']=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','LoadState','-p','ActiveState','-p','SubState','-p','MainPID','-p','MemoryCurrent','-p','Result'],text=True);print(json.dumps(out))
'''
print(json.dumps(remote('Win14-Rs-cold-full-audit4-r2-current','4',s))[:6500])
