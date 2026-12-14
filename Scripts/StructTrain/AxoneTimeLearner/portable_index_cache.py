"""Refresh only stat caches of a freshly staged private Git tree."""
import hashlib
from pathlib import Path, PurePosixPath
import re
import subprocess


def need(condition,reason):
    if not condition:raise ValueError('portable_index_cache_'+reason)


def refresh(root,closure,before,*,git_program,inventory,progress=None):
    """Working bytes, HEADs, sparse flags and all metadata except indexes stay exact.

    The caller must first create and verify a NEW private SDK. This function
    never materializes a checkout, fetches objects, edits config or writes a
    source file. Transported index stat fields refer to the source machine;
    a deliberate refresh happens before freezing the destination namespace.
    """
    root=Path(root).resolve(strict=True)
    need(type(closure) is dict and closure and 'root' in closure,'closure')
    allowed=set();repositories=[]
    for name,state in closure.items():
        parts=PurePosixPath(name).parts
        need(name=='root' or (parts and not PurePosixPath(name).is_absolute() and
            all(p not in ('.','..','.git') for p in parts) and '\\' not in name and ':' not in name),'repository_path')
        need(re.fullmatch('[0-9a-f]{40}',state['head']) is not None and not state['status'] and
            state.get('recorded_gitlink',state['head'])==state['head'],'head')
        repo=root if name=='root' else root/name;meta=repo/'.git'
        need(meta.is_dir() and not meta.is_symlink() and not meta.is_junction(),'private_git_directory')
        index=('.git/index' if name=='root' else name+'/.git/index')
        need(index in before,'original_index_missing');allowed.add(index)
        repositories.append((name,state,repo,index))
    records=[]
    for name,state,repo,index in repositories:
        def run(*args):
            return subprocess.check_output([str(git_program),'--no-optional-locks','-c','gc.auto=0',
                '-c','maintenance.auto=false','-c','core.fsmonitor=false','-c','core.splitIndex=false',
                '-C',str(repo),'--work-tree='+str(repo),*args],creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        need(Path(run('rev-parse','--show-toplevel').decode().strip()).resolve()==repo.resolve(),'worktree_alias')
        need(run('rev-parse','HEAD').decode().strip()==state['head'],'head_before')
        flags=run('ls-files','-v','-z')
        if progress:progress(dict(stage='index-cache',repository=name))
        run('update-index','--refresh')
        need(run('rev-parse','HEAD').decode().strip()==state['head'],'head_after')
        need(run('ls-files','-v','-z')==flags,'sparse_flags_changed')
        need(not run('status','--porcelain','--untracked-files=no'),'dirty_after_refresh')
        records.append(dict(repository=name,head=state['head'],index=index,
            flags_sha256=hashlib.sha256(flags).hexdigest(),working_files_written=False))
    after=inventory(root)
    need(set(after)==set(before),'namespace_changed')
    changes={name:dict(before=before[name],after=after[name]) for name in before if before[name]!=after[name]}
    need(set(changes)<=allowed,'non_index_bytes_changed')
    return dict(kind='axone_private_git_stat_cache_refresh',repositories=records,changed_indexes=changes,
        only_private_index_bytes_changed=True,working_files_written=False,published_history_rewritten=False),after
