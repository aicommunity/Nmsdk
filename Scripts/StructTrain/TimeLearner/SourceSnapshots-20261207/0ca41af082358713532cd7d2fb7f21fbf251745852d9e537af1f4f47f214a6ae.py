from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,subprocess
J='classic-ns-balanced-short16-worker4-20261202';B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks'/J;P=Path('/home/user/TimeLearnerCadenceOutputs')
v=dict(output_parent_exists=P.exists(),metadata_exists=O.exists(),journal=subprocess.run(['journalctl','--user','-u','timelearner-'+J,'--no-pager','-n','28'],capture_output=True,text=True).stdout)
if(O/'failure.json').is_file():v['failure']=json.loads((O/'failure.json').read_bytes())
print(json.dumps(v))
'''
v=remote('Worker4-balanced-launch-diagnostic-20261202','4',s)
(T/'tl-Worker4-balanced-launch-diagnostic-20261202.json').write_text(json.dumps(v,indent=2)+'\n','utf8');print(json.dumps(v))
