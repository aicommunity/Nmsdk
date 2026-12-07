from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
tasks=[('Elder-audit-r3','11','/home/user/timelearner-refactor','Elder-ClassicNs-geometry8-full-audit-DATA-20261202-r3'),('export-cost5','12','/home/user/Nmsdk-experiments','Jump12-recorded-export-cost5-native12GiB-20261202'),('M40-long16','17','/media/user/Data/TimeLearnerRefactor','classic-rs-balanced-long16-parallel4-refresh-m40-20261202')]
def one(t):
 name,ip,base,job=t
 s='p='+repr(dict(base=base,job=job))+'\n'+r'''from pathlib import Path
import json,subprocess,datetime
O=Path(p['base'])/'readbacks'/p['job'];out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
for n in ['progress.json','terminal.json','failure.json']:
 f=O/n
 if f.is_file():
  q=json.loads(f.read_bytes());out[n]={k:v for k,v in q.items()if k not in ['source','traceback','cases','trials','results']}
out['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+p['job'],'-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True)
out['phase_records']=[json.loads(f.read_bytes())for f in O.glob('*/phase-result.json')]
observations=[]
for f in O.glob('*/gate/native/elder-export-cost-*.jsonl'):
 rows=[json.loads(line)for line in f.read_text().splitlines()if line]
 peaks=[int(r['memory']['memory.peak'])for r in rows if r.get('memory',{}).get('memory.peak','').isdigit()]
 observations.append(dict(phase=f.parent.parent.parent.name,latest_phase=rows[-1]['phase'],edge=rows[-1]['edge'],elapsed_seconds=rows[-1]['elapsed_seconds'],max_observed_cgroup_peak_bytes=max(peaks)if peaks else None,records=len(rows)))
out['cost_observations']=observations;out['result_files']=len(list(O.glob('*-result.json')))
print(json.dumps(out))
'''
 try:return dict(name=name,access='ok',observation=remote('compact-active-'+name+'-20261202',ip,s,timeout=45))
 except Exception as e:return dict(name=name,access='failed',reason=repr(e))
with ThreadPoolExecutor(max_workers=3)as pool:rows=list(pool.map(one,tasks))
(T/'tl-compact-active-science-20261202.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
for r in rows:print(json.dumps(r,ensure_ascii=False))
