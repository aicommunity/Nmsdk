from pathlib import Path
import os,sys,json,subprocess,hashlib,base64
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
repos=[dict(role='Bin',local='E:/Science-Repo/nmsdk-bin-integrate-20261205',old='caee178328f5ed934c961093de2a28e10cc9b326',new='74d1ca746fe2606e4b54b2b9ef873db0cd3d7b93'),dict(role='root',local='E:/Science-Repo/nmsdk-probe-budget-boundary',old='f95a0daef25a2622c18a01e1f08d21bbfc8a0ef8',new='ca40335068c16f7a8c0b3c161418cf6070b32b7f')];witness=json.loads((T/'tl-stage9-linux-primary-refs-20261205.json').read_bytes())['12']['rows'];payload=[]
for rec in repos:
 raw=subprocess.check_output(['git','-C',rec['local'],'pack-objects','--revs','--stdout'],input=(rec['new']+'\n^'+rec['old']+'\n').encode());assert len(raw)<8*1024**2
 row=next(x for x in witness if x['role']==rec['role']);assert set(row['remote_tracking'].values())=={rec['new']};payload.append(dict(role=rec['role'],old=rec['old'],new=rec['new'],pack=base64.b64encode(raw).decode(),pack_sha256=hashlib.sha256(raw).hexdigest(),pack_bytes=len(raw),origin_witness=row['remote_tracking']))
script='''from pathlib import Path
import os,json,hashlib,base64,subprocess,shutil
payload=PAYLOAD
rows=[];env={**os.environ,'GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','GIT_NO_LAZY_FETCH':'1'}
for base in ('/home/user/Nmsdk','/home/user/tl-agent/Nmsdk'):
 for q in payload:
  W=Path(base)/'Bin' if q['role']=='Bin'else Path(base)
  def git(*args,input=None):
   p=subprocess.run(['git','-C',str(W),*args],input=input,capture_output=True,timeout=45,env=env)
   if p.returncode:raise ValueError(str(args)+':'+p.stderr.decode(errors='replace')[-1000:])
   return p.stdout.decode().strip()
  assert Path(git('rev-parse','--show-toplevel')).resolve()==W
  raw=base64.b64decode(q['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==q['pack_sha256']
  head=git('rev-parse','HEAD');index=Path(git('rev-parse','--git-path','index'));index=index if index.is_absolute()else W/index;ih=hashlib.sha256(index.read_bytes()).hexdigest()
  refs=['refs/heads/'+n for n in ('develop','dendr_timelearner')]+['refs/remotes/origin/'+n for n in ('develop','dendr_timelearner')];prior={n:git('rev-parse',n)for n in refs};assert all(v==q['old']for v in prior.values())
  wt=git('worktree','list','--porcelain');assert not any('branch '+x in wt.splitlines()for x in refs[:2])
  floor=int(1.5*1024**3);free=shutil.disk_usage(W).free;required=2*len(raw)+16*1024**2;assert free>=floor+required
  git('index-pack','--stdin',input=raw);git('cat-file','-e',q['new']+'^{commit}');git('merge-base','--is-ancestor',q['old'],q['new'])
  git('update-ref','--stdin',input=chr(10).join(['start']+['update '+n+' '+q['new']+' '+v for n,v in prior.items()]+['prepare','commit','']).encode())
  assert git('rev-parse','HEAD')==head and hashlib.sha256(index.read_bytes()).hexdigest()==ih and shutil.disk_usage(W).free>=floor
  rows.append(dict(repository=q['role'],path=str(W),execution='completed',target=q['new'],previous=prior,HEAD_unchanged=head,index_unchanged=True,source_checkout_changed=False,scientific_runtimes_changed=False,pack_sha256=q['pack_sha256'],pack_bytes=len(raw),disk_admission=dict(floor_bytes=floor,exact_bounded_new_objects_bytes=required,free_before=free,free_after=shutil.disk_usage(W).free),origin_ref_witness=q['origin_witness'],transport='Verified incremental Git object pack via jump; no DNS change or general fetch.'))
print(json.dumps(dict(rows=rows,child_before_root=True)))
'''.replace('PAYLOAD',repr(payload))
v=remote('stage9-Elder-bounded-Root-and-Bin-Git-sync','11',script,timeout=80);(T/'tl-stage9-Elder-bounded-Git-sync-20261205.json').write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v)[:5500])
