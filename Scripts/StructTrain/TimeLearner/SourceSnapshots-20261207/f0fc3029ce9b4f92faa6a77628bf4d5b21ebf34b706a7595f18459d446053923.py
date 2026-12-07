from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,sys
B=Path('/media/user/Data/TimeLearnerRefactor');r={}
for topology,group in [('classic','000012'),('branch','000024')]:
 N=B/'readbacks'/('stockgen-ns-'+topology+'-m40-20261130')/'train/native';g=json.loads((N/('composite-measurements/group-'+group+'.json')).read_bytes());read=g['candidate_binding']['physical_readback'];r[topology]=dict(model=json.loads((N/'job.json').read_bytes())['configuration']['model'],stimulus_profile=json.loads((N/'job.json').read_bytes())['configuration']['stimulus_profile'],physical_readback_keys=list(read),physical_readback={k:v for k,v in read.items()if k in ['parameters','allocated_cable_lengths','frequency_hz','model_revision','identity']},model_identity=g['candidate_binding']['model_identity'],raw_csv=g['raw_trials'][0]['primary_ref'],input_index=g['logical_request']['input_index'])
print(json.dumps(r))
'''
v=remote('M40-Ns-intervention-source-physical-readbacks','17',s);print({k:dict(physical_keys=x['physical_readback_keys'],physical=x['physical_readback'],model_identity_keys=list(x['model_identity']),model_initial_inputs=x['model']['inputs'])for k,x in v.items()})
