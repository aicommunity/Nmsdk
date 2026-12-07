from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('C:/Projects/TimeLearnerWorker');C=B/'controls/classic-nsgen-cap32-win14-actual-test-20261130-frozen-test';q=json.loads((C/'request.json').read_bytes());print(json.dumps(q))
'''
print(json.dumps(remote('Win14-actual-frozen-runtime-record','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'))[:11000])
