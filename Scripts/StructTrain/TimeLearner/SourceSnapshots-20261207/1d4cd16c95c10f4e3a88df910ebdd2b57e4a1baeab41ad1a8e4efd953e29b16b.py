from pathlib import Path
import os,sys,json,hashlib,subprocess,base64
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
old='adf4fa7a9f14d59b1a223b45dab825690ece449f';new='f95a0daef25a2622c18a01e1f08d21bbfc8a0ef8'
proof=json.loads((T/'tl-f95a-linux-primary-refs-20261205.json').read_bytes());assert proof['12']['rows'][0]['remote_tracking']==dict(develop=new,dendr_timelearner=new)
raw=subprocess.check_output(['git','-C',str(R),'pack-objects','--revs','--stdout'],input=(new+'\n^'+old+'\n').encode());assert len(raw)<8*1024**2
payload=dict(old=old,new=new,pack=base64.b64encode(raw).decode(),pack_sha256=hashlib.sha256(raw).hexdigest(),pack_bytes=len(raw),origin_witness=proof['12']['rows'][0]['remote_tracking'])
script='''from pathlib import Path
import os,json,hashlib,base64,subprocess,shutil
q=PAYLOAD
raw=base64.b64decode(q['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==q['pack_sha256'] and len(raw)==q['pack_bytes']
rows=[];env={**os.environ,'GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0','GIT_NO_LAZY_FETCH':'1'}
for name in ('/home/user/Nmsdk','/home/user/tl-agent/Nmsdk'):
 W=Path(name)
 def git(*args,input=None):
  p=subprocess.run(['git','-C',str(W),*args],input=input,capture_output=True,timeout=45,env=env)
  if p.returncode:raise ValueError(str(args)+':'+p.stderr.decode(errors='replace')[-1000:])
  return p.stdout.decode().strip()
 assert Path(git('rev-parse','--show-toplevel')).resolve()==W
 head=git('rev-parse','HEAD');index=Path(git('rev-parse','--git-path','index'));index=index if index.is_absolute()else W/index;ih=hashlib.sha256(index.read_bytes()).hexdigest()
 refs=['refs/heads/'+n for n in ('develop','dendr_timelearner')]+['refs/remotes/origin/'+n for n in ('develop','dendr_timelearner')]
 previous={n:git('rev-parse',n)for n in refs};assert all(v==q['old']for v in previous.values())
 wt=git('worktree','list','--porcelain');assert not any('branch '+x in wt.splitlines()for x in refs[:2])
 floor=int(1.5*1024**3);free=shutil.disk_usage(W).free;required=2*len(raw)+16*1024**2;assert free>=floor+required
 result=git('index-pack','--stdin',input=raw);git('cat-file','-e',q['new']+'^{commit}');git('merge-base','--is-ancestor',q['old'],q['new'])
 assert git('ls-tree',q['new'],'Bin','Libraries/Nmsdk-PulseLib','Rdk').count('160000')==3
 git('update-ref','--stdin',input=(chr(10).join(['start']+['update '+n+' '+q['new']+' '+v for n,v in previous.items()]+['prepare','commit',''])).encode())
 assert git('rev-parse','HEAD')==head and hashlib.sha256(index.read_bytes()).hexdigest()==ih and shutil.disk_usage(W).free>=floor
 rows.append(dict(path=name,execution='completed',previous=previous,target=q['new'],HEAD_unchanged=head,index_unchanged=True,source_checkout_changed=False,scientific_runtimes_changed=False,pack_sha256=q['pack_sha256'],pack_bytes=len(raw),disk_admission=dict(floor_bytes=floor,exact_bounded_new_objects_bytes=required,free_before=free,free_after=shutil.disk_usage(W).free),origin_ref_witness=q['origin_witness'],transport='Verified incremental Git object pack via jump; no DNS change or general fetch.'))
print(json.dumps(dict(rows=rows)))
'''.replace('PAYLOAD',repr(payload))
v=remote('f95a-Elder-bounded-incremental-Root-Git-sync','11',script,timeout=75);(T/'tl-f95a-Elder-bounded-Git-sync-20261205.json').write_text(json.dumps(v,indent=2),'utf8');print(json.dumps(v))

