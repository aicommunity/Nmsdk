from pathlib import Path
import subprocess,json,os,time,datetime
base=Path('E:/Science-Repo');out=Path(os.environ['TEMP'])/'nmsdk-directory-cleanup-20261105-second-pass';out.mkdir(exist_ok=True)
anchors={'root':base/'nmsdk-capacitance-acceptance','PulseLib':base/'pulselib-capacitance-acceptance','Bin':base/'bin-migration-acceptance','Rdk':base/'rdk-lifecycle-acceptance'}
keep={str((base/n).resolve()).lower() for n in ['nmsdk-git','nmsdk-capacitance-acceptance','nmsdk-storage-recipes','nmsdk-timelearner-integrated-controller','nmsdk-integrated-sdk-gate','pulselib-lifecycle-shared','pulselib-capacitance-acceptance','bin-migration-acceptance','rdk-lifecycle-acceptance']}
def git(p,*args):
 v=subprocess.run(['git','-C',str(p),*args],capture_output=True,timeout=90)
 if v.returncode:raise RuntimeError(v.stderr.decode(errors='replace')[:500])
 return v.stdout
heads={k:git(p,'rev-parse','HEAD').decode().strip() for k,p in anchors.items()}
repos=[]
for p in sorted(base.iterdir()):
 if p.is_dir() and (p.name.startswith(('nmsdk-','pulselib-','bin-','rdk-')) or p.name in ['nmsdk-git','nmsdk.old']) and (p/'.git').exists():repos.append(p)
rows=[]
repos += [p for folder in ['_merge-integration-20261017','_timelearner_worktrees'] for p in (base/folder).iterdir() if p.is_dir() and (p/'.git').exists()]
for p in repos:
 row={'path':str(p),'decision':'keep','reason':None}
 try:
  top=Path(git(p,'rev-parse','--show-toplevel').decode().strip()).resolve();common=Path(git(p,'rev-parse','--path-format=absolute','--git-common-dir').decode().strip());gitdir=Path(git(p,'rev-parse','--absolute-git-dir').decode().strip());sha=git(p,'rev-parse','HEAD').decode().strip();row.update(head=sha,top_level=str(top),common_git_dir=str(common),git_dir=str(gitdir))
  if top!=p.resolve():row['reason']='worktree_alias_mismatch'
  elif (p/'.git').is_dir():row['reason']='main_repository_and_shared_object_store'
  elif str(p.resolve()).lower() in keep:row['reason']='current_plan_working_or_transport_repository'
  else:
   listing=git(p,'worktree','list','--porcelain').decode();block=next((x for x in listing.split('\n\n') if x.splitlines() and Path(x.splitlines()[0].removeprefix('worktree ')).resolve()==p.resolve()),'')
   if not block:row['reason']='not_registered'
   elif any(x.startswith('locked') for x in block.splitlines()):row['reason']='locked'
   elif any((gitdir/n).exists() for n in ['MERGE_HEAD','rebase-merge','rebase-apply','CHERRY_PICK_HEAD','BISECT_LOG','sequencer']):row['reason']='unfinished_git_operation'
   else:
    status=git(p,'status','--porcelain','--untracked-files=all','--ignore-submodules=none').decode();row['status']=status
    if status.strip():row['reason']='local_changes_or_untracked_files'
    else:
     ignored=[n.decode() for n in git(p,'ls-files','--others','--ignored','--exclude-standard','-z').split(b'\0') if n]
     noncache=[n for n in ignored if not ('__pycache__' in Path(n).parts and n.endswith(('.pyc','.pyo'))) and '.pytest_cache' not in Path(n).parts]
     row['ignored_count']=len(ignored);row['non_disposable_ignored_examples']=noncache[:15]
     if noncache:row['reason']='ignored_files_need_content_review'
     else:
      kind='PulseLib' if p.name.startswith('pulselib-') else 'Bin' if p.name.startswith('bin-') else 'Rdk' if p.name.startswith('rdk-') else 'root';anchor=anchors[kind]
      v=subprocess.run(['git','-C',str(anchor),'merge-base','--is-ancestor',sha,heads[kind]],capture_output=True,timeout=90);row.update(repository_kind=kind,accepted_anchor=str(anchor),accepted_develop=heads[kind])
      if v.returncode:row['reason']='not_proven_merged_into_accepted_develop'
      else:
       row['decision']='remove_candidate';row['reason']='clean_leaf_worktree_merged_into_accepted_develop'
       files=0;size=0;symlinks=[]
       for root,dirs,names in os.walk(p,followlinks=False):
        dirs[:]=[n for n in dirs if not (Path(root)/n).is_symlink()]
        for name in names:
         f=Path(root)/name
         if f.is_symlink():symlinks.append(str(f.relative_to(p)));continue
         files+=1;size+=f.stat().st_size
       row.update(files=files,logical_bytes=size,symlinks=symlinks)
 except BaseException as e:row['reason']='inspection_failed';row['error']=str(e)
 rows.append(row)
 print(json.dumps({k:row.get(k) for k in ['path','decision','reason','logical_bytes']},ensure_ascii=False),flush=True)
(out/'inventory.json').write_bytes((json.dumps({'observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'anchors':heads,'rows':rows},indent=2,ensure_ascii=False)+'\n').encode())
print('SUMMARY',json.dumps({'directories':len(rows),'candidates':sum(v['decision']=='remove_candidate' for v in rows),'candidate_logical_bytes':sum(v.get('logical_bytes',0) for v in rows if v['decision']=='remove_candidate'),'inventory':str(out/'inventory.json')}),flush=True)

