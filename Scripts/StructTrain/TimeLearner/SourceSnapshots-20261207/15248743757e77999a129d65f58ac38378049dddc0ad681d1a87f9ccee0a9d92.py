from tl_remote_api_20261130 import *
s="""from pathlib import Path
import json
p=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Elder-quota-six-receipt-and-actual-DATA-recovery-20261130-r2/candidate-Classic-Rs-solo-DATA.json');d=json.loads(p.read_bytes());print(json.dumps(dict(configuration=d['configuration'],implementation=d['implementation_id'],topkeys=list(d)))[:7000])
"""
print(remote('Elder-quota-model-actual-configuration','11',s))
