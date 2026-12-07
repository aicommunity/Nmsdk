from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,sys
B=Path('D:/Projects/TimeLearnerWorker');C=B/'controls/branch-ns-cpair-recognition-win8-20261201';O=B/'jobs'/C.name;sys.path.insert(0,str(B/'source-report-cache-timing-4188fa7749db-20261201'))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import task
state=task('TimeLearner-'+C.name);failure=json.loads((C/'failure.json').read_bytes())
assert state['state']==3 and state['last_result']==1 and not O.exists()and not(C/'owner.json').exists()
print(json.dumps(dict(task=state,failure=failure,output_created=False,Native_started=False,source_Train_not_repeated=True)))
'''
print(json.dumps(remote('Win8-Ns-recognition-unstarted-closure-20261201','8',s,py='C:/Python313/python.exe -X utf8'),ensure_ascii=False))
