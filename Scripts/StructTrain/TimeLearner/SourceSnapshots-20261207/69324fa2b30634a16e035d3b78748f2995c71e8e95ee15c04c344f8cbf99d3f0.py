from pathlib import Path
import sys,os,json,concurrent.futures,importlib.util
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
sp=importlib.util.spec_from_file_location('p',T/'tl-current-inhibition-eval-20261203.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
# The probe module above only records existing states; it never submits a job.
for ip,b,j,py in m.cfgs[:2]:
 j=j[:-2]+'r2';r=remote('accepted-current-r2-'+ip,ip,m.s.replace('BASE',repr(b)).replace('JOB',repr(j)),py=py);(T/('tl-accepted-current-r2-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2),'utf8')
 brief={}
 for path,v in r.items():
  brief[path]={}
  for k,val in v.items():
   if k=='terminal.json':brief[path][k]=dict(execution=val.get('execution'),tests={c:d['counts']for c,d in val.get('tests',{}).items()},proposals={c:d['status']for c,d in val.get('proposals',{}).items()},all_native_groups_closed=val.get('all_native_groups_closed'))
   elif k!='top':brief[path][k]=val
 print(ip,json.dumps(brief))
s='''from pathlib import Path
import json
O=Path('/home/user/Nmsdk-experiments/readbacks/Jump12-L8-real-confirmation-and-frozen-Test16-20261203-r1');r={}
for n in ('confirmation-result.json','frozen-test-result.json','terminal.json','failure.json','progress.json'):
 p=O/n
 if p.exists():r[n]=json.loads(p.read_bytes())
print(json.dumps(r))
'''
r=remote('L8-confirmation-progress','12',s);(T/'tl-L8-confirmation-progress-20261203.json').write_text(json.dumps(r,indent=2),'utf8');print('12',json.dumps(r)[:2400])
