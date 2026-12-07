from pathlib import Path
import os,json,subprocess,stat,hashlib
out=Path(os.environ['TEMP'])/'nmsdk-directory-cleanup-20261105-superseded';v=json.loads((out/'inventory.json').read_text());plans=[];skipped=[]
def git(p,*args):return subprocess.check_output(['git','-C',str(p),*args],stderr=subprocess.PIPE,timeout=90)
for row in v['rows']:
 if row['decision']!='remove_candidate' or row['reason']!='clean_leaf_worktree_merged_into_accepted_develop' or row.get('error'):continue
 p=Path(row['path']);files=[];reparse=[]
 for root,dirs,names in os.walk(p,followlinks=False):
  for name in dirs+names:
   f=Path(root)/name
   if getattr(f.lstat(),'st_file_attributes',0)&0x400:reparse.append(str(f.relative_to(p)))
  dirs[:]=[n for n in dirs if not getattr((Path(root)/n).lstat(),'st_file_attributes',0)&0x400]
  files.extend((Path(root)/n).relative_to(p).as_posix() for n in names if n!='.git')
 if reparse:skipped.append({'path':str(p),'reason':'nested_reparse_points','examples':reparse[:8]});continue
 entries={};modules=[]
 for item in git(p,'ls-tree','-r','-z','HEAD').split(b'\0'):
  if not item:continue
  header,name=item.split(b'\t',1);mode,kind,oid=header.split()
  if kind==b'blob':entries[name.decode()]=oid.decode()
  elif kind==b'commit':modules.append(name.decode())
 if any((p/name).is_dir() and any((p/name).iterdir()) for name in modules):skipped.append({'path':str(p),'reason':'materialized_submodule_contents'});continue
 known=[];unexpected=[]
 for name in files:
  if name in entries:known.append(name)
  elif not ('__pycache__' in Path(name).parts and name.endswith(('.pyc','.pyo'))) and '.pytest_cache' not in Path(name).parts:unexpected.append(name)
 if unexpected:skipped.append({'path':str(p),'reason':'unclassified_materialized_files','examples':unexpected[:8]});continue
 mismatch=[];needs_filter=[]
 for name in known:
  f=p/name;size=f.stat().st_size;digest=hashlib.sha1(b'blob '+str(size).encode()+b'\0')
  with f.open('rb') as stream:
   for block in iter(lambda:stream.read(1024**2),b''):digest.update(block)
  if digest.hexdigest()!=entries[name]:needs_filter.append(name)
 for i in range(0,len(needs_filter),100):
  group=needs_filter[i:i+100];hashes=git(p,'hash-object','--',*group).decode().splitlines();assert len(hashes)==len(group)
  mismatch.extend(name for name,oid in zip(group,hashes) if oid!=entries[name])
 if mismatch:skipped.append({'path':str(p),'reason':'materialized_files_differ_from_HEAD','examples':mismatch[:8]});continue
 row['materialized_git_blobs_verified']=len(known);row['recursive_reparse_points_present']=False;plans.append(row);print('READY',p.name,len(known),row['logical_bytes'],flush=True)
result={'candidates':plans,'additional_kept':skipped,'branch_or_commit_deletion_planned':False,'recursive_force_deletion_planned':False,'logical_bytes':sum(x['logical_bytes'] for x in plans)};(out/'removal-plan.json').write_bytes((json.dumps(result,indent=2,ensure_ascii=False)+'\n').encode());print('SUMMARY',len(plans),result['logical_bytes'],len(skipped),flush=True)

