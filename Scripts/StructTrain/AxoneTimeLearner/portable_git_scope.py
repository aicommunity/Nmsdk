"""Preserve an original sparse checkout in a private independent Git store."""
import hashlib
from pathlib import Path
import shutil
import subprocess


def shallow_boundary(raw,expected):
    """Keep exact Git text bytes while accepting the producer's LF or CRLF."""
    if type(raw) is not bytes or raw not in ((expected+'\n').encode('ascii'),(expected+'\r\n').encode('ascii')):
        raise ValueError('portable_shallow_boundary')
    return dict(head=expected,line_ending='CRLF' if raw.endswith(b'\r\n') else 'LF',
        raw_record=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))


def record(path):
    path=Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def restore_sparse_scope(source,target,backup,*,git_program):
    source,target,backup=map(lambda path:Path(path).resolve(),(source,target,backup))
    assert source!=target and not source.is_relative_to(target) and not target.is_relative_to(source)
    assert (target/'.git').is_dir() and not (target/'.git').is_symlink() and not (target/'.git').is_junction()
    assert not backup.exists()

    def run(repo,*args):
        return subprocess.check_output([str(git_program),'--no-optional-locks','-c','gc.auto=0','-c','maintenance.auto=false',
            '-C',str(repo),'--work-tree='+str(repo),*args],creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))

    def effective(repo,key):
        result=subprocess.run([str(git_program),'-C',str(repo),'--work-tree='+str(repo),'config','--get',key],
            capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        assert result.returncode in (0,1)
        value=result.stdout.decode().strip() if result.returncode==0 else 'false'
        assert value in ('true','false')
        return value

    def git_path(repo,name):
        path=Path(run(repo,'rev-parse','--git-path',name).decode().strip())
        return (path if path.is_absolute() else repo/path).resolve(strict=True)

    assert Path(run(source,'rev-parse','--show-toplevel').decode().strip()).resolve()==source
    assert Path(run(target,'rev-parse','--show-toplevel').decode().strip()).resolve()==target
    head=run(source,'rev-parse','HEAD');assert run(target,'rev-parse','HEAD')==head
    assert not run(source,'status','--porcelain','--untracked-files=no'), 'dirty_original_scope'
    settings={key:effective(source,key) for key in ('core.sparseCheckout','core.sparseCheckoutCone','index.sparse','extensions.worktreeConfig')}
    assert settings['core.sparseCheckout']=='true' and settings['core.sparseCheckoutCone']=='true'
    assert settings['extensions.worktreeConfig']=='true'
    source_index=git_path(source,'index');source_patterns=git_path(source,'info/sparse-checkout')
    assert 0<source_index.stat().st_size<=16*1024**2 and 0<source_patterns.stat().st_size<=1024**2
    flags=run(source,'ls-files','-v','-z');assert 0<len(flags)<=16*1024**2
    source_records=dict(index=record(source_index),patterns=record(source_patterns),flags_sha256=hashlib.sha256(flags).hexdigest())
    originals={}
    for name in ('config','config.worktree','index','info/sparse-checkout'):
        path=target/'.git'/name
        assert not path.is_symlink() and not path.is_junction()
        if path.exists():
            assert path.is_file() and path.stat().st_size<=16*1024**2
            originals[name]=dict(path=str(path),**record(path))
        else:originals[name]=None
    backup.mkdir(parents=True,exist_ok=False)
    for name,row in originals.items():
        if row is None:continue
        path=backup/name;path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(row['path'],path)
        assert record(path)=={key:row[key] for key in ('bytes','sha256')}
    run(target,'config','--local','extensions.worktreeConfig','true')
    for key in ('core.sparseCheckout','core.sparseCheckoutCone','index.sparse'):
        run(target,'config','--worktree',key,settings[key])
    patterns=target/'.git/info/sparse-checkout';patterns.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(source_patterns,patterns);shutil.copyfile(source_index,target/'.git/index')
    assert not run(target,'status','--porcelain','--untracked-files=no'), 'restored_scope_not_clean'
    assert run(target,'ls-files','-v','-z')==flags, 'restored_scope_flags_differ'
    assert run(source,'rev-parse','HEAD')==head and not run(source,'status','--porcelain','--untracked-files=no')
    assert record(source_index)==source_records['index'] and record(source_patterns)==source_records['patterns']
    return dict(kind='axone_original_sparse_scope_restored',source=str(source),target=str(target),head=head.decode().strip(),
        settings=settings,source_records=source_records,previous_target_metadata=originals,backup=str(backup),
        exact_source_index_flags_verified=True,working_files_written=False,source_working_files_written=False,
        target_index_after=record(target/'.git/index'))
