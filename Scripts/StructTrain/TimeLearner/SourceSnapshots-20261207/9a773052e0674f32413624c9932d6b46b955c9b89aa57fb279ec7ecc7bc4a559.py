from pathlib import Path
import os,sys,json,subprocess
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
script="""from pathlib import Path
import json,subprocess,shutil
B=Path('/home/user/timelearner-refactor');J='Elder-final-direct-PostTune-GUI16-retirement-20261205-r1';P=B/'validation-sources'/J/'build'
v=dict(path=str(P),resolved=str(P.resolve()),free=shutil.disk_usage(B).free,files=sum(1 for x in P.rglob('*')if x.is_file()),bytes=sum(x.stat().st_size for x in P.rglob('*')if x.is_file()),source_owner_state=subprocess.check_output(['systemctl','--user','show','tl-'+J+'.service','-p','MainPID','-p','ActiveState'],text=True))
print(json.dumps(v))
"""
v=remote('Elder-own-direct16-build-cleanup-preflight','11',script);(T/'tl-Elder-own-direct16-build-cleanup-preflight-20261205.json').write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v))
script="""from pathlib import Path
import json,subprocess
O=Path('/home/user/Nmsdk-experiments/readbacks/Jump12-final-ClassicNs-Fast3-native-threshold-20261205-r1');v={}
for n in ('terminal.json','failure.json','prepared.json'):
 p=O/n
 if p.is_file():v[n]=json.loads(p.read_bytes())
v['controller']=subprocess.check_output(['systemctl','--user','show','tl-Jump12-final-ClassicNs-Fast3-native-threshold-20261205-r1.service','-p','MainPID','-p','InvocationID','-p','ActiveState','-p','MemoryCurrent','-p','Result'],text=True)
print(json.dumps(v))
"""
v=remote('final-ClassicNsFast-threshold-current','12',script);(T/'tl-final-ClassicNsFast-threshold-current-20261205.json').write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v))
