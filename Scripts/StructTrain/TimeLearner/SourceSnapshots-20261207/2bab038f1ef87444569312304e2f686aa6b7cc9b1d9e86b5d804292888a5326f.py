from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,hashlib,subprocess
B=Path('C:/Projects/TimeLearnerWorker');p=B/'controls/classic-nsgen-cap32-win14-actual-test-20261130-frozen-test/runtime.json';v=json.loads(p.read_bytes());print(json.dumps(dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size,executable=v['executable'],source_closure=v['source_closure'],sdk_head=subprocess.check_output(['git','-C',str(B/'source-tl0d-20261130'),'rev-parse','HEAD'],text=True).strip())))
'''
print(json.dumps(remote('Win14-Rs-verified-runtime-scope','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'))[:5000])
