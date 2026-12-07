from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('/home/user/Nmsdk-experiments');R=B/'readbacks/Elder-ClassicRs-pair-independent-reader4-20261130/restored-figures/report';out=[]
for i,case in enumerate(['candidate-Classic-Rs','baseline-Classic-Rs']):
 a=json.loads((B/'readbacks/Elder-ClassicRs-pair-independent-reader4-20261130-r2'/(case+'-frozen-test-audit.json')).read_bytes());lr=json.loads((R/('LT-'+str(i)+'.json')).read_bytes());out.append(dict(case=case,selected=[dict(sample_id=t['sample_id'],classification=t['classification'])for t in a['metrics']['trials']if t['classification']in ['TP','FP']],LT_trial_example=lr['trials'][0],soma_index=list((R/'figures').glob('*.json'))and[str(p.name)for p in(R/'figures').glob('*.json')]))
print(json.dumps(out))
'''
print(json.dumps(remote('Rs-gallery-selected-visual-scope4','4',s))[:6500])
