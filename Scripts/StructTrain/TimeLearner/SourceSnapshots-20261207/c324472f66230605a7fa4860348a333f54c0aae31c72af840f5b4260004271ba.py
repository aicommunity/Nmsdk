from pathlib import Path
import os,subprocess,json,ast
T=Path(os.environ['TEMP'])
cleanup=r'''
from pathlib import Path
import sys,json,hashlib,shutil
B=Path('/home/user/timelearner-refactor');O=B/'maintenance/Data4Consolidation-20261206-a1/outside-11';A=B/'operators/data4-storage-39afbbc188af-20261206'
sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
closed=inspect(O/'contained');assert closed['all_processes_closed']
reg=Reservations.open_existing(B/'resource-reservations.sqlite3')
assert not any(r['state']=='held'and r['job_id']=='Data4-outside-inventory-11-20261206-a1'for r in reg.inspect()['leases'])
f=json.loads((O/'payload/failure.json').read_bytes());assert f['error']=="ValueError('inventory_disk_budget_exceeded')"
files=[]
for p in (O/'payload').glob('inventory.sqlite3*'):
 assert p.parent==O/'payload' and p.is_file()and not p.is_symlink()
 files.append(dict(path=str(p),bytes=p.stat().st_size))
write_json_record(O/'discard-owned-failed-database-plan.json',dict(kind='discard_regenerable_own_failed_discovery_cache',closure=closed,files=files,source_files_changed=False),output_root=O)
for row in files:
 p=Path(row['path']);assert p.stat().st_size==row['bytes'];p.unlink()
write_json_record(O/'discard-owned-failed-database-result.json',dict(files_removed=len(files),bytes_removed=sum(r['bytes']for r in files),failure_record_preserved=True,source_files_changed=False),output_root=O)
print(json.dumps(dict(free_bytes=shutil.disk_usage(B).free,cache_bytes_removed=sum(r['bytes']for r in files))))
'''
command=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12','user@10.245.1.11','python3 -B -']
p=subprocess.run(command,input=cleanup,capture_output=True,text=True,timeout=60)
(T/'tl-Elder-failed-discovery-cache-retired-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)),encoding='utf8')
print('cache',p.returncode,p.stdout[-1000:],p.stderr[-1000:],flush=True)
assert p.returncode==0
m=ast.parse((T/'tl_launch_outside_storage_inventories_20261206.py').read_text(encoding='utf8'))
L=next(ast.literal_eval(n.value)for n in m.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='L'for t in n.targets))
L=L.replace('host=HOST;B=Path(BASE);A=B/\'operators\'/ACTOR',"host='11';B=Path('/home/user/timelearner-refactor');A=B/'operators/data4-storage-39afbbc188af-20261206'")
L=L.replace("('outside-'+host)","('outside-'+host+'-a2')").replace("'Data4-outside-inventory-'+host+'-20261206-a1'","'Data4-outside-inventory-'+host+'-20261206-a2'")
L=L.replace("(8 if host=='4' else 2)","(8 if host=='4' else 4)").replace('excluded=[O]','excluded=[O.parent]')
L=L.replace('ba956d9cac0390b59b6eb056da7a5f9e7b42597b','39afbbc188af0c5a7ece457c3d8677e5bcd7b0fe')
compile(L,'bootstrap','exec')
p=subprocess.run(command,input=L,capture_output=True,text=True,timeout=60)
(T/'tl-Elder-storage-discovery-a2-launch-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)),encoding='utf8')
print('a2',p.returncode,p.stdout[-1800:],p.stderr[-1400:])
