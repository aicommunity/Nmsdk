import subprocess,json
s='''from pathlib import Path
import json,sqlite3
B=Path('/media/user/Data/TimeLearnerRefactor');p=json.loads((B/'readbacks/storage-cleanup-static-duplicates-20261206-a1/plan.json').read_bytes());targets=[B/r['target']['path']for r in p['rows']];keep=[B/r['keeper']['path']for r in p['rows']];hits=[];protected=[]
for db in B.glob('resource-reservations*.sqlite3'):
 c=sqlite3.connect('file:'+str(db)+'?mode=ro',uri=True)
 for job,resources in c.execute("select job_id,resources from leases where state='held'"):
  for r in json.loads(resources):
   root=Path(r['canonical_path']);over=[str(t)for t in targets if t.is_relative_to(root)or root.is_relative_to(t)]
   if over:hits.append(dict(db=str(db),job=job,root=str(root),targets=over))
   if root.name.startswith('runtime-'):protected.append(dict(root=str(root),exists=root.is_dir(),remaining_libraries=len(list((root/'Lib.CMake').glob('lib*.a'))),targets=len(over)))
 c.close()
print(json.dumps(dict(deleted_targets_intersecting_any_held_resource=hits,protected_legacy_runtime=protected)))
'''
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=s,capture_output=True,text=True,timeout=40)
print(p.returncode,p.stdout,p.stderr[-1000:])
