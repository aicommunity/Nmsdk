from pathlib import Path
import ast,base64,hashlib,json,subprocess,time
def prepare(p):
 q=p['queue'];b=Path('/home/user/Nmsdk-experiments');c=b/'requests'/q['job_id'];assert not c.exists()and not(b/'readbacks'/q['job_id']).exists()
 raw=base64.b64decode(p['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['sha256']
 c.mkdir();subprocess.run(['git','init','-q',str(c)],check=True)
 subprocess.run(['git','-C',str(c),'index-pack','--stdin'],input=raw,check=True,capture_output=True)
 subprocess.run(['git','-C',str(c),'checkout','-qb','codex/BranchGen-actual-audit-20261130',p['commit']],check=True,capture_output=True)
 assert hashlib.sha256((c/'worker.py').read_bytes()).hexdigest()==q['worker_sha256']and hashlib.sha256((c/'origin-closure.json').read_bytes()).hexdigest()==q['origin_closure_sha256']
 ast.parse((c/'worker.py').read_text('utf8'),feature_version=(3,10))
 cmd=['systemd-run','--user','--quiet','--unit='+q['unit'],'--service-type=exec','--property=MemoryMax=10737418240','--property=MemorySwapMax=0','--property=TasksMax=128','--property=CPUQuota=100%','--property=Nice=10','--property=KillMode=control-group','--property=RuntimeMaxSec=11000','--property=TimeoutStopSec=20','--setenv=PYTHONDONTWRITEBYTECODE=1','/usr/bin/python3','-B',str(c/'worker.py'),str(c/'request.json')]
 subprocess.run(cmd,check=True,capture_output=True);time.sleep(2)
 s=subprocess.check_output(['systemctl','--user','show',q['unit']+'.service','-p','MainPID','-p','ActiveState','-p','SubState','-p','InvocationID'],text=True)
 print(json.dumps(dict(control_commit=p['commit'],request_sha256=hashlib.sha256((c/'request.json').read_bytes()).hexdigest(),state=s)))
