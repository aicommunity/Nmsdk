from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,sys,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');S=B/'readbacks/M40-ClassicRs-AsymRm-Cpair-stopped-model-recognition-20261201-r2/tau_h0_cquarter/confirmation';sys.path.insert(0,str(B/'operators/generated-json-197819aee79e-20261201'));from Scripts.StructTrain.TimeLearner.contained_process import inspect
out=dict(manifest_keys=sorted(json.loads((S/'run-manifest.json').read_bytes())),files={})
for p in S.rglob('*'):
 if p.is_file()and p.name in ['process-result.json','result.json','failure.json','execution.json','stderr.log','stdout.log']and p.stat().st_size<20000:
  raw=p.read_bytes();v=json.loads(raw)if p.suffix=='.json'else raw.decode('utf8',errors='replace')[-3500:];out['files'][str(p.relative_to(S))]=v
out['group']=inspect(S/'process/contained');out['journal']=subprocess.run(['journalctl','--user-unit='+out['group']['binding']['unit'],'--no-pager','-n','12'],capture_output=True,text=True).stdout[-4500:];print(json.dumps(out))
'''
print(json.dumps(remote('M40-confirmation-process-error-specific-20261201','17',s,timeout=90),indent=2))
