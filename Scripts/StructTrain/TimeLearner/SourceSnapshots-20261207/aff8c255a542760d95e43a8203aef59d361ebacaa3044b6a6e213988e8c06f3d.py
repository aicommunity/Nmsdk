from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,sys,datetime
B=Path('C:/Projects/TimeLearnerWorker');C=B/'controls/classic-nsgen-cap32-win14-actual-test-20261130-frozen-test';S=B/'jobs'/C.name
files=[]
for D in [C,S]:
 for p in list(D.glob('*'))+list(D.glob('*/*')):
  if p.is_file():files.append(dict(path=str(p),bytes=p.stat().st_size))
q=json.loads((C/'request.json').read_bytes())if(C/'request.json').exists()else {}
selected={k:v for k,v in q.items()if k in ['source','source_controls','source_manifest','runtime','runtime_path','model','actor','python_root','sdk','worker_root','base']}
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=files,request_selected=selected)))
'''
print(json.dumps(remote('Win14-parallel-benchmark-inputs-20261201','14',s,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8'),ensure_ascii=False))
