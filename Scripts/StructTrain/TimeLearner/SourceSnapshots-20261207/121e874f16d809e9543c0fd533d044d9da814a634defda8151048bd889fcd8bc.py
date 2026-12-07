from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
N=Path('/mnt/disk4tb/TimeLearnerRefactor/readbacks/Gen-Ns-fixed-rejected-geometry-burst-mechanism-M40-20261130/classic-Ns1/native');r={n:json.loads((N/n).read_bytes())for n in ['execution.json','probe_trial_1.json']};print(json.dumps(r))
'''
v=remote('Ns1-probe-invalid-measurement-reason','4',s)
for k,r in v.items():print(k,json.dumps(r)[:10000])
