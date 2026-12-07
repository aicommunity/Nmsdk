from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,hashlib
B=Path('/home/user/Nmsdk-experiments');S=B/'readbacks/Worker4-ClassicNs-AsymRm-Cpair-stopped-model-recognition-20261201-r2';r=json.loads((S/'result.json').read_bytes());rows=[]
for case in r['cases']:
 record=next(x for x in case['phases']if x['phase']=='threshold')['physical_DATA'];p=Path(record['path']);raw=p.read_bytes();assert len(raw)==record['size']and hashlib.sha256(raw).hexdigest()==record['sha256'];m=json.loads(raw);nodes=m['neuron']['graph']['identity']['model']['nodes'];lt=[dict(path=n['path'],kind=n['class'])for n in nodes if 'LT'in n['class']or n['path']=='$.LTZone'];rows.append(dict(profile=case['profile_id'],model_file=record,model_revision=m['model_revision'],effective_input_parameters=m['parameters'],configuration_model=m['configuration']['model'],LT_nodes=lt,source_boundary=m['source_boundary']))
print(json.dumps(rows))
'''
v=remote('Worker4-Ns-effective-parameters-20261201','4',s,timeout=60)
for row in v:print(json.dumps(row))
