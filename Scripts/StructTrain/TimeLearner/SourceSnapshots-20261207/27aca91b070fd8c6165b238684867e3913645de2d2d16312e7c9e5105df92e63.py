from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import ast,datetime,json,os,sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
old=ast.parse((T/'tl-parallel-increase-disk-probe-20261202.py').read_text('utf8'))
parts={n.targets[0].id:ast.literal_eval(n.value)for n in old.body if isinstance(n,ast.Assign)and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)and n.targets[0].id in ('COMMON','LIN','WIN')}
tasks=[
 ('Elder','11','python3',dict(output='/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Elder-ClassicNs-quarter-geometry8-only-20261202',volumes=['/home/user','/mnt/disk2tb/Nmsdk-StructTrainExpData'])),
 ('M40','17','python3',dict(output='/home/user/TimeLearnerCadenceOutputs/classic-rs-balanced-long16-parallel4-refresh-m40-20261202',volumes=['/home/user','/media/user/Data','/mnt/disk2tb/Nmsdk-StructTrainExpData'])),
 ('Win14','14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8',dict(output='C:/Projects/TimeLearnerWorker/jobs/classic-rs-quarter-budget32-cold-win14-20261201',volumes=['C:/Projects/TimeLearnerWorker'])),
 ('Win8','8','C:/Python313/python.exe -X utf8',dict(output='D:/Projects/TimeLearnerWorker/jobs/classic-rs-quarter20k-group18000-cold-win8-20261202',volumes=['D:/Projects/TimeLearnerWorker'])),
 ('Jump12','12','python3',dict(output='/home/user/Nmsdk-experiments/readbacks/classic-ns-geometry8-native-eval-jump12-20261202',volumes=['/home/user','/mnt/disk2tb/Nmsdk-StructTrainExpData'])),
 ('Worker4','4','python3',dict(output='/home/user/Nmsdk-experiments/readbacks/classic-ns-tau-cquarter-cadence32-worker4-20261201',volumes=['/home/user','/mnt/disk2tb/Nmsdk-StructTrainExpData']))]
def one(t):
 name,ip,py,p=t
 try:return dict(name=name,access='ok',observation=remote('parallel-resource-refresh-'+name+'-20261202',ip,'p='+repr(p)+'\n'+parts['COMMON']+(parts['WIN']if name.startswith('Win')else parts['LIN']),py=py,timeout=60))
 except Exception as e:return dict(name=name,access='failed',reason=repr(e))
with ThreadPoolExecutor(max_workers=6)as pool:rows=list(pool.map(one,tasks))
(T/'tl-parallel-resource-refresh-20261202.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
for r in rows:
 if r['access']!='ok':print(json.dumps(r));continue
 v=r['observation'];w=v.get('Windows_samples',[]);u=v['output_after']
 print(json.dumps(dict(name=r['name'],UTC=v['UTC'],sample_seconds=round(v['sample_seconds'],2),cpu=v.get('cpu_busy_percent'),iowait=v.get('cpu_iowait_percent'),disks=v.get('block_IO')or[s['disks']for s in w],memory=v.get('memory'),output_GiB=round(u.get('logical_bytes',0)/1024**3,3),output_files=u.get('files'),output_growth_bytes=v['output_size_growth_bytes'],volumes=[dict(path=x['path'],free_GiB=round(x['free_bytes']/1024**3,3))for x in v['volumes']],Native=v.get('Native')or(w[-1]['processes']if w else[])),ensure_ascii=False))
