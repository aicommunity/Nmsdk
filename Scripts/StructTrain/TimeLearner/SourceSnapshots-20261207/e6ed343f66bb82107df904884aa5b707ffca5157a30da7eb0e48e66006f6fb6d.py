from tl_remote_api_20261130 import *
import importlib.util,sys,shutil
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.capacitance_training import declare_job
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
s=r'''from pathlib import Path
import json
B=Path('D:/Projects/TimeLearnerWorker');rows=[]
for p in (B/'controls').glob('*actual-test*/runtime.json'):
 v=json.loads(p.read_bytes());rows.append(dict(path=str(p),executable=v['executable'],sdk_root=v['source_closure']['root']['head']))
print(json.dumps(rows[-12:]))
'''
rows=remote('Win8-Rs-COn-runtime-inventory','8',s,py='C:/Python313/python.exe');print(json.dumps(rows))
