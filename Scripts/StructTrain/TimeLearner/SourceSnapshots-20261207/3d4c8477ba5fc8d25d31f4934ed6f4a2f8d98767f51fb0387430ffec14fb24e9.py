from tl_remote_api_20261130 import *
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');head='66a869be4622363cc57ba444b81cf61b89010be1'
def git(*args):return subprocess.check_output(['git','-C',str(R),*args])
objects={head,git('rev-parse',head+'^{tree}').decode().strip()}
for row in git('ls-tree','-r','-t',head).decode().splitlines():
 meta,path=row.split('\t',1);mode,kind,oid=meta.split()
 if kind=='tree'or(kind=='blob'and(path.startswith('Scripts/')or'/'not in path)):objects.add(oid)
raw=git('pack-objects','--stdout','--window=0',)if False else subprocess.check_output(['git','-C',str(R),'pack-objects','--stdout','--window=0'],input=('\n'.join(sorted(objects))+'\n').encode(),timeout=120)
p=dict(head=head,pack=base64.b64encode(raw).decode(),sha256=hashlib.sha256(raw).hexdigest(),actor='/home/user/Nmsdk-experiments/operators/source-links-66a869be4-20261130')
s=r'''from pathlib import Path
import base64,hashlib,json,subprocess
p=PAYLOAD;A=Path(p['actor']);assert not A.exists();A.mkdir()
def git(*args,input=None):
 r=subprocess.run(['git','-C',str(A),*args],input=input,capture_output=True)
 if r.returncode:raise RuntimeError(r.stderr.decode(errors='replace')[-3000:])
 return r.stdout.decode().strip()
git('init','-q');raw=base64.b64decode(p['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['sha256'];git('index-pack','--stdin',input=raw);(A/'.git/shallow').write_text(p['head']+chr(10));git('sparse-checkout','init','--cone');git('sparse-checkout','set','Scripts');git('checkout','--detach',p['head']);assert git('rev-parse','HEAD')==p['head']and git('rev-parse','--show-toplevel')==str(A)and not git('status','--porcelain','--ignore-submodules=all','--untracked-files=all');assert(A/'Scripts/StructTrain/TimeLearner/frozen_fourth_reset_control.py').is_file();print(json.dumps(dict(actor=str(A),head=p['head'],pack_sha256=p['sha256'],scope='Scripts and root files',SDK_changed=False)))
'''
print(remote('source-links-reader4-actor-deployed','4',s.replace('PAYLOAD',repr(p)),timeout=100))
