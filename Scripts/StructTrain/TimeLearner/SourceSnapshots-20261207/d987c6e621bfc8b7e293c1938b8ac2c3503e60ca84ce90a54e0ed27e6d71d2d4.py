from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
jobs={'12':('Jump12-final-ClassicNs-Fast3-native-threshold-20261205-r1','/home/user/Nmsdk-experiments'),'4':('Worker4-ClassicNsFast3-interrupted-source-independent-20261205-r1','/home/user/Nmsdk-experiments')}
def one(ip):
 J,B=jobs[ip]
 script='''from pathlib import Path
import json,subprocess
O=Path(BASE)/'readbacks'/JOB;v={}
for n in ('terminal.json','failure.json','receipt.json','prepared.json'):
 p=O/n
 if p.is_file():v[n]=json.loads(p.read_bytes())
v['controller']=subprocess.check_output(['systemctl','--user','show','tl-'+JOB+'.service','-p','MainPID','-p','InvocationID','-p','ActiveState','-p','Result','-p','MemoryCurrent'],text=True)
print(json.dumps(v))
'''.replace('BASE',repr(B)).replace('JOB',repr(J))
 return remote('final-ClassicNsFast-follow-'+ip,ip,script)
with concurrent.futures.ThreadPoolExecutor(2) as ex:out=dict(zip(jobs,ex.map(one,jobs)))
(T/'tl-final-ClassicNsFast-threshold-and-reader-current-20261205.json').write_text(json.dumps(out,indent=2),'utf8')
for ip,v in out.items():print(ip,json.dumps(v)[:5200])
