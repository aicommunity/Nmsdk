from tl_remote_api_20261130 import *
import concurrent.futures
rows=[('11','/home/user/timelearner-refactor','Elder-retire-verified-Rs-short-pair-working-copies-20261130'),('4','/home/user/Nmsdk-experiments','ClassicRs-short-matched-reset-pairs-Soma-LT-report4-20261130')]
s=r'''from pathlib import Path
import json,subprocess
p=PAYLOAD;B=Path(p['base']);O=B/'readbacks'/p['job'];out=dict(files=sorted(x.name for x in O.iterdir())[:18]if O.is_dir()else[])
for n in ['terminal.json','failure.json']:
 f=O/n
 if f.is_file():out[n]=json.loads(f.read_bytes())
out['state']=subprocess.check_output(['systemctl','--user','show','timelearner-'+p['job']+'.service','-p','LoadState','-p','MainPID','-p','ActiveState','-p','Result'],text=True);out['journal']=subprocess.check_output(['journalctl','--user','-u','timelearner-'+p['job']+'.service','-n','10','--no-pager','-o','cat'],text=True)[-2200:];print(json.dumps(out))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as pool:
 fs={pool.submit(remote,j+'-bounded-diagnosis',ip,s.replace('PAYLOAD',repr(dict(base=b,job=j)))):j for ip,b,j in rows}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],json.dumps(f.result())[:5000])
  except Exception as e:print(fs[f],repr(e))
