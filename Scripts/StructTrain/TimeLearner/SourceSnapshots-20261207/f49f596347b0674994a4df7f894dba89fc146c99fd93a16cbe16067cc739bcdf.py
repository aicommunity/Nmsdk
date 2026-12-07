from pathlib import Path
import ast,json,os,sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote
tree=ast.parse((T/'tl-parallel-further-disk-20261202-b1.py').read_text('utf8'))
texts={n.targets[0].id:ast.literal_eval(n.value)for n in tree.body if isinstance(n,ast.Assign)and isinstance(n.targets[0],ast.Name)and n.targets[0].id in ('COMMON','WIN')}
p=dict(output='D:/Projects/TimeLearnerWorker/jobs/classic-rs-quarter20k-group18000-cold-win8-20261202',volumes=['D:/Projects/TimeLearnerWorker'])
script='p='+repr(p)+'\n'+texts['COMMON']+texts['WIN']
r=remote('parallel-fresh-Win8-retry-20261202-c2','8',script,py='C:/Python313/python.exe -X utf8',timeout=60)
doc=dict(name='Win8',access='ok',observation=r,scope='read-only local D volume; original denied shared UNC probe retained separately',new_Native_calls=0)
(T/'tl-parallel-fresh-win8-retry-20261202-c2.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
print(json.dumps(dict(output_GiB=r['output_after'].get('logical_bytes',0)/1024**3,volumes=r['volumes'],disks=[s['disks']for s in r['Windows_samples']]),ensure_ascii=False))
