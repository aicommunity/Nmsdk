from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,hashlib
R=Path('/home/user/Nmsdk-experiments/readbacks/Worker4-ClassicNs-AsymRm-Cpair-stopped-model-recognition-20261201-r2/tau_h0_cquarter');N=R/'confirmation/native';spec=json.loads((N/'evaluation.json').read_bytes());target=next(r for r in spec['trials']if r['label']=='target');paths=[R/'confirmation-result.json',N/target['observation']];rows={}
for p in paths:
 raw=p.read_bytes();v=json.loads(raw);rows[str(p)]=dict(file=dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),value={k:x for k,x in v.items()if k in ['counts','phase','threshold','model_revision','frozen_model_verified','kind','stimulus_times','spike_times','spike_count','complete','begin','end','label']})
print(json.dumps(rows))
'''
print(json.dumps(remote('Worker4-tau-confirmation-target-current-cycle7b-20261201','4',s)))
