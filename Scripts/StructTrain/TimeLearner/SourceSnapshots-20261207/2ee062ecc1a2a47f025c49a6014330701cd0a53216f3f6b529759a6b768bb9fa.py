from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
tasks=[('Elder-audit','11','/home/user/timelearner-refactor','Elder-ClassicNs-geometry8-full-audit-DATA-20261202'),('export-cost5','12','/home/user/Nmsdk-experiments','Jump12-recorded-export-cost5-native12GiB-20261202')]
def one(t):
 name,ip,base,job=t
 s='p='+repr(dict(base=base,job=job))+'\n'+r'''from pathlib import Path
import json,subprocess
O=Path(p['base'])/'readbacks'/p['job'];out={}
for n in ['progress.json','terminal.json','failure.json']:
 f=O/n
 if f.is_file():out[n]=json.loads(f.read_bytes())
out['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+p['job'],'-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True)
out['phase_records']=[json.loads(f.read_bytes())for f in O.glob('*/phase-result.json')]
out['phase_tail']={}
for f in O.glob('*/gate/native/elder-export-cost-*.jsonl'):
 with f.open('rb')as stream:stream.seek(max(0,f.stat().st_size-2500));out['phase_tail'][str(f)]=stream.read().decode('utf8',errors='replace')
print(json.dumps(out))
'''
 try:return dict(name=name,access='ok',observation=remote('audit-phase-'+name+'-20261202',ip,s,timeout=45))
 except Exception as e:return dict(name=name,access='failed',reason=repr(e))
with ThreadPoolExecutor(max_workers=2)as pool:rows=list(pool.map(one,tasks))
(T/'tl-audit-and-export-phase-status-20261202.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
for r in rows:print(json.dumps(r,ensure_ascii=False))
