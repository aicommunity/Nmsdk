from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess,datetime
B=Path(CONFIG['base']);r={'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'jobs':{}}
for j in CONFIG['jobs']:
 O=B/'readbacks'/j;v={}
 for name in('terminal.json','failure.json','progress.json','compile-result.json','link-result.json','native-result.json'):
  p=O/name
  if p.is_file():v[name]=json.loads(p.read_bytes())
 v['unit']=subprocess.check_output(['systemctl','--user','show','tl-'+j,'-p','MainPID','-p','ActiveState','-p','SubState'],text=True);r['jobs'][j]=v
print(json.dumps(r))
'''
jobs=[('17',dict(base='/media/user/Data/TimeLearnerRefactor',jobs=['M40-cold-comparison-additional-fixture-build-20261204-r1','M40-cold-comparison-native-gate4-20261204-r1'])),('11',dict(base='/home/user/timelearner-refactor',jobs=['Elder-inhibition-Classic-Off-Train-primaries-20261203-r1','Elder-inhibition-Branch-Off-Train-primaries-20261203-r1','Elder-inhibition-ClassicRs-NextSeg-Both-Train-primaries-20261204-r1'])),('4',dict(base='/home/user/Nmsdk-experiments',jobs=['Worker4-nine-Linux-recognition-independent192-gallery384-20261203-r1'])),('12',dict(base='/home/user/Nmsdk-experiments',jobs=['Jump12-four-Off-Train-independent-archives-reader-20261204-r1']))]
def one(row):
 ip,c=row;r=remote('next-native-Train-archive-state-'+ip,ip,'CONFIG='+repr(c)+'\n'+s);(T/('tl-next-native-and-Train-state-'+ip+'-20261204.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');return dict(ip=ip,UTC=r['UTC'],jobs={j:dict(unit=v['unit'],progress=v.get('progress.json'),failure=v.get('failure.json'),compile=v.get('compile-result.json'),terminal={k:(len(x)if isinstance(x,list)else x)for k,x in v.get('terminal.json',{}).items()if k in('execution','validity','cases','complete_observations','figure_sets','restored_members','fixture_compiled')})for j,v in r['jobs'].items()})
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,j)for j in jobs]):
  try:print(json.dumps(f.result()),flush=True)
  except Exception as e:print(json.dumps({'error':repr(e)}),flush=True)
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner');a=json.loads((R/'StructuralInhibitionScientificProgress-20261203.json').read_bytes())['scientific_cases']
for case in('Classic-Rs-Gen-next_segment','Classic-Rs-Gen-both'):
 c=a[case];j=c['execution_job_id'];print(json.dumps(dict(case=case,source_job=j,source_control_exists=(T/(j+'-controls/request.json')).is_file(),audit=c.get('full_primary_audit'),full_archive=c.get('full_Train_primary_archive'))))
