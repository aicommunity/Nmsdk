from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import hashlib,json
p=Path('D:/Projects/TimeLearnerWorker/controls/classic-nsgen-roundrobin1-win8-actual-test-20261130-frozen-test/runtime.json');v=json.loads(p.read_bytes());print(json.dumps(dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),source=v['windows_source_root'],closure=v['source_closure'])))
'''
print(json.dumps(remote('Win8-Rs-COn-runtime-scope','8',s,py='C:/Python313/python.exe'))[:4500])
