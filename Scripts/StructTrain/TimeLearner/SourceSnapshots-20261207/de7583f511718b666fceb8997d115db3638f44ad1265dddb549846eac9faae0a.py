from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,sys
B=Path('D:/Projects/TimeLearnerWorker');sys.path.insert(0,str(B/'source-large-observation-calibration-20261130'))
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation,score_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.runtime import file_record
S=B/'controls/classic-nsgen-fourth-history-win8-20261130';q=json.loads((S/'request.json').read_bytes());rows=[]
for item in q['studies']:
 name=item['name'];root=B/'jobs'/(S.name+'-'+name)/'native';job=json.loads((root/'job.json').read_bytes());spec,obs=load_physical_model_data_evaluation(root/'evaluation.json');a=score_physical_model_data_evaluation(spec,obs,job['source_model_data']);assert a['validity']=='valid';probe=obs[5];rows.append(dict(name=name,probe=a['trials'][5],positive_control=a['trials'][7],counts=a['pooled_counts'],actual_probe_stimulus_times=probe['stimulus_times'],actual_probe_spike_times=probe['spike_times'],source_execution=file_record(root/'execution.json')))
print(json.dumps(dict(cases=rows,all14_original_full_windows_scored=True,new_native_calls=0,source_declaration=file_record(S/'request.json'))))
'''
r=remote('Win8-fourth-all14-scientific-results','8',s,py='C:/Python313/python.exe',timeout=55);print(json.dumps([dict(name=x['name'],probe=x['probe']['classification'],positive=x['positive_control']['classification'])for x in r['cases']]))
