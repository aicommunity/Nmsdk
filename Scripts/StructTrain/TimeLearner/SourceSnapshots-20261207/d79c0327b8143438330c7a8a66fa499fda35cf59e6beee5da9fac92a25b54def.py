from pathlib import Path
import os,sys,json,subprocess,concurrent.futures,tarfile,io,hashlib
T=Path(os.environ['TEMP']).resolve();R=Path('C:/Users/Bakhshiev/.codex/worktrees/tl-storage-maintenance/nmsdk-git')
O=T/'tl-data4-storage-actor-6f9663cfbcb8'
buffer=io.BytesIO()
with tarfile.open(fileobj=buffer,mode='w') as archive:
 for name,p in [('projection.json',O/'projection.json'),('Scripts.pack',O/'Scripts.pack'),('restore.py',R/'Scripts/StructTrain/TimeLearner/git_source_restore.py')]:
  raw=p.read_bytes();info=tarfile.TarInfo(name);info.size=len(raw);archive.addfile(info,io.BytesIO(raw))
payload=buffer.getvalue();digest=hashlib.sha256(payload).hexdigest()
S=r'''
from pathlib import Path
import io,os,sys,json,hashlib,tarfile,subprocess,shutil
B=Path(BASE);O=B/'maintenance/Data4Consolidation-20261206-a1/source-packet-6f9663cfbcb8';A=B/'operators/data4-storage-6f9663cfbcb8-20261206'
raw=sys.stdin.buffer.read(64*1024**2+1)
assert len(raw)<64*1024**2 and hashlib.sha256(raw).hexdigest()==DIGEST
assert B.is_dir() and B.resolve()==B
O.mkdir(parents=True,exist_ok=False)
with tarfile.open(fileobj=io.BytesIO(raw),mode='r:') as archive:
 assert sorted(archive.getnames())==['Scripts.pack','projection.json','restore.py']
 for member in archive:
  assert member.isfile()
  with (O/member.name).open('xb') as f:f.write(archive.extractfile(member).read())
namespace={};exec(compile((O/'restore.py').read_bytes(),str(O/'restore.py'),'exec'),namespace)
git=shutil.which('git') or 'C:/Program Files/Git/cmd/git.exe'
def command(directory,*args,raw=None):
 p=subprocess.run([git,'-C',str(directory),'-c','core.autocrlf=false','-c','gc.auto=0','-c','maintenance.auto=false',*args],input=raw,capture_output=True,timeout=300,creationflags=0x08000000 if os.name=='nt' else 0,env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'})
 if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace')[-2000:])
 return p.stdout
result=namespace['restore_repository'](A,json.loads((O/'projection.json').read_bytes()),O,git_command=command)
(O/'restore-result.json').write_text(json.dumps(result),encoding='utf8')
print(json.dumps({'actor':str(A),'result':result}))
'''
configs=[('11','/home/user/timelearner-refactor','python3'),('12','/home/user/Nmsdk-experiments','python3'),('4','/home/user/Nmsdk-experiments','python3'),('8','D:/Projects/TimeLearnerWorker','C:/Python313/python.exe'),('14','C:/Projects/TimeLearnerWorker','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe')]
configs.append(('17','/media/user/Data/TimeLearnerRefactor','python3'))
def one(c):
 h,b,py=c;code=S.replace('BASE',repr(b)).replace('DIGEST',repr(digest));compile(code,'remote','exec')
 cmd=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=10','-o','ServerAliveCountMax=6']
 if h!='12':cmd+=['-J','user@10.245.1.12']
 cmd+=['user@10.245.1.'+h,'"'+py+'" -B -c "exec(bytes.fromhex(\''+code.encode().hex()+'\'))"']
 p=subprocess.run(cmd,input=payload,capture_output=True,timeout=400)
 q=dict(returncode=p.returncode,stdout=p.stdout.decode('utf8',errors='replace'),stderr=p.stderr.decode('utf8',errors='replace'))
 (T/('tl-storage-receiver-actor-deploy-'+h+'-20261206.json')).write_text(json.dumps(q),encoding='utf8')
 print(h,q['returncode'],q['stdout'][-800:],q['stderr'][-500:],flush=True)
with concurrent.futures.ThreadPoolExecutor(2) as pool:list(pool.map(one,[c for c in configs if c[0] in ('12','17')]))
