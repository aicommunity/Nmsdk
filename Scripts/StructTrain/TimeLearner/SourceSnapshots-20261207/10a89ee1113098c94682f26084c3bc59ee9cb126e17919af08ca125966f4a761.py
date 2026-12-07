from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
script="""from pathlib import Path
import json,subprocess
O=Path('/home/user/timelearner-refactor/readbacks/Elder-final-current-CLI-routes-primary-20261205-r1');v={}
for n in ('terminal.json','failure.json','catalogue.json'):
 p=O/n
 if p.is_file():v[n]=json.loads(p.read_bytes())
v['controller']=subprocess.check_output(['systemctl','--user','show','tl-Elder-final-current-CLI-routes-primary-20261205-r1.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True)
print(json.dumps(v))
"""
v=remote('final-current-CLI-primary-current','11',script);(T/'tl-final-current-CLI-primary-current-20261205.json').write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v))
W=T/'tl-Win8-20k-readonly-recovery-20261205-r1';files=[p for p in W.rglob('*')if p.is_file()];print('Win8 readonly recovery',dict(files=len(files),bytes=sum(p.stat().st_size for p in files),receipt_present=(W/'transfer-receipt.json').is_file()))
