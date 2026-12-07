from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,sys,subprocess,datetime,shutil
B=Path('/home/user/Nmsdk-experiments');J='branch-rs-balanced-short16-parallel4-jump12-20261201-r2';O=B/'readbacks'/J
sys.path.insert(0,str(B/'operators/frozen-cadence-91d2b4f25720-20261201'))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.runtime import file_record
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');snapshot=pool.inspect()
physical={(p.read_text().strip(),(p.parent/'physical_package_id').read_text().strip())for p in Path('/sys/devices/system/cpu').glob('cpu[0-9]*/topology/core_id')}
groups=[]
for p in [*O.glob('*/controller/contained'),*O.glob('*/run/process/contained')]:
 if not(p/'owned-unit.json').is_file():continue
 binding=json.loads((p/'owned-unit.json').read_bytes());group=Path('/sys/fs/cgroup')/binding['control_group'].lstrip('/');v=dict(path=str(p),closure=inspect(p)['all_processes_closed'])
 for key in ['memory.current','memory.peak','memory.max','memory.events','memory.swap.current']:
  if(group/key).is_file():v[key]=(group/key).read_text().strip()
 result=p.parent/'result.json'
 if result.is_file():
  r=json.loads(result.read_bytes());v['result_keys']=list(r)
  for k in ['peak_memory_bytes','peak_rss_bytes','maximum_memory_bytes','resource_usage','wall_seconds']:
   if k in r:v[k]=r[k]
 groups.append(v)
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),physical_cores=len(physical),logical_cpus=__import__('os').cpu_count(),capacity=snapshot['capacity'] if 'capacity'in snapshot else pool.capacity,reserved=snapshot['reserved'],output_tree_apparent_bytes=int(subprocess.check_output(['du','-sb',str(O)],text=True).split()[0]),local_free_bytes=shutil.disk_usage(B).free,data2_free_bytes=shutil.disk_usage('/mnt/disk2tb/Nmsdk-StructTrainExpData').free,groups=groups)))
'''
v=remote('Jump12-further-parallel-resource-proof-20261201','12',s,timeout=60)
print(json.dumps(dict(UTC=v['UTC'],physical_cores=v['physical_cores'],logical_cpus=v['logical_cpus'],capacity=v['capacity'],reserved=v['reserved'],output_tree_apparent_bytes=v['output_tree_apparent_bytes'],local_free_bytes=v['local_free_bytes'],data2_free_bytes=v['data2_free_bytes'],live_groups=[r for r in v['groups']if not r['closure']],closed_groups=len([r for r in v['groups']if r['closure']])),ensure_ascii=False))
