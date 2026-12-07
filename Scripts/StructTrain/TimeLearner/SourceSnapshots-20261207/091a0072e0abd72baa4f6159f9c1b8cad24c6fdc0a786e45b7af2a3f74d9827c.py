"""Dispatch only the already-reviewed own exact-file cleanup unit; no Root/Pulse edits."""
from pathlib import Path
import base64, hashlib, io, json, subprocess, tarfile
T=Path('C:/Users/Bakhshiev/AppData/Local/Temp')
source=T/'timelearner-Elder-two-cache-cleanup-fr1744'
# Add the payload-free dispatcher itself to the new immutable control Git.
assert not (source/'dispatch-source.py').exists()
(source/'dispatch-source.py').write_bytes(Path(__file__).read_bytes())
payload={p.name:base64.b64encode(p.read_bytes()).decode() for p in source.iterdir()}
remote='''from pathlib import Path
import base64,datetime,hashlib,json,os,subprocess
c=Path('/home/user/timelearner-refactor/controls/Elder-two-restored-cache-cleanup-fr1744')
o=Path('/home/user/timelearner-refactor/readbacks/Elder-two-restored-cache-cleanup-fr1744')
assert not c.exists() and not o.exists()
v=os.statvfs(c.parent);assert v.f_bavail*v.f_frsize>=1024**3+8*1024**2
payload=PAYLOAD
assert sum(len(base64.b64decode(x)) for x in payload.values())<8*1024**2
c.mkdir();o.mkdir()
for n,b in payload.items():
 assert '/' not in n and n not in ('.','..')
 (c/n).write_bytes(base64.b64decode(b))
compile((c/'worker.py').read_bytes(),'worker.py','exec')
for a in [['init','-b','codex/Elder-two-restored-cache-cleanup-fr1744'],['config','user.name','TimeLearner exact cache cleanup'],['config','user.email','timelearner@localhost'],['config','gc.auto','0'],['config','maintenance.auto','false'],['add','.'],['commit','-qm','Pin approved exact two-cache manifest, byte proofs and bounded unlink helper']]:
 subprocess.run(['git','-C',str(c),*a],capture_output=True,check=True)
head=subprocess.check_output(['git','-C',str(c),'rev-parse','HEAD']).decode().strip()
assert not subprocess.check_output(['git','-C',str(c),'status','--porcelain','--untracked-files=all']).strip()
subprocess.run(['git','-C',str(c),'bundle','create',str(o/'control.bundle'),'--all'],capture_output=True,check=True)
unit='timelearner-Elder-two-restored-cache-cleanup-fr1744.service'
d=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),control_commit=head,unit=unit,control=str(c),output=str(o),bundle_sha256=hashlib.sha256((o/'control.bundle').read_bytes()).hexdigest(),memory_bytes=1073741824,tasks=16,maximum_wall_seconds=1800,approved_manifest_sha256='b4002c3bdf2cd83d9727f721f5cadadc8212bd10317f580e404bf21088db9dbe')
with (o/'dispatch.json').open('x') as f:json.dump(d,f,indent=2);f.write('\\n');f.flush();os.fsync(f.fileno())
r=subprocess.run(['systemd-run','--user','--unit='+unit,'--property=Type=exec','--property=RemainAfterExit=yes','--property=MemoryMax=1G','--property=MemorySwapMax=0','--property=TasksMax=16','--property=RuntimeMaxSec=1800','--property=Nice=15','--property=CPUWeight=10','--setenv=PYTHONDONTWRITEBYTECODE=1','--setenv=GIT_NO_LAZY_FETCH=1','python3','-B',str(c/'worker.py')],capture_output=True)
assert r.returncode==0,r.stderr.decode(errors='replace')
s=subprocess.check_output(['systemctl','--user','show',unit,'-p','MainPID','-p','InvocationID','-p','ControlGroup','-p','MemoryMax','-p','TasksMax','-p','ActiveState','-p','SubState']).decode()
d['observed_unit']=dict(l.split('=',1) for l in s.splitlines() if '=' in l)
print(json.dumps(d))
'''.replace('PAYLOAD',repr(payload))
r=subprocess.run(['ssh','-J','user@10.245.1.12','-o','BatchMode=yes','-o','ConnectTimeout=8','user@10.245.1.11','python3','-B','-'],input=remote.encode(),capture_output=True,timeout=60)
dest=T/'timelearner-Elder-two-cache-cleanup-dispatch-observed-fr1744.json'
assert not dest.exists()
dest.write_bytes(r.stdout if r.returncode==0 else json.dumps(dict(returncode=r.returncode,stderr=r.stderr.decode(errors='replace'),stdout=r.stdout.decode(errors='replace'))).encode())
assert r.returncode==0,r.stderr.decode(errors='replace')
print(r.stdout.decode())
