from pathlib import Path
import json,subprocess,hashlib
base=Path('/home/user/timelearner-refactor');repo=base/'source-theory-retirement-a1';parent='e3ddbc4fb370b6d49bd8240a1b0cc13095ef813b';prefix='Reports/StructTrain/TimeLearner/s02-directory-cleanup-20261105-elder';updates={};payloads={}
p=base/'readbacks/s02-unused-worktrees-cleanup-20261105-a1.json';raw=p.read_bytes();value=json.loads(raw)
for rec in value['records']:
 if rec['removed']:assert not Path(rec['path']).exists() and not rec['unique_working_files_removed'] and rec['backup_ref'].startswith('refs/archive/')
payloads['worktree-receipt.json']=raw
old=subprocess.check_output(['git','-C',str(repo),'show',parent+':'+prefix+'/receipt.json']);payloads['SHA256SUMS']=(hashlib.sha256(old).hexdigest()+'  receipt.json\n'+hashlib.sha256(raw).hexdigest()+'  worktree-receipt.json\n').encode()
def git(*args,data=None):return subprocess.check_output(['git','-C',str(repo),*args],input=data).decode().strip()
def tree(base_tree,changes):
 entries={}
 if base_tree:
  raw=subprocess.check_output(['git','-C',str(repo),'ls-tree','-z',base_tree])
  for item in raw.split(b'\0'):
   if not item:continue
   header,name=item.split(b'\t',1);mode,kind,sha=header.decode().split();entries[name.decode()]=(mode,kind,sha)
 groups={}
 for path,value in changes.items():
  head,sep,tail=path.partition('/')
  if sep:groups.setdefault(head,{})[tail]=value
  else:entries[head]=value
 for name,sub in groups.items():
  previous=entries.get(name);assert previous is None or previous[1]=='tree'
  entries[name]=('040000','tree',tree(previous[2] if previous else None,sub))
 content=b''.join((entries[n][0].lstrip('0')+' '+n).encode()+b'\0'+bytes.fromhex(entries[n][2]) for n in sorted(entries,key=lambda n:n+('/' if entries[n][1]=='tree' else '')))
 return git('hash-object','-w','-t','tree','--stdin',data=content)







for name,raw in payloads.items():updates[prefix+'/'+name]=('100644','blob',git('hash-object','-w','--stdin',data=raw))
t=tree(git('rev-parse',parent+'^{tree}'),updates);commit=git('-c','user.name=TimeLearner Agent','-c','user.email=timelearner@localhost','commit-tree',t,'-p',parent,data=b'Record obsolete server worktree retirement with retained Git refs elder\n');git('update-ref','refs/heads/codex/directory-cleanup-20261105-elder',commit,'0'*40)
print(json.dumps({'commit':commit,'parent':parent,'repository':str(repo),'removed_worktrees':sum(v['removed'] for v in value['records']),'origin_published':False}))
