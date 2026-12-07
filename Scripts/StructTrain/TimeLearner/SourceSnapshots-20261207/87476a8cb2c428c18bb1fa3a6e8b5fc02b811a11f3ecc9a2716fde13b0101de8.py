from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json
p=PAYLOAD;B=Path(p['base']);O=B/'readbacks'/p['job'];result={}
for name in ['terminal.json','failure.json']:
 if(O/name).is_file():
  r=json.loads((O/name).read_bytes());result[name]={k:v for k,v in r.items()if k in ['execution','reason','recognition_DATA','physical_roundtrip_verified','UTC']}
P=json.loads((B/'readbacks'/p['source']/'train/native/train_stopped_state.json').read_bytes());c=P['capacitance_state'];event=P['terminal_event'];result['actual_C']=dict(model_revision=P['model_revision'],membrane_scales=c['membrane_scales'],dormant_membrane_scales=c['dormant_membrane_scales'],history_keys=list(P['historical_state']),selected_keys=list(event['selected']),reason=P['reason'],params=P['trained_inputs']);print(json.dumps(result))
'''
for ip,b,src in [('12','/home/user/Nmsdk-experiments','classic-nsgen-con-jump12-20261130-r2'),('17','/media/user/Data/TimeLearnerRefactor','branch-nsgen-con-m40-20261130-r2')]:
 r=remote('COn-converted-state-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,job=f'COn-native-recognition-{ip}-20261130-r2',source=src))));print(ip,json.dumps(r)[:2600])
