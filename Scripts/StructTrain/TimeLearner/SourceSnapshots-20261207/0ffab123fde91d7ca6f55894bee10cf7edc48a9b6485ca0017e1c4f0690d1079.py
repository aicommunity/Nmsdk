from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess,datetime
B=Path('/home/user/Nmsdk-experiments');j='Jump12-parallel-orders-preflight-20261201';O=B/'readbacks'/j;files={}
for p in [O/'tests.json',O/'failure.json',O/'terminal.json']:
 if p.is_file():files[p.name]=json.loads(p.read_bytes())
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),state=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','Result'],text=True),files=files)))
'''
print(json.dumps(remote('Jump12-parallel-orders-preflight-result-20261201','12',s,timeout=60),ensure_ascii=False))
