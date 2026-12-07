from pathlib import Path
import os,sys,json,concurrent.futures,subprocess
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
jobs={'4':('/home/user/Nmsdk-experiments','Worker4-migration467-final-production-cli-20261205-r1'),'17':('/media/user/Data/TimeLearnerRefactor','M40-Win8-20k-retained-source-primary-20261205-r1')}
def one(ip):
 B,J=jobs[ip]
 s='''from pathlib import Path
import json,subprocess
O=Path(BASE)/'readbacks'/JOB;v={}
for n in ('terminal.json','failure.json','catalogue.json','tests.json','result.json','progress.json'):
 p=O/n
 if p.is_file():v[n]=json.loads(p.read_bytes())
p=O/'worker.log'
if p.is_file():v['log_tail']=p.read_text('utf8')[-1800:]
v['controller']=subprocess.check_output(['systemctl','--user','show','tl-'+JOB+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID','-p','MemoryCurrent'],text=True)
print(json.dumps(v))
'''.replace('BASE',repr(B)).replace('JOB',repr(J))
 return remote('final-stage9-and-Windows-source-'+ip,ip,s)
with concurrent.futures.ThreadPoolExecutor(2) as ex:out=dict(zip(jobs,ex.map(one,jobs)))
(T/'tl-final-stage9-and-Windows-source-current-20261205.json').write_text(json.dumps(out,indent=2),'utf8')
for ip,v in out.items():print(ip,json.dumps(v)[:5500])
