from pathlib import Path
import ast,subprocess,hashlib,json,base64,sys,shutil
def prepare(p,host):
 s=p['scope'];base=Path('/home/user/Nmsdk-experiments') if host=='4' else Path('/home/user/Nmsdk-operators')
 A=base/'operators/generated-catalogue-capture-20261130' if host=='4' else base/'generated-catalogue-capture-20261130'
 assert shutil.disk_usage(base).free >= (16 if host=='4' else 34)*1024**3
 assert not A.exists();A.mkdir();raw=base64.b64decode(p['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==s['pack_sha256']
 subprocess.run(['git','init','-q',str(A)],check=True)
 subprocess.run(['git','-C',str(A),'config','core.autocrlf','false'],check=True)
 subprocess.run(['git','-C',str(A),'index-pack','--stdin'],input=raw,check=True,capture_output=True)
 (A/'.git/shallow').write_text(s['commit']+'\n','ascii')
 assert subprocess.check_output(['git','-C',str(A),'rev-parse',s['commit']+'^{tree}'],text=True).strip()==s['root_tree']
 subprocess.run(['git','-C',str(A),'sparse-checkout','init','--cone'],check=True,capture_output=True)
 subprocess.run(['git','-C',str(A),'sparse-checkout','set','Scripts'],check=True,capture_output=True)
 subprocess.run(['git','-C',str(A),'checkout','-qb','codex/generated-catalogue-capture',s['commit']],check=True,capture_output=True)
 assert not subprocess.check_output(['git','-C',str(A),'status','--porcelain','--untracked-files=all','--ignore-submodules=all'])
 assert(A/'Scripts/StructTrain/TimeLearner/stock_gen_psi_coordinator.py').is_file()
 r=dict(host=host,actor=str(A),tool_commit=s['commit'],Python_only=True,SDK_modified=False)
 if host=='4':
  q=p['q'];C=base/'requests'/q['job_id'];assert not C.exists();C.mkdir();raw=base64.b64decode(p['control_pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['control_sha256']
  subprocess.run(['git','init','-q',str(C)],check=True)
  subprocess.run(['git','-C',str(C),'index-pack','--stdin'],input=raw,check=True,capture_output=True)
  subprocess.run(['git','-C',str(C),'checkout','-qb','codex/generated-catalogue-tests',p['control_commit']],check=True,capture_output=True)
  assert hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256'];ast.parse((C/'worker.py').read_text('utf8'),feature_version=(3,10))
  unit='timelearner-'+q['job_id']
  subprocess.run(['systemd-run','--user','--quiet','--unit='+unit,'--service-type=exec','--property=MemoryMax=2147483648','--property=MemorySwapMax=0','--property=TasksMax=64','--property=RuntimeMaxSec=1800','--setenv=PYTHONDONTWRITEBYTECODE=1','/usr/bin/python3','-B',str(C/'worker.py')],check=True,capture_output=True)
  r.update(control_commit=p['control_commit'],request_sha256=hashlib.sha256((C/'request.json').read_bytes()).hexdigest(),unit=unit)
 print(json.dumps(r))
