from pathlib import Path
import json,os,ast,subprocess,concurrent.futures,datetime
T=Path(os.environ['TEMP']).resolve(strict=True)
SCRIPT=r'''
from pathlib import Path
import os,json,shutil,subprocess,sqlite3,time
ip=HOST
roots=[]
for p in Path('/home/user').iterdir():
 if p.is_dir()and any(w in p.name.lower()for w in('nmsdk','timelearner','tlagent','tl-agent')):roots.append(p)
if ip=='17':
 for p in Path('/media/user/Data').iterdir():
  if p.is_dir()and any(w in p.name.lower()for w in('nmsdk','timelearner','tlagent','tl-agent')):roots.append(p)
rows=[]
for root in roots:
 if root.is_symlink():rows.append(dict(path=str(root),symlink=True,target=str(root.resolve())));continue
 v=subprocess.run(['du','-x','-B1','--max-depth=1',str(root)],capture_output=True,text=True,timeout=140)
 entries=[]
 for line in v.stdout.splitlines():
  size,path=line.split('\t',1);entries.append(dict(path=path,allocated_bytes=int(size)))
 rows.append(dict(path=str(root),returncode=v.returncode,errors=v.stderr[-1200:],entries=entries))
processes=[]
for proc in Path('/proc').glob('[0-9]*'):
 try:
  if int(proc.name)==os.getpid():continue
  exe=str((proc/'exe').resolve());cmd=(proc/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
  if any(w in(exe+' '+cmd).lower()for w in('nmsdk','timelearner','neuromodeler','tl-agent')):
   fields=(proc/'stat').read_text().rsplit(') ',1)[1].split()
   processes.append(dict(pid=int(proc.name),executable=exe,start_ticks=fields[19],state=fields[0],root_matches=[str(r)for r in roots if str(r)in(exe+' '+cmd)],native='neuromodeler'in exe.lower(),script_files=[s for s in cmd.split()if s.endswith('.py')][:3]))
 except(OSError,ValueError,IndexError):pass
mounts=[]
for root,marker in [('/media/user/Data/Nmsdk-StructTrainExpArchive','archive.root.json'),('/mnt/disk4tb/Nmsdk-StructTrainExpArchive','archive.root.json'),('/mnt/disk2tb/Nmsdk-StructTrainExpData','data.root.json')]:
 p=Path(root)
 if p.exists():
  z=shutil.disk_usage(p);f=p/marker
  mounts.append(dict(path=root,free_bytes=z.free,total_bytes=z.total,marker=json.loads(f.read_bytes())if f.is_file()else None))
ledgers=[]
bases=[Path('/media/user/Data/TimeLearnerRefactor'),Path('/home/user/timelearner-refactor'),Path('/home/user/Nmsdk-experiments')]
for base in bases:
 if not base.is_dir():continue
 for db in base.glob('resource-reservations*.sqlite3'):
  try:
   con=sqlite3.connect('file:'+str(db)+'?mode=ro',uri=True);con.row_factory=sqlite3.Row
   held=[dict(r)for r in con.execute("select * from leases where state='held'")];con.close()
   for r in held:
    for k in('owner','resources','demands','controller'):
     if k in r and r[k]is not None:r[k]=json.loads(r[k])
   ledgers.append(dict(path=str(db),held=held))
  except Exception as e:ledgers.append(dict(path=str(db),error=repr(e)))
home=shutil.disk_usage('/home/user')
print(json.dumps(dict(host=ip,UTC=__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),home_free_bytes=home.free,roots=rows,processes=processes,mounts=mounts,ledgers=ledgers)))
'''
def one(ip):
 s=SCRIPT.replace('HOST',repr(ip));ast.parse(s)
 cmd=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=3']
 if ip!='12':cmd+=['-J','user@10.245.1.12']
 cmd+=['user@10.245.1.'+ip,'python3 -B -']
 try:
  v=subprocess.run(cmd,input=s,capture_output=True,text=True,encoding='utf8',timeout=300)
  row=dict(host=ip,returncode=v.returncode)
  if v.returncode:row['error']=v.stderr[-1600:]
  else:row['inventory']=json.loads(v.stdout)
 except Exception as e:row=dict(host=ip,error=repr(e))
 (T/('tl-cleanup-server-'+ip+'-inventory-20261206.json')).write_text(json.dumps(row,ensure_ascii=False,indent=2),'utf8')
 return row
with concurrent.futures.ThreadPoolExecutor(4)as pool:rows=list(pool.map(one,['11','17','12','4']))
for r in rows:
 if'inventory'not in r:print(json.dumps(r));continue
 x=r['inventory'];print(json.dumps(dict(host=r['host'],home_free_GiB=round(x['home_free_bytes']/1024**3,2),recognized_processes=len(x['processes']),held_leases=sum(len(v.get('held',[]))for v in x['ledgers']),roots=[dict(path=v['path'],GiB=round(next((e['allocated_bytes']for e in v.get('entries',[])if e['path']==v['path']),0)/1024**3,2),returncode=v.get('returncode'))for v in x['roots']])))
