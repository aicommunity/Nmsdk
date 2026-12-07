from pathlib import Path
import concurrent.futures, datetime, hashlib, json, os, subprocess
T=Path(os.environ['TEMP'])
HOSTS={'11':['/home/user/Nmsdk','/home/user/tl-agent/Nmsdk'],'17':['/home/user/tl-agent/Nmsdk'],'12':['/home/user/Nmsdk'],'4':['/home/user/Nmsdk']}
SCRIPT='''from pathlib import Path
import hashlib,json,os,shutil,subprocess
paths=PATHS
env={**os.environ,'GIT_OPTIONAL_LOCKS':'0','GIT_TERMINAL_PROMPT':'0'}
def git(p,*a):
 q=subprocess.run(['git','-C',p,*a],capture_output=True,text=True,timeout=12,env=env)
 if q.returncode:raise RuntimeError(q.stderr[-800:])
 return q.stdout.strip()
rows=[]
for p in paths:
 assert Path(git(p,'rev-parse','--show-toplevel')).resolve()==Path(p).resolve()
 i=Path(git(p,'rev-parse','--git-path','index'));i=i if i.is_absolute()else Path(p)/i
 rows.append(dict(path=p,common_dir=git(p,'rev-parse','--git-common-dir'),head=git(p,'rev-parse','HEAD'),index_sha256=hashlib.sha256(i.read_bytes()).hexdigest()if i.is_file()else None,refs=git(p,'for-each-ref','--format=%(refname) %(objectname)','refs/heads/develop','refs/heads/dendr_timelearner','refs/remotes/origin/develop','refs/remotes/origin/dendr_timelearner'),worktrees=git(p,'worktree','list','--porcelain'),disk_free=shutil.disk_usage(p).free))
active_git=[]
for p in Path('/proc').iterdir():
 if not p.name.isdigit():continue
 try:
  cmd=(p/'cmdline').read_bytes().split(bytes([0]))
  if cmd and Path(os.fsdecode(cmd[0])).name=='git':active_git.append(dict(pid=int(p.name),stat=(p/'stat').read_text()))
 except (OSError,ValueError):pass
print(json.dumps(dict(rows=rows,active_git=active_git,mutations=False)))
'''
def collect(item):
 ip,paths=item
 args=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','ServerAliveInterval=3','-o','ServerAliveCountMax=2']
 if ip!='12':args+=['-J','user@10.245.1.12']
 args+=['user@10.245.1.'+ip,'python3 -B -']
 p=subprocess.run(args,input=SCRIPT.replace('PATHS',repr(paths)),capture_output=True,text=True,encoding='utf8',timeout=40)
 if p.returncode:return dict(host=ip,access='failed',rc=p.returncode,error=p.stderr[-1200:])
 return dict(host=ip,access='ok',**json.loads(p.stdout))
with concurrent.futures.ThreadPoolExecutor(4)as pool:rows=list(pool.map(collect,HOSTS.items()))
result=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),kind='timelearner_root_primary_refs_readonly',hosts=rows)
out=T/'tl-final-primary-refs-readonly-20261205.json';out.write_text(json.dumps(result,indent=2),encoding='utf8')
for host in rows:
 print(json.dumps(dict(host=host['host'],access=host['access'],active_git_count=len(host.get('active_git',[])),repos=[dict(path=r['path'],refs=r['refs'],free_GiB=round(r['disk_free']/1024**3,3))for r in host.get('rows',[])])))
