from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,sys
B=Path('/home/user/Nmsdk-experiments');sys.path.insert(0,str(B/'operators/generated-catalogue-capture-20261130'));from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
S=Path('/mnt/disk4tb/TimeLearnerRefactor/readbacks/Gen-Ns-fixed-rejected-geometry-burst-mechanism-M40-20261130');r={}
for ns in [1,2,4,8]:
 n='classic-Ns'+str(ns);N=S/n/'native';r[n]=audit_execution('probe',N,json.loads((S/(n+'-job.json')).read_bytes()))
print(json.dumps(r))
'''
print(remote('Ns-probe-actual-audit-contract','4',s))
