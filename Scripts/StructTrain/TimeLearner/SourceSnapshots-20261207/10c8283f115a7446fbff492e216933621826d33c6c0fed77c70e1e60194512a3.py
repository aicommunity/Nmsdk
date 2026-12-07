from pathlib import Path
import os,json,subprocess,hashlib,shutil,concurrent.futures
repos=[{'path': '/home/user/Nmsdk', 'role': '', 'expected': 'd731b0eadcf7701db59cb32f7649bcafe8fa30d2'}, {'path': '/home/user/Nmsdk/Bin', 'role': 'Bin', 'expected': '20c044f86286f101f344d3c42b78b6558f105508'}, {'path': '/home/user/Nmsdk/Libraries/Nmsdk-PulseLib', 'role': 'Libraries/Nmsdk-PulseLib', 'expected': '025652b1fbe94094edd2a44328c46ed02aeac9b9'}, {'path': '/home/user/Nmsdk/Rdk', 'role': 'Rdk', 'expected': '33e9b664306b49ad93d2fd7886c249f1026407fa'}, {'path': '/home/user/tl-agent/Nmsdk', 'role': '', 'expected': 'd731b0eadcf7701db59cb32f7649bcafe8fa30d2'}, {'path': '/home/user/tl-agent/Nmsdk/Bin', 'role': 'Bin', 'expected': '20c044f86286f101f344d3c42b78b6558f105508'}, {'path': '/home/user/tl-agent/Nmsdk/Libraries/Nmsdk-PulseLib', 'role': 'Libraries/Nmsdk-PulseLib', 'expected': '025652b1fbe94094edd2a44328c46ed02aeac9b9'}, {'path': '/home/user/tl-agent/Nmsdk/Rdk', 'role': 'Rdk', 'expected': '33e9b664306b49ad93d2fd7886c249f1026407fa'}];floor=1610612736;env={**os.environ,'GIT_OPTIONAL_LOCKS':'0','GIT_TERMINAL_PROMPT':'0'}
def execute(rec):
 W=Path(rec['path'])
 def git(*args,input=None):
  p=subprocess.run(['git','-C',str(W),*args],input=input,capture_output=True,text=True,timeout=22,env=env)
  if p.returncode:raise RuntimeError('git '+str(args)+': '+p.stderr[-1200:])
  return p.stdout.strip()
 r=dict(path=str(W),role=rec['role'],expected=rec['expected'])
 try:
  assert Path(git('rev-parse','--show-toplevel')).resolve()==W.resolve()
  head=git('rev-parse','HEAD');index=Path(git('rev-parse','--git-path','index'));index=index if index.is_absolute()else W/index;index_hash=hashlib.sha256(index.read_bytes()).hexdigest()if index.is_file()else None
  tree=git('worktree','list','--porcelain');forbidden={'refs/heads/develop','refs/heads/dendr_timelearner'}
  assert not any(line.startswith('branch ')and line[7:]in forbidden for line in tree.splitlines()),'branch_checked_out_preserve_source'
  assert shutil.disk_usage(W).free>=floor+64*1024**2,'git_sync_disk_headroom'
  r['fetch']=git('fetch','--no-tags','--no-recurse-submodules','origin','refs/heads/develop:refs/remotes/origin/develop','refs/heads/dendr_timelearner:refs/remotes/origin/dendr_timelearner')
  remote={name:git('rev-parse','refs/remotes/origin/'+name)for name in ['develop','dendr_timelearner']};assert all(v==rec['expected']for v in remote.values()),'remote_changed_since_review'
  previous={name:git('rev-parse','refs/heads/'+name)for name in ['develop','dendr_timelearner']}
  for v in previous.values():git('merge-base','--is-ancestor',v,rec['expected'])
  commands=['start']+['update refs/heads/'+name+' '+rec['expected']+' '+v for name,v in previous.items()]+['prepare','commit',''];git('update-ref','--stdin',input=chr(10).join(commands))
  assert git('rev-parse','HEAD')==head and (hashlib.sha256(index.read_bytes()).hexdigest()if index.is_file()else None)==index_hash,'HEAD_or_index_changed'
  assert shutil.disk_usage(W).free>=floor,'disk_floor_crossed'
  r.update(execution='completed',previous_local=previous,local={name:git('rev-parse','refs/heads/'+name)for name in previous},remote_tracking=remote,HEAD_unchanged=head,index_unchanged=True,source_checkout_changed=False)
 except BaseException as e:r.update(execution='refused_or_failed',error=repr(e))
 return r
unique={}
for rec in repos:
 W=Path(rec['path']);p=subprocess.run(['git','-C',str(W),'rev-parse','--git-common-dir'],capture_output=True,text=True,timeout=10,env=env);assert p.returncode==0
 G=Path(p.stdout.strip());G=G if G.is_absolute()else W/G;unique.setdefault(str(G.resolve()),rec)
with concurrent.futures.ThreadPoolExecutor(2)as ex:rows=list(ex.map(execute,unique.values()))
print(json.dumps(dict(rows=rows,declared_paths=len(repos),unique_git_databases=len(unique),checkouts_changed=False,scientific_runtimes_changed=False)))
