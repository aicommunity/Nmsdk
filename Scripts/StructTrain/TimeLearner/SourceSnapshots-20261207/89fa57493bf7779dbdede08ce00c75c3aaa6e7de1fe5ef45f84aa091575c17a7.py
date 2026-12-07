from tl_remote_api_20261130 import *
s="""from pathlib import Path
import json,sys
sys.path.insert(0,'/home/user/Nmsdk-experiments/operators/generated-catalogue-capture-20261130');from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
p=Path('/mnt/disk4tb/TimeLearnerRefactor/readbacks/stockgen-ns-classic-m40-20261130/train/native/train_stopped_summary.json');s=json.loads(p.read_bytes());v=s['historical_summary']['recovery_ledger'];print(json.dumps(dict(summary_signed=s['sha256']==canonical_model_sha256({k:x for k,x in s.items()if k!='sha256'}),ledger_signed=v['sha256']==canonical_model_sha256({k:x for k,x in v.items()if k!='sha256'}),flags={k:x for k,x in v.items()if k!='deliveries'},deliveries=len(v['deliveries']))))
"""
print(remote('Worker4-recovery-flags','4',s))
