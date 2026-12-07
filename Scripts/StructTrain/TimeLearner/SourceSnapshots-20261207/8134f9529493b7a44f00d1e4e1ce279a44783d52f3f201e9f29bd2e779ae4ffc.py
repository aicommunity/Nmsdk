from pathlib import Path
import base64,concurrent.futures,datetime,hashlib,json,os,subprocess
T=Path(os.environ['TEMP']);R='E:/Science-Repo/nmsdk-probe-budget-boundary'
OLD='ca40335068c16f7a8c0b3c161418cf6070b32b7f';NEW='41b70ea7855335e36bcf37cd266fdeeebc37c5ee'
def remote(ip,script):
 args=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=3','-o','ServerAliveCountMax=2']
 if ip!='12':args+=['-J','user@10.245.1.12']
 args+=['user@10.245.1.'+ip,'python3 -B -']
 p=subprocess.run(args,input=script,capture_output=True,text=True,encoding='utf8',timeout=65)
 if p.returncode:raise RuntimeError('host '+ip+': '+p.stderr[-1200:])
 return json.loads(p.stdout)
COMMON='''from pathlib import Path
import base64,hashlib,json,os,shutil,subprocess
q=PAYLOAD
env={**os.environ,'GIT_OPTIONAL_LOCKS':'0','GIT_TERMINAL_PROMPT':'0','GIT_NO_LAZY_FETCH':'1'}
def git(w,*a,input=None):
 p=subprocess.run(['git','-C',str(w),*a],input=input,capture_output=True,timeout=30,env=env)
 if p.returncode:raise RuntimeError(str(a)+':'+p.stderr.decode(errors='replace')[-1000:])
 return p.stdout.decode().strip()
rows=[]
for path in q['paths']:
 w=Path(path);assert Path(git(w,'rev-parse','--show-toplevel')).resolve()==w.resolve()
 head=git(w,'rev-parse','HEAD');index=Path(git(w,'rev-parse','--git-path','index'));index=index if index.is_absolute()else w/index
 ih=hashlib.sha256(index.read_bytes()).hexdigest()if index.is_file()else None
 refs=['refs/heads/'+n for n in ('develop','dendr_timelearner')]+['refs/remotes/origin/'+n for n in ('develop','dendr_timelearner')]
 prior={n:git(w,'rev-parse',n)for n in refs};assert set(prior.values())<={q['old'],q['new']},'unexpected_prior_ref'
 wt=git(w,'worktree','list','--porcelain');assert not any('branch '+x in wt.splitlines()for x in refs[:2]),'primary_branch_checked_out'
 free=shutil.disk_usage(w).free
 if 'pack'in q:
  raw=base64.b64decode(q['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==q['pack_sha256']
  assert free>=q['floor']+2*len(raw)+16*1024**2,'bounded_objects_disk_admission'
  git(w,'index-pack','--stdin',input=raw)
 else:
  assert free>=q['floor']+64*1024**2,'fetch_disk_admission'
  git(w,'fetch','--no-tags','--no-recurse-submodules','origin','refs/heads/develop:refs/remotes/origin/develop','refs/heads/dendr_timelearner:refs/remotes/origin/dendr_timelearner')
  assert {git(w,'rev-parse',n)for n in refs[2:]}=={q['new']},'origin_changed_since_acceptance'
 git(w,'cat-file','-e',q['new']+'^{commit}');git(w,'merge-base','--is-ancestor',q['old'],q['new'])
 current={n:git(w,'rev-parse',n)for n in refs};assert set(current.values())<={q['old'],q['new']}
 git(w,'update-ref','--stdin',input=chr(10).join(['start']+['update '+n+' '+q['new']+' '+v for n,v in current.items()]+['prepare','commit','']).encode())
 after={n:git(w,'rev-parse',n)for n in refs};assert set(after.values())=={q['new']}
 assert git(w,'rev-parse','HEAD')==head and (hashlib.sha256(index.read_bytes()).hexdigest()if index.is_file()else None)==ih,'checkout_or_index_changed'
 assert shutil.disk_usage(w).free>=q['floor']
 rows.append(dict(path=str(w),execution='completed',previous=prior,after=after,head_unchanged=head,index_unchanged=True,source_checkout_changed=False,scientific_runtimes_changed=False,free_before=free,free_after=shutil.disk_usage(w).free,floor=q['floor'],transport='bounded_git_pack'if'pack'in q else'git_fetch',pack_bytes=len(raw)if'pack'in q else None,pack_sha256=q.get('pack_sha256'),origin_witness=q.get('origin_witness')))
print(json.dumps(dict(rows=rows,children_changed=False)))
'''
def sync_one(ip):
 paths={'17':['/home/user/tl-agent/Nmsdk'],'12':['/home/user/Nmsdk'],'4':['/home/user/Nmsdk']}[ip]
 floor={'17':8,'12':32,'4':24}[ip]*1024**3
 q=dict(paths=paths,floor=floor,old=OLD,new=NEW)
 try:r=dict(host=ip,access='ok',**remote(ip,COMMON.replace('PAYLOAD',repr(q))))
 except Exception as e:r=dict(host=ip,access='failed',error=repr(e))
 (T/('tl-final-primary-ref-sync-'+ip+'-20261205-r3.json')).write_text(json.dumps(r,indent=2),encoding='utf8')
 return r
with concurrent.futures.ThreadPoolExecutor(3)as pool:rows=list(pool.map(sync_one,['17','12','4']))
assert all(x['access']=='ok'for x in rows),rows
witness=next(x for x in rows if x['host']=='12')['rows'][0]['after']
raw=subprocess.check_output(['git','-C',R,'pack-objects','--revs','--stdout'],input=(NEW+'\n^'+OLD+'\n').encode());assert len(raw)<8*1024**2
q=dict(paths=['/home/user/Nmsdk','/home/user/tl-agent/Nmsdk'],floor=int(1.5*1024**3),old=OLD,new=NEW,pack=base64.b64encode(raw).decode(),pack_sha256=hashlib.sha256(raw).hexdigest(),origin_witness=witness)
elder=dict(host='11',access='ok',**remote('11',COMMON.replace('PAYLOAD',repr(q))))
rows.append(elder)
report=dict(kind='timelearner_root_final_science_primary_ref_sync',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),root=NEW,prior=OLD,hosts=rows,root_only=True,submodules_changed=False,Windows8_14_not_touched=True,scientific_jobs_restarted=False,goal_active=True)
out=T/'tl-final-scientific-Linux-primary-refs-20261205-r3.json';out.write_text(json.dumps(report,indent=2),encoding='utf8')
print(json.dumps(dict(root=NEW,repositories=sum(len(x['rows'])for x in rows),all_synchronized=True,bounded_Elder_pack_bytes=len(raw),HEAD_and_indexes_unchanged=True,output=str(out))))
