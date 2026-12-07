from tl_remote_api_20261130 import *
import concurrent.futures,collections
s=r'''from pathlib import Path
import json,collections
p=PAYLOAD;B=Path(p['base']);R=B/'jobs'/p['matrix'];out={}
N=B/'jobs'/(p['source_matrix']+'-cadence-long-r0-reset')/'native';j=json.loads((N/'job.json').read_bytes());model=j['source_model_data'];out['model']=dict(model_revision=model['model_revision'],parameters=model['parameters'],threshold=model.get('threshold'),search=model['configuration'].get('search'),normalization=model['configuration']['model']['normalization']);result=json.loads((R/'matrix-result.json').read_bytes());c=result['matrix']['counts_by_phase'];out['counts_by_phase']=c;out['new_foils']=result['new_foils']['counts'];out['all16_first_trials_preserved']=result['all16_first_trials_preserved'];out['condition_count']=len(c);out['terminal']=json.loads((B/'controls'/p['matrix']/'terminal.json').read_bytes());print(json.dumps(out))
'''
for ip,b,m,src,py in [('14','C:/Projects/TimeLearnerWorker','classic-nsgen-cap32-win14-33-analysis-primary-20261130','classic-nsgen-cap32-robustness-win14-20261130-r3','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'),('8','D:/Projects/TimeLearnerWorker','classic-nsgen-robustness-win8-analysis-primary-20261130-r2','classic-nsgen-robustness-win8-20261130','C:/Python313/python.exe')]:
 r=remote('frozen-33-actual-model-and-counts-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,matrix=m,source_matrix=src))),py=py);print(ip,json.dumps({k:v for k,v in r.items()if k!='counts_by_phase'and k!='terminal'})[:1200]);print('groups',str({group:dict(collections.Counter('/'.join(str(row[k])for k in ['TP','FP','FN','TN'])for name,row in r['counts_by_phase'].items()if name.startswith('cadence-'+group.split('/')[0])and name.endswith(group.split('/')[1])))for group in ['long/reset','long/preserve','short/reset','short/preserve']}))

