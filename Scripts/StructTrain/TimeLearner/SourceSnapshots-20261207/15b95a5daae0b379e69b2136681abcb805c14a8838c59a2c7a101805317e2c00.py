from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,subprocess
B=Path('/home/user/Nmsdk-experiments');J='classic-ns-tau-cquarter-cadence32-worker4-20261201'
C=B/'requests'/J;O=B/'readbacks'/J;q=json.loads((C/'request.json').read_bytes())
v=dict(request=q,owner=json.loads((O/'owner.json').read_bytes()),terminal={k:v for k,v in json.loads((O/'terminal.json').read_bytes()).items()if k!='cases'},results=[json.loads(p.read_bytes())for p in list(O.glob('*-result.json'))[:1]])
print(json.dumps(v))
'''
v=remote('Worker4-Ns32-balanced-source-20261202','4',s)
(T/'tl-Worker4-Ns32-balanced-source-20261202.json').write_text(json.dumps(v,indent=2)+'\n','utf8')
print(json.dumps(dict(request_keys=list(v['request']),model=v['request'].get('model'),runtime=v['request'].get('runtime'),owner=v['owner'],terminal=v['terminal'],first_result_keys=list(v['results'][0]))))
