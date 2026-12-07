from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
linux=r'''from pathlib import Path
import json,subprocess,datetime
B=Path(CONFIG['base']);r={'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat()}
for j in CONFIG['jobs']:
 O=B/'readbacks'/j;v={}
 for n in ('terminal.json','failure.json','progress.json','cache-readback.json','owner.json'):
  p=O/n
  if p.is_file():v[n]=json.loads(p.read_bytes())
 v['unit']=subprocess.check_output(['systemctl','--user','show','tl-'+j,'-p','MainPID','-p','ActiveState','-p','SubState'],text=True)
 if CONFIG.get('primary'):
  p=Path(CONFIG['primary'])/j/'train/native/execution.json'
  if p.is_file():
   e=json.loads(p.read_bytes());v['Native_training_execution']={k:x for k,x in e.items()if k in ('execution','training_outcome','completed_boundary','model_revision','terminal_boundary')}
 r[j]=v
print(json.dumps(r))
'''
windows=r'''from pathlib import Path
import json,datetime
B=Path(CONFIG['base']);r={'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat()}
for j in CONFIG['jobs']:
 v={}
 for p in (B/'jobs'/j/'terminal.json',B/'jobs'/j/'failure.json',B/'controls'/(j+'-prepare')/'bootstrap-failure.json',B/'controls'/(j+'-prepare')/'prepared-archive.json'):
  if p.is_file():v[p.name]=json.loads(p.read_bytes())
 r[j]=v
print(json.dumps(r))
'''
configs=[
 ('17','python3',dict(base='/media/user/Data/TimeLearnerRefactor',primary='/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/M40-structural-inhibition-20261203',jobs=['M40-inhibition-Branch-Ns-Gen-off-20261203-r1','M40-inhibition-Branch-Rs-Gen-off-20261203-r1','M40-inhibition-BranchNs-Off-retained-recognition-20261203-r1','M40-offload-closed-ClassicRs-fr1110-cache-20261203-r1','M40-inhibition-BranchNs-Off-retained-recognition-20261203-r2','M40-inhibition-BranchNs-Off-retained-recognition-20261203-r3'])),
 ('12','python3',dict(base='/home/user/Nmsdk-experiments',primary='/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/Jump12-structural-inhibition-H1-20261203',jobs=['Jump12-inhibition-Classic-Ns-Gen-off-20261203-r1','Jump12-inhibition-Classic-Rs-Gen-off-20261203-r1','Jump12-inhibition-ClassicRs-Preinh-retained-recognition-20261203-r1','Jump12-inhibition-ClassicNs-Off-retained-recognition-20261203-r1','Jump12-inhibition-ClassicNs-NextSeg-retained-recognition-20261203-r1','Jump12-inhibition-ClassicNs-SegEI-retained-recognition-20261203-r1','Jump12-inhibition-ClassicNs-Preinh-retained-recognition-20261203-r1','Jump12-inhibition-ClassicRs-Off-retained-recognition-20261203-r1'])),
 ('11','python3',dict(base='/home/user/timelearner-refactor',jobs=['Elder-inhibition-ClassicRs-Preinh-retained-full-audit-20261203-r1','Elder-inhibition-BranchNs-Off-retained-full-audit-20261203-r1','Elder-inhibition-ClassicNs-Off-retained-full-audit-20261203-r1','Elder-inhibition-ClassicRs-Off-retained-full-audit-20261203-r1','Elder-inhibition-BranchRs-Off-retained-full-audit-20261203-r1','Elder-inhibition-ClassicNs-NextSeg-SegEI-Train-primaries-20261203-r2'])),
 ('4','python3',dict(base='/home/user/Nmsdk-experiments',jobs=['Worker4-ClassicNs-Both-independent16-gallery32-20261203-r1','Worker4-ClassicRs-SegEI-independent24-gallery48-20261203-r2','Worker4-BranchRs-Preinh-independent16-gallery32-20261203-r1','Worker4-BranchRs-Preinh-correct-labels32-20261203-r1'])),
 ('8','C:/Python313/python.exe -X utf8',dict(base='D:/Projects/TimeLearnerWorker',jobs=['win8-inhibition-branchrs-preinh-both-complete-primary-20261203-r1']))
]
for ip,py,q in configs:
 if ip=='12':q['jobs'].append('Jump12-inhibition-BranchRs-Off-retained-recognition-20261203-r1')
 if ip=='11':q['jobs'].append('Elder-inhibition-Classic-Preinh-Train-primaries-20261203-r1')
 if ip=='4':q['jobs'].append('Worker4-ClassicNs-NextSeg-SegEI-Train-independent-reader-20261203-r1')
def one(c):
 ip,py,q=c;r=remote('finite20-current-'+ip,ip,'CONFIG='+repr(q)+'\n'+(windows if ip=='8'else linux),py=py,timeout=55)
 (T/('tl-finite20-current-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2)+'\n','utf8')
 brief={}
 for j,v in r.items():
  if not isinstance(v,dict):continue
  t=v.get('terminal.json',{});brief[j]=dict(unit=v.get('unit'),progress=v.get('progress.json'),failure=v.get('failure.json',v.get('bootstrap-failure.json')),terminal={k:t[k]for k in('execution','validity','complete_observations','figure_sets','members','expanded_bytes','compressed_bytes','all_Native_groups_closed','full_native_Train_audit_passed','training_outcome')if k in t},Test_counts=t.get('Test',{}).get('counts'),training={k:x for k,x in v.get('Native_training_execution',{}).items()if k!='terminal_boundary'},cache=v.get('cache-readback.json'))
 return dict(ip=ip,records=brief)
with concurrent.futures.ThreadPoolExecutor(max_workers=5)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,c)for c in configs]):
  try:print(json.dumps(f.result()),flush=True)
  except Exception as e:print(json.dumps(dict(error=repr(e))),flush=True)
