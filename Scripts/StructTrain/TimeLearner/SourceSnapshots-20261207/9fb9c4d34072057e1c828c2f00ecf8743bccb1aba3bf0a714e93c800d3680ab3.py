from tl_remote_api_20261130 import *
q=dict(commit='466cd421783e11753b544e2fd92c1b24d5e7fc86',pack=base64.b64encode((T/'tl-466-Python-scope.pack').read_bytes()).decode(),pack_sha256=hashlib.sha256((T/'tl-466-Python-scope.pack').read_bytes()).hexdigest())
s=r'''from pathlib import Path
import sys,base64,hashlib,json,subprocess,shutil
p=PAYLOAD;B=Path('/home/user/timelearner-refactor');A=B/'operators/fleet-workspace-466-20261130';assert not A.exists();assert shutil.disk_usage(B).free>=2*1024**3+128*1024**2;A.mkdir();raw=base64.b64decode(p['pack']);assert hashlib.sha256(raw).hexdigest()==p['pack_sha256'];subprocess.run(['git','init','-q',str(A)],check=True,capture_output=True);subprocess.run(['git','-C',str(A),'config','core.autocrlf','false'],check=True);subprocess.run(['git','-C',str(A),'index-pack','--stdin'],input=raw,check=True,capture_output=True);(A/'.git/shallow').write_text(p['commit']+'\n','ascii');subprocess.run(['git','-C',str(A),'sparse-checkout','init','--cone'],check=True,capture_output=True);subprocess.run(['git','-C',str(A),'sparse-checkout','set','Scripts'],check=True,capture_output=True);subprocess.run(['git','-C',str(A),'checkout','-qb','codex/fleet-workspace',p['commit']],check=True,capture_output=True);sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
_source_snapshot(A,p['commit']);print(json.dumps(dict(actor=str(A),head=p['commit'],Python_only=True,source_clean=True,existing_SDKs_changed=False)))
'''.replace('PAYLOAD',repr(q))
print(remote('Elder-current-python-actor','11',s))
