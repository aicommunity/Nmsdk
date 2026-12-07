from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,subprocess
B=Path('/home/user/Nmsdk-experiments');J='Worker4-ClassicNs-balanced-source-gate36-20261202';O=B/'readbacks'/J
v=dict(unit=subprocess.run(['systemctl','--user','show','timelearner-'+J,'-p','MainPID','-p','ActiveState','-p','InvocationID'],capture_output=True,text=True).stdout)
for name in ['terminal.json','failure.json','tests.json']:
 p=O/name
 if p.is_file():v[name]=json.loads(p.read_bytes())
if not(O/'terminal.json').exists():
 p=O/'process/stdout.log'
 if p.is_file():
  with p.open('rb')as f:f.seek(max(0,p.stat().st_size-1000));v['log_tail']=f.read().decode('utf8','replace')
print(json.dumps(v))
'''
v=remote('Worker4-balanced-gate36-poll-20261202','4',s)
(T/'tl-Worker4-balanced-gate36-readback-20261202.json').write_text(json.dumps(v,indent=2)+'\n','utf8');print(json.dumps(v))
