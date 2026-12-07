from pathlib import Path
import os,json,subprocess,hashlib
out=Path(os.environ['TEMP'])/'nmsdk-directory-cleanup-20261105';v=json.loads((out/'inventory.json').read_text());rows=[];kept=[]
anchors={'Bin':Path('E:/Science-Repo/bin-migration-acceptance'),'PulseLib':Path('E:/Science-Repo/pulselib-capacitance-acceptance')}
for row in v['rows']:
 if row['reason']!='worktree_alias_mismatch':continue
 p=Path(row['path']);cmd=['git','--git-dir',row['git_dir'],'--work-tree',str(p)]
 def git(*a):return subprocess.check_output(cmd+list(a),cwd=p,stderr=subprocess.PIPE,timeout=90)
 kind='Bin' if p.name.startswith('bin-') else 'PulseLib';anchor=anchors[kind];target=subprocess.check_output(['git','-C',str(anchor),'rev-parse','HEAD'],text=True).strip()
 if subprocess.run(['git','-C',str(anchor),'merge-base','--is-ancestor',row['head'],target],capture_output=True).returncode:kept.append({'path':str(p),'reason':'not_merged'});continue
 if git('status','--porcelain','--untracked-files=all','--ignore-submodules=none').strip():kept.append({'path':str(p),'reason':'actual_local_changes'});continue
 ignored=[n.decode() for n in git('ls-files','--others','--ignored','--exclude-standard','-z').split(b'\0') if n]
 if any('__pycache__' not in Path(n).parts or not n.endswith('.pyc') for n in ignored):kept.append({'path':str(p),'reason':'noncache_ignored'});continue
 blobs={};files=[];size=0;needs_filter=[]
 for entry in git('ls-tree','-r','-z','HEAD').split(b'\0'):
  if entry:
   meta,name=entry.split(b'\t',1);mode,kind_,oid=meta.split()
   if kind_==b'blob':blobs[name.decode()]=oid.decode()
 for directory,dirs,names in os.walk(p,followlinks=False):
  for name in dirs+names:assert not getattr((Path(directory)/name).lstat(),'st_file_attributes',0)&0x400
  for name in names:
   f=Path(directory)/name;size+=f.stat().st_size
   if name=='.git':continue
   rel=f.relative_to(p).as_posix()
   if rel in ignored:continue
   assert rel in blobs,rel
   raw=f.read_bytes();oid=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
   if oid!=blobs[rel]:needs_filter.append(rel)
   files.append(rel)
 for i in range(0,len(needs_filter),100):
  group=needs_filter[i:i+100];values=git('hash-object','--',*group).decode().splitlines();assert len(values)==len(group)
  assert all(oid==blobs[name] for name,oid in zip(group,values))
 gd=Path(row['git_dir']);assert not any((gd/n).exists() for n in ['locked','MERGE_HEAD','rebase-merge','rebase-apply','CHERRY_PICK_HEAD','BISECT_LOG','sequencer'])
 assert not any((gd/n).exists() and any(f.is_file() for f in (gd/n).rglob('*')) for n in ['modules','refs'])
 # Change only this obsolete linked worktree's path setting, not common config.
 subprocess.run(['git','--git-dir',str(gd),'config','--worktree','core.worktree',str(p)],check=True)
 assert subprocess.check_output(['git','-C',str(p),'rev-parse','--show-toplevel'],text=True).strip().replace('/','\\').lower()==str(p).lower()
 row.update(reason='clean_leaf_worktree_merged_into_accepted_develop',decision='remove_candidate',accepted_anchor=str(anchor),accepted_develop=target,logical_bytes=size,materialized_git_blobs_verified=len(files),worktree_metadata_core_worktree_repaired=True)
 rows.append(row);print('READY_ALIAS',p.name,size,flush=True)
(out/'alias-removal-plan.json').write_bytes((json.dumps({'candidates':rows,'kept':kept},indent=2)+'\n').encode());print('ALIAS_SUMMARY',len(rows),len(kept),flush=True)
