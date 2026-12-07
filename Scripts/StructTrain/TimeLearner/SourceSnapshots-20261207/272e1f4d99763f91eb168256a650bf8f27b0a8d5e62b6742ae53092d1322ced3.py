from pathlib import Path
import os,json,subprocess,ast,hashlib,base64
T=Path(os.environ['TEMP'])
def remote(name,ip,script,py='python3',timeout=55):
 ast.parse(script)
 cmd=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8']
 if ip!='12':cmd+=['-J','user@10.245.1.12']
 cmd+=['user@10.245.1.'+ip,py+' -B -']
 p=subprocess.run(cmd,input=script,text=True,encoding='utf8',capture_output=True,timeout=timeout)
 r=dict(rc=p.returncode,stdout=p.stdout,stderr=p.stderr);(T/('tl-cycle-'+name+'-20261130.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
 if p.returncode:raise RuntimeError(name+': '+p.stderr[-2000:])
 return json.loads(p.stdout)
def pack_controls(D,message):
 def git(*a,**kw):return subprocess.check_output(['git','-C',str(D),*a],stderr=subprocess.STDOUT,**kw)
 (D/'.gitattributes').write_bytes(b'* -text\n');git('init','-q');git('add','.');git('-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm',message)
 head=git('rev-parse','HEAD').decode().strip();raw=git('pack-objects','--revs','--stdout',input=(head+'\n').encode())
 return dict(commit=head,pack=base64.b64encode(raw).decode(),pack_sha256=hashlib.sha256(raw).hexdigest())
def control_dispatch(ip,B,job,D,*,memory=10*1024**3,wall=11000,transport_timeout=55,cpu_quota_percent=100):
 p=pack_controls(D,'Declare '+job);p.update(base=B,job=job,memory=memory,wall=wall,cpu_quota_percent=cpu_quota_percent)
 script='''from pathlib import Path
import ast,base64,hashlib,json,subprocess,time
p=PAYLOAD
B=Path(p['base']);C=B/'requests'/p['job'];O=B/'readbacks'/p['job'];assert not C.exists()and not O.exists()
raw=base64.b64decode(p['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['pack_sha256'];C.mkdir();subprocess.run(['git','init','-q',str(C)],check=True,capture_output=True);subprocess.run(['git','-C',str(C),'index-pack','--stdin'],input=raw,check=True,capture_output=True);subprocess.run(['git','-C',str(C),'checkout','-qb','codex/declared-control',p['commit']],check=True,capture_output=True)
q=json.loads((C/'request.json').read_bytes());assert hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256'];ast.parse((C/'worker.py').read_text('utf8'),feature_version=(3,10))
subprocess.run(['systemd-run','--user','--quiet','--unit='+q['unit'],'--service-type=exec','--property=MemoryMax='+str(p['memory']),'--property=MemorySwapMax=0','--property=TasksMax=128','--property=CPUQuota='+str(p['cpu_quota_percent'])+'%','--property=Nice=10','--property=KillMode=control-group','--property=RuntimeMaxSec='+str(p['wall']),'--property=TimeoutStopSec=20','--setenv=PYTHONDONTWRITEBYTECODE=1','/usr/bin/python3','-B',str(C/'worker.py'),str(C/'request.json')],check=True,capture_output=True);time.sleep(1)
print(json.dumps(dict(control_commit=p['commit'],request_sha256=hashlib.sha256((C/'request.json').read_bytes()).hexdigest(),unit=q['unit'],state=subprocess.check_output(['systemctl','--user','show',q['unit']+'.service','-p','MainPID','-p','ActiveState','-p','SubState','-p','InvocationID'],text=True))))
'''.replace('PAYLOAD',repr(p))
 return remote(job+'-dispatch',ip,script,timeout=transport_timeout)
