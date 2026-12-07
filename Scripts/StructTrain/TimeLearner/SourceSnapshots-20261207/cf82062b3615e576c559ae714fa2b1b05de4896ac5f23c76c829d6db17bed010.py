from tl_remote_api_20261130 import *
import concurrent.futures
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');head='ad97e7d522a412a5ab476c5656d9f4608a0f0f8f'
def git(*a):return subprocess.check_output(['git','-C',str(R),*a])
assert git('rev-parse','HEAD').decode().strip()==head
entries=git('ls-tree','-r','-t',head).decode().splitlines();objects={head,git('rev-parse',head+'^{tree}').decode().strip()}
for row in entries:
 meta,path=row.split('\t',1);mode,typ,oid=meta.split()
 if typ=='tree' or (typ=='blob' and (path.startswith('Scripts/')or'/'not in path)):objects.add(oid)
raw=subprocess.check_output(['git','-C',str(R),'pack-objects','--stdout','--window=0'],input=('\n'.join(sorted(objects))+'\n').encode(),timeout=120)
p=dict(head=head,pack=base64.b64encode(raw).decode(),sha256=hashlib.sha256(raw).hexdigest(),objects=len(objects),actor='operators/capacitance-admission-ad97-r2-20261130')
print('self-contained scoped Git pack',len(raw),'bytes',len(objects),'objects')
script=r'''from pathlib import Path
import ast,base64,hashlib,json,subprocess,traceback
p=PAYLOAD;A=Path(BASE)/p['actor'];assert not A.exists()
def git(*args,input=None):
 r=subprocess.run(['git','-C',str(A),*args],input=input,capture_output=True)
 if r.returncode:raise RuntimeError(dict(args=args,returncode=r.returncode,stdout=r.stdout.decode(errors='replace')[-2000:],stderr=r.stderr.decode(errors='replace')[-4000:]))
 return r.stdout.decode().strip()
try:
 A.mkdir();git('init','-q');raw=base64.b64decode(p['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['sha256'];git('index-pack','--stdin',input=raw);(A/'.git/shallow').write_text(p['head']+'\n');git('sparse-checkout','init','--cone');git('sparse-checkout','set','Scripts');git('checkout','--detach',p['head']);assert git('rev-parse','--show-toplevel')==str(A)and git('rev-parse','HEAD')==p['head']and not git('status','--porcelain','--ignore-submodules=all','--untracked-files=all');f=A/'Scripts/StructTrain/TimeLearner/capacitance_training.py';ast.parse(f.read_text('utf8'));assert f.is_file();print(json.dumps(dict(actor=str(A),head=p['head'],pack_sha256=p['sha256'],objects=p['objects'],checkout_verified=True,private_shallow_exact_commit=True,scope='Scripts and root regular files; no SDK/runtime mutation')))
except BaseException as e:print(json.dumps(dict(failed=True,reason=str(e),traceback=traceback.format_exc())));raise
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'Ctrim-scoped-source-r2-'+ip,ip,script.replace('PAYLOAD',repr(p)).replace('BASE',repr(b)),timeout=100):ip for ip,b in [('17','/media/user/Data/TimeLearnerRefactor'),('12','/home/user/Nmsdk-experiments')]}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],f.result())
  except BaseException as ex:print(fs[f],'FAILED',str(ex))
