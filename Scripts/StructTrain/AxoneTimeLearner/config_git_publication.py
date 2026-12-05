"""Append small declared execution configs without touching a checkout or index."""
import os,subprocess
from pathlib import Path,PurePosixPath

def publish(git,repo,parent,branch,files,index_path,message):
    repo=Path(repo);index_path=Path(index_path)
    if index_path.exists()or not branch.startswith('refs/heads/work/axone_timelearner/')or not files:raise ValueError('fresh_private_configuration_publication_required')
    allowed='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/execution/'
    for name,raw in files.items():
        path=PurePosixPath(name)
        if not name.startswith(allowed)or path.is_absolute()or any(x in('..','.')for x in name.split('/'))or '\\'in name or not name.endswith('.json')or not 0<len(raw)<=1024**2:raise ValueError('configuration_publication_scope')
    env=dict(os.environ,GIT_INDEX_FILE=str(index_path),GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never')
    def run(*args,raw=None,check=True):
        value=subprocess.run([str(git),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,creationflags=0x08000000)
        if check and value.returncode:raise RuntimeError(value.stderr.decode(errors='replace'))
        return value
    head=run('rev-parse','HEAD').stdout
    real_env=dict(env);real_env.pop('GIT_INDEX_FILE')
    tracked=subprocess.check_output([str(git),'-C',str(repo),'ls-files','--stage'],env=real_env,creationflags=0x08000000)
    current=run('rev-parse','--verify',branch,check=False)
    if run('symbolic-ref','-q','HEAD',check=False).stdout.decode().strip()==branch:raise ValueError('publication_branch_must_not_be_checked_out')
    old=current.stdout.decode().strip()if current.returncode==0 else'0'*40
    if old!='0'*40 and old!=parent:raise ValueError('configuration_branch_parent_changed')
    env['GIT_AUTHOR_NAME']=env['GIT_COMMITTER_NAME']=run('show','-s','--format=%an',parent).stdout.decode().strip()
    env['GIT_AUTHOR_EMAIL']=env['GIT_COMMITTER_EMAIL']=run('show','-s','--format=%ae',parent).stdout.decode().strip()
    run('read-tree',parent)
    for name,raw in sorted(files.items()):
        if run('cat-file','-e',parent+':'+name,check=False).returncode==0:raise ValueError('configuration_path_already_published')
        blob=run('hash-object','-w','--stdin',raw=raw).stdout.decode().strip();run('update-index','--add','--cacheinfo','100644,'+blob+','+name)
    tree=run('write-tree').stdout.decode().strip();commit=run('commit-tree',tree,'-p',parent,raw=(message+'\n').encode()).stdout.decode().strip()
    for name,raw in files.items():
        if run('show',commit+':'+name).stdout!=raw:raise RuntimeError('published_configuration_bytes_changed')
    run('update-ref','--create-reflog',branch,commit,old)
    # Inspect the real index separately: GIT_INDEX_FILE belongs only to this job.
    actual=subprocess.check_output([str(git),'-C',str(repo),'ls-files','--stage'],env=real_env,creationflags=0x08000000)
    if run('rev-parse','HEAD').stdout!=head or actual!=tracked:raise RuntimeError('checkout_or_index_changed_during_publication')
    return dict(bin_commit=commit,parent_commit=parent,branch=branch,files_published=len(files),checkout_head_unchanged=True,
        real_index_sha256=__import__('hashlib').sha256(actual).hexdigest())
