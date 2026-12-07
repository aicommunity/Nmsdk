from tl_remote_api_20261130 import *
import concurrent.futures
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');head=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip();assert head=='ad97e7d522a412a5ab476c5656d9f4608a0f0f8f'
rows=[('17','/media/user/Data/TimeLearnerRefactor','operators/matrix-python-guard89-0a0d-20261129','0a0d7c2344512fa214e89adb254b2c562fec1e71'),('12','/home/user/Nmsdk-experiments','operators/fleet-workspace-466-20261130','466cd421783e11753b544e2fd92c1b24d5e7fc86')]
prepared=[]
for ip,b,old,base in rows:
 raw=subprocess.check_output(['git','-C',str(R),'pack-objects','--revs','--stdout'],input=(head+'\n^'+base+'\n').encode(),timeout=120);payload=dict(base=b,old=old,old_commit=base,head=head,actor='operators/capacitance-admission-ad97-20261130',pack=base64.b64encode(raw).decode(),sha256=hashlib.sha256(raw).hexdigest());prepared.append((ip,payload));print('declared source transfer',ip,'Git pack bytes',len(raw))
s=r'''from pathlib import Path
import base64,hashlib,json,subprocess
p=PAYLOAD;B=Path(p['base']);old=B/p['old'];A=B/p['actor'];assert not A.exists()
def git(root,*args):return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.STDOUT).decode().strip()
assert git(old,'rev-parse','HEAD')==p['old_commit']and not git(old,'status','--porcelain','--ignore-submodules=all','--untracked-files=all');subprocess.run(['git','clone','--quiet','--shared','--no-checkout',str(old),str(A)],check=True,capture_output=True);raw=base64.b64decode(p['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['sha256'];subprocess.run(['git','-C',str(A),'index-pack','--stdin'],input=raw,check=True,capture_output=True);git(A,'sparse-checkout','init','--cone');git(A,'sparse-checkout','set','Scripts');git(A,'checkout','--detach',p['head']);assert git(A,'rev-parse','--show-toplevel')==str(A)and not git(A,'status','--porcelain','--ignore-submodules=all','--untracked-files=all');assert(A/'Scripts/StructTrain/TimeLearner/capacitance_training.py').is_file();print(json.dumps(dict(actor=str(A),head=git(A,'rev-parse','HEAD'),old_actor_unchanged=git(old,'rev-parse','HEAD')==p['old_commit'],shared_local_git_objects_only=True,pack_sha256=p['sha256'])))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'Ctrim-source-admission-'+ip,ip,s.replace('PAYLOAD',repr(p)),timeout=90):ip for ip,p in prepared}
 for f in concurrent.futures.as_completed(fs):print(fs[f],f.result())
