import sys,os,json,datetime,concurrent.futures
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
jobs=[('17','/media/user/Data/TimeLearnerRefactor','M40-matched-ClassicNs-native-frozen8-20261204-r1'),('12','/home/user/Nmsdk-experiments','Jump12-matched-BranchNs-legacy-native-Train-20261204-r1'),('11','/home/user/timelearner-refactor','Elder-matched-ClassicNs-legacy-independent24-gallery48-20261204-r1')]
def poll(item):
 ip,base,job=item
 script='''import json,subprocess,datetime,shutil
from pathlib import Path
base=BASE;job=JOB
O=Path(base)/'readbacks'/job
r=dict(job=job,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),parent=subprocess.run(['systemctl','--user','show','tl-'+job+'.service','-p','MainPID','-p','ActiveState','-p','SubState','-p','Result'],capture_output=True,text=True).stdout)
for name in ['terminal.json','failure.json','final-closure.json']:
 p=O/name
 if p.exists():r[name]=json.loads(p.read_bytes())
r['readback_files']=[p.name for p in O.iterdir() if p.is_file()] if O.exists() else []
r['home_free_bytes']=shutil.disk_usage('/home/user').free
print(json.dumps(r))
'''.replace('BASE',repr(base)).replace('JOB',repr(job))
 try:
  r=remote('status-now-'+ip+'-20261204',ip,script,timeout=45)
  (T/('tl-status-verified-'+ip+'-20261204.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
  out={k:r[k] for k in ['job','UTC','parent','home_free_bytes']}
  for n in ['failure.json','final-closure.json']:
   if n in r:out[n]=r[n] if n.startswith('failure') else {k:v for k,v in r[n].items() if k!='groups'}
  if 'terminal.json' in r:
   t=r['terminal.json'];out['terminal']={k:v for k,v in t.items() if k not in ['cases','phases','files','source_namespace','source_inventory']}
   if 'phases' in t:out['phases']={k:{'metrics':v.get('metrics'),'early':v.get('early_target_spike_count'),'lag':v.get('target_spike_lags_from_last_input')} for k,v in t['phases'].items()}
   if 'cases' in t:out['cases']=[{'test_id':v.get('test_id'),'result':v.get('result'),'scientific_Train':v.get('scientific_Train')} for v in t['cases']]
  else:out['readback_files']=r['readback_files']
  return out
 except Exception as e:return {'ip':ip,'error':str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
 for out in ex.map(poll,jobs): print(json.dumps(out,ensure_ascii=False))
