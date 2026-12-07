from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,'/media/user/Data/TimeLearnerRefactor/operators/matched-physical-485c2ee51047-20261204')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
from Scripts.StructTrain.TimeLearner.contained_process import inspect
P=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/M40-final-Classic-Ns-Fast3-cold-20261204-r1')
r={'source':str(P),'Native':inspect(P/'train/process/contained'),'records':{}}
for path in ('physical-snapshots.json','process-result.json','cold-start-accepted.json','train-job.json','train/native/execution.json','train/native/train_physical_model_data.json','train/native/train_package.json','train/process/result.json'):
 p=P/path
 if p.is_file():r['records'][path]=file_record(p)
 else:continue
 if path in ('physical-snapshots.json','process-result.json'):r[path]=json.loads(p.read_bytes())
 if path=='train/native/train_physical_model_data.json':
  v=json.loads(p.read_bytes());r['physical_audit']=audit_physical_model_data(v,frozen=False)
  r['physical_keys']=list(v);r['source_boundary']=v.get('source_boundary');r['history_metadata']=v.get('history_metadata');r['parameters']=v.get('parameters');r['neuron_archive_keys']=list(v['neuron'])
r['native_files']=[dict(path=p.name,size=p.stat().st_size) for p in (P/'train/native').iterdir() if p.is_file()]
print(json.dumps(r))
'''
r=remote('final-ClassicNsFast-timeout-snapshot-20261205','17',s,timeout=55)
(T/'tl-final-ClassicNsFast-timeout-snapshot-20261205.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
print(json.dumps({k:v for k,v in r.items() if k not in ('physical-snapshots.json','native_files','Native')},ensure_ascii=False)[:6500])
print('Native closed',r['Native']['all_processes_closed'])
