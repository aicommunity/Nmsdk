from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess,datetime
B=Path('/home/user/Nmsdk-experiments');J='Jump12-long-balanced-parallel7-admission-20261201';O=B/'readbacks'/J
state=dict(l.split('=',1)for l in subprocess.check_output(['systemctl','--user','show','timelearner-'+J+'.service','-p','MainPID','-p','ActiveState','-p','Result'],text=True).splitlines());files={}
for name in ['tests.json','terminal.json','failure.json']:
 if(O/name).is_file():files[name]=json.loads((O/name).read_bytes())
kernel=None
if state['MainPID']!='0':
 P=Path('/proc',state['MainPID']);kernel={l.split(':',1)[0]:l.split(':',1)[1].strip()for l in(P/'status').read_text().splitlines()if l.split(':',1)[0]in ['Name','State','VmRSS','VmHWM']}
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),state=state,kernel=kernel,files=files,test_log_tail=(O/'test.log').read_text()[-2400:]if(O/'test.log').is_file()else None)))
'''
print(json.dumps(remote('Jump12-long7-gate-tail-20261201','12',s,timeout=60),ensure_ascii=False))
