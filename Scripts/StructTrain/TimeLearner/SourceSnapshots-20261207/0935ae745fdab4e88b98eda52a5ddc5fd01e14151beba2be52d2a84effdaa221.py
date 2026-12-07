from pathlib import Path
import os,sys,json,concurrent.futures
sys.path.insert(0,str(Path(os.environ['TEMP'])))
from tl_remote_api_20261130 import remote
elder=r'''from pathlib import Path
import subprocess,json
j='timelearner-Elder-ClassicRs-candidate-predecessor-balanced-short-pair-20261201-r6.service'
fields=['MainPID','ActiveState','ExecMainStatus','MemoryPeak','MemoryCurrent','OOMPolicy','ControlGroup','Result']
state=subprocess.check_output(['systemctl','--user','show',j,*sum([['-p',f]for f in fields],[])],text=True)
logs=subprocess.run(['journalctl','--user','-u',j,'-n','24','--no-pager','-o','short-iso'],capture_output=True,text=True,timeout=10)
print(json.dumps(dict(state=state,journal=logs.stdout[-7000:],stderr=logs.stderr)))
'''
win=r'''from pathlib import Path
import json,sys,hashlib,shutil,importlib.util
B=Path('D:/Projects/TimeLearnerWorker');A=B/'source-bundle-inventory-73e87-20261201';arc=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');v=Path('//10.245.1.15/E/Nmsdk-StructTrainExpData');out=dict(actor_present=A.is_dir(),disk=shutil.disk_usage(B)._asdict(),matplotlib_spec=str(importlib.util.find_spec('matplotlib')),archive_marker=hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest(),data_marker=json.loads((v/'data.root.json').read_bytes()))
paths=[]
for p in B.iterdir():
 if p.is_dir() and any(x in p.name.lower()for x in ['matplotlib','plotting','render']):paths.append(str(p))
out['possible_render_libraries']=paths;print(json.dumps(out))
'''
with concurrent.futures.ThreadPoolExecutor(2)as pool:
 f=[('Elder',pool.submit(remote,'Elder-r6-child-failure-journal-20261201','11',elder)),('Win8',pool.submit(remote,'Win8-independent88-renderer-ssh-preflight-20261201','8',win,'C:/Python313/python.exe'))]
 for name,p in f:
  try:print(json.dumps(dict(worker=name,result=p.result()),indent=2))
  except Exception as e:print(json.dumps(dict(worker=name,error=repr(e))))
