from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import ast, datetime, json, os, sys

T=Path(os.environ['TEMP']).resolve()
sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote

# Reuse the already reviewed, read-only OS counters; do not execute its old jobs.
source=ast.parse((T/'tl-parallel-further-disk-20261202-b1.py').read_text('utf8'))
texts={n.targets[0].id:ast.literal_eval(n.value) for n in source.body
       if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
       and n.targets[0].id in ('COMMON','LIN','WIN')}
tasks=[
 ('Elder','11','python3',dict(output='/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/Elder-ClassicNs-quarter-geometry8-only-20261202',volumes=['/home/user','/mnt/disk2tb/Nmsdk-StructTrainExpData'])),
 ('M40','17','python3',dict(output='/home/user/TimeLearnerCadenceOutputs/classic-rs-balanced-long16-parallel4-refresh-m40-20261202',volumes=['/home/user','/media/user/Data','/mnt/disk2tb/Nmsdk-StructTrainExpData'])),
 ('Win14','14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8',dict(output='C:/Projects/TimeLearnerWorker/jobs/classic-rs-quarter-budget32-cold-win14-20261201',volumes=['C:/Projects/TimeLearnerWorker','//10.245.1.15/E/Nmsdk-StructTrainExpData'])),
 ('Win8','8','C:/Python313/python.exe -X utf8',dict(output='D:/Projects/TimeLearnerWorker/jobs/classic-rs-quarter20k-group18000-cold-win8-20261202',volumes=['D:/Projects/TimeLearnerWorker','//10.245.1.15/E/Nmsdk-StructTrainExpData'])),
 ('Jump12','12','python3',dict(output='/home/user/Nmsdk-experiments/readbacks/Jump12-native-compatibility-clock16-20261202',volumes=['/home/user','/mnt/disk2tb/Nmsdk-StructTrainExpData'])),
 ('Worker4','4','python3',dict(output='/home/user/Nmsdk-experiments/readbacks/classic-ns-tau-cquarter-cadence32-worker4-20261201',volumes=['/home/user','/mnt/disk2tb/Nmsdk-StructTrainExpData']))]

extra=r'''
physical=set()
for d in Path('/sys/devices/system/cpu').glob('cpu[0-9]*'):
 try:physical.add(((d/'topology/physical_package_id').read_text().strip(),(d/'topology/core_id').read_text().strip()))
 except OSError:pass
result['physical_cores']=len(physical)
result['new_Native_calls']=0
if p['output'].startswith('/home/user/TimeLearnerCadenceOutputs/'):
 meta=Path('/media/user/Data/TimeLearnerRefactor/readbacks')
 closed=meta/'classic-rs-balanced-short16-parallel4-refresh-m40-20261202'
 out=Path('/home/user/TimeLearnerCadenceOutputs')/closed.name
 rows=[]
 for terminal in sorted(out.glob('*/terminal.json')):
  case=terminal.parent; row=dict(case_id=case.name,groups=[])
  for rel in ['controller','run/process']:
   group=case/rel
   if not (group/'result.json').is_file():continue
   r=json.loads((group/'result.json').read_bytes())
   state=json.loads((group/'terminal-unit-state.json').read_bytes())
   row['groups'].append(dict(role=rel,execution=r['execution'],all_processes_closed=r['all_processes_closed'],wall_seconds=r['wall_seconds'],persisted_peak_fields={k:v for k,v in state.items() if 'peak' in k.lower()},state_peak_fields={k:v for k,v in state.get('state',{}).items()if 'peak' in k.lower()}))
  rows.append(row)
 result['closed_short16']=dict(output=usage(out),cases=rows,terminal_present=(closed/'terminal.json').is_file(),final_peak_unknown_unless_explicitly_saved=True)
 current=meta/Path(p['output']).name
 result['current_progress']=json.loads((current/'progress.json').read_bytes())if(current/'progress.json').is_file()else None
'''

def one(task):
 name,ip,py,p=task
 body=texts['WIN']if name.startswith('Win')else texts['LIN'].replace('print(json.dumps(result))',extra+'\nprint(json.dumps(result))')
 script='p='+repr(p)+'\n'+texts['COMMON']+body
 ast.parse(script)
 try:return dict(name=name,access='ok',observation=remote('parallel-fresh-'+name+'-20261202-c1',ip,script,py=py,timeout=60))
 except Exception as e:return dict(name=name,access='failed',reason=repr(e))

with ThreadPoolExecutor(max_workers=6)as pool:rows=list(pool.map(one,tasks))
document=dict(kind='timelearner_parallel_growth_fresh_readback',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),read_only=True,new_Native_calls=0,running_requests_changed=False,workers=rows)
path=T/'tl-parallel-fresh-capacity-20261202-c1.json'
path.write_text(json.dumps(document,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
for r in rows:
 if r['access']!='ok':print(json.dumps(r));continue
 v=r['observation']
 print(json.dumps(dict(name=r['name'],physical_cores=v.get('physical_cores'),cpu_busy=v.get('cpu_busy_percent'),iowait=v.get('cpu_iowait_percent'),disks=v.get('block_IO'),Windows_disks=[s['disks']for s in v.get('Windows_samples',[])],volumes=v['volumes'],output_GiB=v['output_after'].get('logical_bytes',0)/1024**3,Native=v.get('Native'),closed_short16_GiB=v.get('closed_short16',{}).get('output',{}).get('logical_bytes',0)/1024**3,closed_cases=len(v.get('closed_short16',{}).get('cases',[])),progress=v.get('current_progress')),ensure_ascii=False))
print('saved',path)
