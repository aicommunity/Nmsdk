from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,sys
B=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(B/'source-generated-catalogue-20261130'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
api,k=_kernel();C=B/'controls/classic-nsgen-cap32-win14-actual-test-20261130-frozen-test';S=B/'jobs'/C.name
print(json.dumps(dict(runtime=file_record(C/'runtime.json'),source_job=file_record(S/'native/job.json'),actor_head=__import__('subprocess').check_output(['git','-C',str(B/'source-generated-catalogue-20261130'),'rev-parse','HEAD'],text=True,creationflags=__import__('subprocess').CREATE_NO_WINDOW).strip())))
'''
print(json.dumps(remote('Win14-benchmark-exact-runtime-20261201','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8'),ensure_ascii=False))
