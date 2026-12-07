from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
jobs={'11':('Elder-final-current-CLI-routes-20261205-r1','/home/user/timelearner-refactor'),'12':('Jump12-final-ClassicNs-Fast3-real-confirmation-and-frozen-Test16-20261205-r1','/home/user/Nmsdk-experiments')}
def one(ip):
 J,B=jobs[ip]
 script='''from pathlib import Path
import json,subprocess,sys
O=Path(BASE)/'readbacks'/JOB;v={}
for n in ('terminal.json','failure.json','progress.json','confirmation-result.json','frozen-test-result.json','reservation.json'):
 p=O/n
 if p.is_file():v[n]=json.loads(p.read_bytes())
v['controller']=subprocess.check_output(['systemctl','--user','show','tl-'+JOB+'.service','-p','MainPID','-p','InvocationID','-p','ActiveState','-p','MemoryCurrent','-p','Result'],text=True)
if IP=='12':
 sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/Nmsdk-experiments/operators/matched-physical-485c2ee51047-20261204')
 from Scripts.StructTrain.TimeLearner.contained_process import inspect
 P=O/'confirmation/process/contained'
 if (P/'owned-unit.json').is_file():v['confirmation_Native']=inspect(P)
print(json.dumps(v))
'''.replace('BASE',repr(B)).replace('JOB',repr(J)).replace('IP',repr(ip))
 return remote('final-CLI-and-confirmation-'+ip,ip,script)
with concurrent.futures.ThreadPoolExecutor(2) as ex:out=dict(zip(jobs,ex.map(one,jobs)))
(T/'tl-final-current-CLI-and-Classic-confirmation-20261205.json').write_text(json.dumps(out,indent=2),'utf8')
for ip,v in out.items():
 if ip=='11':print(ip,json.dumps({k:({s:t for s,t in w.items()if s!='checks'}if k=='terminal.json'else w)for k,w in v.items()})[:4500])
 else:print(ip,json.dumps(v)[:4500])
