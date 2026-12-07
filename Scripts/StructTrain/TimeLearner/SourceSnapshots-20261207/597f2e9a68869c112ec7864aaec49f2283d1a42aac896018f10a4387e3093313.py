"""Create own control Git, <=8MiB root metadata/input, and one actual archive unit."""
from pathlib import Path
import base64,hashlib,json,subprocess
T=Path('C:/Users/Bakhshiev/AppData/Local/Temp');C=T/'timelearner-Elder-ClassicRs-archive-fr1753-controls'
assert not (C/'dispatch-source.py').exists();(C/'dispatch-source.py').write_bytes(Path(__file__).read_bytes())
payload={p.name:base64.b64encode(p.read_bytes()).decode() for p in C.iterdir()}
incoming=base64.b64encode((T/'timelearner-Elder-ClassicRs-archive-api-fr1750/coordinator-90aac-source.pack').read_bytes()).decode()
remote='''from pathlib import Path
import base64,json,subprocess,os,hashlib,datetime
C=Path('/home/user/timelearner-refactor/controls/Elder-ClassicRs-archive-fr1753');O=Path('/home/user/timelearner-refactor/readbacks/Elder-ClassicRs-archive-fr1753')
S=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Elder-ClassicRs-closed-archive-fr1753')
assert not C.exists() and not O.exists() and not S.exists()
v=os.statvfs(C.parent);assert v.f_bavail*v.f_frsize>=1024**3+8*1024**2
payload=PAYLOAD
incoming=INCOMING
C.mkdir();O.mkdir();(O/'incoming').mkdir()
for n,b in payload.items():
 assert '/' not in n and n not in ('.','..');(C/n).write_bytes(base64.b64decode(b))
b=base64.b64decode(incoming);assert len(b)==3009672 and hashlib.sha256(b).hexdigest()=='bc22849c9c021c264a5f3bb0ce31b356a12ee2dedde8fa533dee7936801a5c33'
(O/'incoming/coordinator-90aac-source.pack').write_bytes(b)
compile((C/'worker.py').read_bytes(),'worker.py','exec')
for a in [['init','-b','codex/Elder-ClassicRs-archive-fr1753'],['config','user.name','TimeLearner same-Train archive'],['config','user.email','timelearner@localhost'],['config','gc.auto','0'],['config','maintenance.auto','false'],['add','.'],['commit','-qm','Declare same closed Elder Train byte archive and exact historical source inputs']]:
 subprocess.run(['git','-C',str(C),*a],check=True,capture_output=True)
assert not subprocess.check_output(['git','-C',str(C),'status','--porcelain','--untracked-files=all']).strip()
head=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD']).decode().strip()
subprocess.run(['git','-C',str(C),'bundle','create',str(O/'control.bundle'),'--all'],check=True,capture_output=True)
used=sum(p.stat().st_blocks*512 for d in (C,O) for p in d.rglob('*') if p.is_file());assert used<8*1024**2
unit='timelearner-Elder-ClassicRs-archive-fr1753.service'
d=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),control=str(C),control_commit=head,root_output=str(O),Data2_stage=str(S),unit=unit,root_allocated_before_launch=used,archive_no_new_Train=True)
with (O/'dispatch.json').open('x') as f:json.dump(d,f,indent=2);f.write('\\n');f.flush();os.fsync(f.fileno())
r=subprocess.run(['systemd-run','--user','--unit='+unit,'--property=Type=exec','--property=RemainAfterExit=yes','--property=MemoryMax=1G','--property=MemorySwapMax=0','--property=TasksMax=16','--property=RuntimeMaxSec=3600','--property=Nice=15','--property=CPUWeight=10','--setenv=PYTHONDONTWRITEBYTECODE=1','--setenv=GIT_NO_LAZY_FETCH=1','python3','-B',str(C/'worker.py')],capture_output=True)
assert not r.returncode,r.stderr.decode(errors='replace')
s=subprocess.check_output(['systemctl','--user','show',unit,'-p','MainPID','-p','InvocationID','-p','ControlGroup','-p','MemoryMax','-p','MemorySwapMax','-p','TasksMax','-p','ActiveState','-p','SubState']).decode();d['observed_unit']=dict(l.split('=',1) for l in s.splitlines() if '=' in l)
print(json.dumps(d))
'''
first,last=remote.split('payload=PAYLOAD\nincoming=INCOMING\n',1)
remote=first+'payload='+repr(payload)+'\nincoming='+repr(incoming)+'\n'+last
r=subprocess.run(['ssh','-J','user@10.245.1.12','-o','BatchMode=yes','-o','ConnectTimeout=8','user@10.245.1.11','python3','-B','-'],input=remote.encode(),capture_output=True,timeout=60)
p=T/'timelearner-Elder-ClassicRs-archive-dispatch-observed-fr1753.json';assert not p.exists();p.write_bytes(r.stdout if not r.returncode else json.dumps(dict(returncode=r.returncode,stderr=r.stderr.decode(errors='replace'))).encode())
assert not r.returncode,r.stderr.decode(errors='replace');print(r.stdout.decode())
