from pathlib import Path
import subprocess,os,json
T=Path(os.environ['TEMP'])
s='''from pathlib import Path
import json,shutil,os
R=Path('/media/user/Data');rows=[]
for p in R.iterdir():
 try:rows.append(dict(name=p.name,directory=p.is_dir(),symlink=p.is_symlink(),target=str(p.resolve())if p.is_symlink()else None))
 except OSError as e:rows.append(dict(name=p.name,error=repr(e)))
roots=[]
for name,marker in [('/media/user/Data/Nmsdk-StructTrainExpArchive','archive.root.json'),('/mnt/disk2tb/Nmsdk-StructTrainExpData','data.root.json')]:
 p=Path(name);z=shutil.disk_usage(p);roots.append(dict(path=name,free_bytes=z.free,total_bytes=z.total,marker=json.loads((p/marker).read_bytes())))
print(json.dumps(dict(UTC=__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),Data4_children=rows,roots=roots)))
'''
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=s,capture_output=True,text=True,encoding='utf8',timeout=40)
assert p.returncode==0,p.stderr[-1500:];x=json.loads(p.stdout)
(T/'tl-data4-consolidation-quick-20261206.json').write_text(json.dumps(x,ensure_ascii=False,indent=2),'utf8')
print(json.dumps(dict(children=x['Data4_children'],roots=[dict(path=r['path'],free_GiB=round(r['free_bytes']/1024**3,3),total_TiB=round(r['total_bytes']/1024**4,3))for r in x['roots']])))
