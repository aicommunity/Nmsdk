from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json,subprocess
p=PAYLOAD;B=Path(p['base']);O=B/'readbacks'/p['job'];r={}
for n in ['protocol-tests.json','failure.json','terminal.json','progress.json']:
 if(O/n).is_file():
  v=json.loads((O/n).read_bytes());r[n]={k:v[k]for k in ['testsRun','skipped','errors','failures','successful','log','reason','traceback','execution','order','phase','UTC']if k in v}
r['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+p['job']+'.service','-p','MainPID','-p','ActiveState','-p','SubState'],text=True);print(json.dumps(r))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'Rs-fourth-reset-first-status-'+ip,ip,s.replace('PAYLOAD',repr(dict(base=b,job=j)))):ip for ip,b,j in [('12','/home/user/Nmsdk-experiments','rs-fourth-reset-candidate12-20261130'),('17','/media/user/Data/TimeLearnerRefactor','rs-fourth-reset-baseline17-20261130')]}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:3600])
  except BaseException as ex:print(fs[f],str(ex))
