from pathlib import Path
import os,sys,json,concurrent.futures
sys.path.insert(0,str(Path(os.environ['TEMP'])));from tl_remote_api_20261130 import remote
w=r'''from pathlib import Path
import json,hashlib,datetime
C=Path('D:/Projects/TimeLearnerWorker/controls/classic-rs-con-actual-recognition-win8-20261201');rows={}
for p in C.glob('*.json'):
 if p.name not in['failure.json','controller-terminal.json','conversion-closed.json','baseline-closed.json','threshold-proposal.json','confirmation-closed.json','frozen-test-closed.json']:continue
 raw=p.read_bytes();v=json.loads(raw)
 if p.name=='threshold-proposal.json':v={k:v[k]for k in ['status','threshold','lower_peak','upper_peak','full_matrix_peak_margin','nonspiking_proxy']if k in v}
 rows[p.name]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),value=v)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=rows)))
'''
e=r'''from pathlib import Path
import json,subprocess,datetime
B=Path('/home/user/timelearner-refactor');j='Elder-ClassicRs-candidate-predecessor-balanced-short-pair-20261201-r8';P=B/'readbacks'/(j+'-prepare');out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),state=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState'],text=True),files={})
for name in ['terminal.json','failure.json','test-progress.txt']:
 p=P/name
 if p.is_file():out['files'][name]=json.loads(p.read_bytes())if name.endswith('.json')else p.read_text()[-4500:]
print(json.dumps(out))
'''
m=r'''from pathlib import Path
import json,hashlib,datetime
B=Path('/media/user/Data/TimeLearnerRefactor');S=B/'readbacks/M40-ClassicRs-AsymRm-C1nF-Cquarter-cold-pair-20261201';out=[]
for profile in['asymrm_c1nf','tau_h0_cquarter']:
 N=S/profile/'train/native';e=json.loads((N/'execution.json').read_bytes());p=N/'train_stopped_summary.json';rows=[dict(path=r['path'],bytes=r['bytes'])for r in e['artifacts']if any(k in r['path']for k in ['event','summary','trace'])];v=json.loads(p.read_bytes())if p.stat().st_size<1024**2 else None;out.append(dict(profile=profile,summary_file=dict(path=str(p),size=p.stat().st_size),summary=v,selected_artifacts=rows[:20]))
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),cases=out)))
'''
with concurrent.futures.ThreadPoolExecutor(3)as pool:
 for role,f in [('Win8',pool.submit(remote,'Win8-COn-current-recognition-result-20261201','8',w,'C:/Python313/python.exe')),('Elder',pool.submit(remote,'Elder-r8-preparation-specific-live-20261201','11',e)),('M40',pool.submit(remote,'M40-cold-Train-terminal-summaries-for-algorithm-20261201','17',m))]:
  try:print(json.dumps(dict(role=role,result=f.result()),indent=2))
  except Exception as x:print(json.dumps(dict(role=role,error=repr(x))))
