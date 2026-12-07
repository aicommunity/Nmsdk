from pathlib import Path
import sys,os,json,concurrent.futures,datetime
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,subprocess,datetime
B=Path('/media/user/Data/TimeLearnerRefactor');j='classic-rs-balanced-short16-parallel4-refresh-m40-20261202';M=B/'readbacks'/j;r=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
for n in ['progress.json','failure.json','terminal.json']:
 p=M/n
 if p.exists():
  v=json.loads(p.read_bytes());r[n]={k:x for k,x in v.items()if k!='cases'}
rows=[]
for p in sorted(M.glob('*-result.json')):
 v=json.loads(p.read_bytes());rows.append(dict(case_id=v['case_id'],counts={k:v['counts'][k]for k in ['TP','FP','FN','TN']},timing=v['timing'],model_revision=v['model_revision'],threshold=v['threshold']))
r['rows']=rows;r['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True)
print(json.dumps(r))'''
s12='''from pathlib import Path
import json,subprocess,datetime
B=Path('/home/user/Nmsdk-experiments');j='Jump12-native-lifecycle-storage-roundtrip49-20261202';O=B/'readbacks'/j;r=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
for n in ['progress.json','failure.json','terminal.json']:
 p=O/n
 if p.exists():r[n]=json.loads(p.read_bytes())
p=O/'worker.log';r['log_tail']=p.read_text('utf8')[-600:]if p.exists()else None
r['unit']=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True)
print(json.dumps(r))'''
with concurrent.futures.ThreadPoolExecutor(2)as e:
 fs={e.submit(remote,'runtime5-science-state','17',s):'M40-runtime5',e.submit(remote,'native49-state','12',s12):'Native49'}
 for f in concurrent.futures.as_completed(fs):
  name=fs[f];r=f.result();(T/('tl-'+name+'-state-20261202.json')).write_text(json.dumps(r,indent=2),'utf8')
  if name=='M40-runtime5':
   print(json.dumps({name:dict(UTC=r['UTC'],progress=r.get('progress.json'),failure=r.get('failure.json'),unit=r['unit'],rows=[dict(case_id=x['case_id'],counts=x['counts'])for x in r['rows']],timing_keys=list(r['rows'][0]['timing'])if r['rows']else [])}))
  else:print(json.dumps({name:r}))
