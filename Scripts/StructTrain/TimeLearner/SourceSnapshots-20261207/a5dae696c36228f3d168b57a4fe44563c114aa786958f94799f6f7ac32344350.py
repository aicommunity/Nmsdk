from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import sys,json,hashlib
B=Path('/home/user/Nmsdk-experiments');A=B/'operators/publication-LT-67050207245b-20261201';sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.recognition_metrics import _counts
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
S=B/'readbacks/Worker4-ClassicNs-AsymRm-Cpair-stopped-model-recognition-20261201-r2';r=json.loads((S/'result.json').read_bytes());rows=[]
for case in r['cases']:
 phase=next(x for x in case['phases']if x['phase']=='frozen-test');M=Path(phase['run_manifest']['path']);m=json.loads(M.read_bytes());P=M.parent;job=json.loads((P/'native/job.json').read_bytes());spec=json.loads((P/'native/evaluation.json').read_bytes());observations=[json.loads((P/'native'/x['observation']).read_bytes())for x in spec['trials']];timing=summarize_trial_timing(spec,observations,m['analysis']['metrics']);target=next(x for x in timing['trials']if x['label']=='target');model=job['source_model_data'];threshold=next(x for x in case['phases']if x['phase']=='threshold');physical=threshold['physical_DATA'];g=model['neuron']['graph']['identity']['model'];nodes=g['nodes'];fields=[]
 for n in nodes:
  if n['path']=='$'or n['path'].count('.')<2:fields.append(dict(path=n['path'],keys=list(n),physical=n.get('physical'),properties=n.get('properties')))
 rows.append(dict(profile=case['profile_id'],case_keys=list(case),source_training_outcome=case['original_training_outcome'],frozen_counts=phase['counts'],target_timing=target,all_trial_timing=timing['trials'],source_manifest=file_record(M),model=physical,model_equal_to_native_job=json.loads(Path(physical['path']).read_bytes())==model,graph_keys=list(g),node_count=len(nodes),top_nodes=fields[:12],case_other_fields={k:v for k,v in case.items()if k not in ['phases']}))
pool=Reservations.open_existing(B/'resource-reservations.sqlite3').inspect();print(json.dumps(dict(rows=rows,capacity=pool['capacity'],reserved=pool['reserved'],runtime=file_record(B/'readbacks/Worker4-portable-Pulse0d-SDK-prepare-20261201/Console-runtime.json'),actor_head='67050207245b768f2d7e6d5c85417d837cfec77f')))
'''
v=remote('Worker4-Ns-model-readback-cycle9-20261201','4',s,timeout=90)
for x in v['rows']:
 print(json.dumps({k:x[k]for k in ['profile','source_training_outcome','frozen_counts','target_timing','source_manifest','model','model_equal_to_native_job','graph_keys','node_count','top_nodes','case_other_fields']}))
print(json.dumps({k:v[k]for k in ['capacity','reserved','runtime']}))
