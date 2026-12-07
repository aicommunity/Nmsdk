from pathlib import Path
import sys,os,json,subprocess
base=Path('/home/user/timelearner-refactor');source=base/'source-measured-boundary-sdk-a1';old=base/'source-fast-n1-current-sdk-a1';transfer=base/'git-transfers/measured-boundary-sdk-a1'
env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',PYTHONDONTWRITEBYTECODE='1')
def git(path,*args,input=None):return subprocess.check_output(['git','-c','submodule.recurse=false','-C',str(path),*args],input=input,stderr=subprocess.PIPE,env=env,timeout=180)
rootsha=git(source,'rev-parse','HEAD').decode().strip();assert rootsha.startswith('862837e8e')
records=[]
def linked_objects(donor,destination):
    # These immutable object files are retained independently by hard links;
    # no upload-pack traversal of intentionally absent promisor history.
    objects=Path(git(donor,'rev-parse','--absolute-git-dir').decode().strip())/'objects';target=destination/'.git/objects'
    seen=set()
    def copy_store(store):
        store=store.resolve(strict=True);assert str(store).startswith(('/home/user/timelearner-refactor/','/home/user/.cache/nmsdk/'))
        if store in seen:return
        seen.add(store)
        alternate=store/'info/alternates'
        if alternate.is_file():
            for row in alternate.read_text().splitlines():
                p=Path(row);copy_store(p if p.is_absolute() else store/p)
        for path in store.rglob('*'):
            if not path.is_file() or path.is_symlink():continue
            relative=path.relative_to(store)
            if relative.parts[0]=='info':continue
            output=target/relative;output.parent.mkdir(parents=True,exist_ok=True)
            if not output.exists():os.link(path,output)
    copy_store(objects)
for name in ('Rdk','Bin','Libraries/Rdk-BasicLib','Libraries/Rdk-CvBasicLib','Libraries/Rdk-HardwareLib','Libraries/Nmsdk-MotionControlLib','Libraries/Nmsdk-PulseLib'):
    donor=old/name;destination=source/name;sha=git(source,'rev-parse','HEAD:'+name).decode().strip()
    assert not destination.exists() or not list(destination.iterdir()),str(destination)
    destination.mkdir(parents=True,exist_ok=True);git(destination,'init','-q')
    if name=='Libraries/Nmsdk-PulseLib':
        assert sha=='5f6792fcd346326cab7ed5cd43eebc68e603b38c'
        git(destination,'fetch','--depth=1','https://github.com/aicommunity/Nmsdk-PulseLib.git','refs/heads/codex/timelearner-physical-model-data')
        git(destination,'cat-file','-e',sha+'^{commit}')
    else:
        assert git(donor,'rev-parse','HEAD').decode().strip()==sha
        linked_objects(donor,destination)
        (destination/'.git/shallow').write_text(sha+'\n')
        for key,value in [('core.repositoryformatversion','1'),('extensions.partialClone','origin'),('remote.origin.promisor','true')]:git(destination,'config',key,value)
        git(destination,'cat-file','-e',sha+'^{commit}')
    gd=Path(git(donor,'rev-parse','--absolute-git-dir').decode().strip());sp=gd/'info/sparse-checkout';patterns=sp.read_bytes() if sp.is_file() else b'/*\n'
    git(destination,'sparse-checkout','init','--no-cone');git(destination,'sparse-checkout','set','--no-cone','--stdin',input=patterns);git(destination,'checkout','--detach',sha)
    assert not git(destination,'status','--porcelain','--untracked-files=all','--ignore-submodules=all').strip()
    records.append(dict(path=name,commit=sha,transport='Git shallow fetch' if name=='Libraries/Nmsdk-PulseLib' else 'verified local Git object projection with independent hardlinks and exact shallow boundary'))
sys.path.insert(0,str(source));from Scripts.StructTrain.TimeLearner.runtime import source_closure
closure=source_closure(source);assert closure['root']==dict(head=rootsha,status='')
operator=sys.stdin.buffer.read(65537);assert 0<len(operator)<=65536;(transfer/'source-preparation-a2.py').write_bytes(operator)
result=dict(source=str(source),root=rootsha,pulse='5f6792fcd346326cab7ed5cd43eebc68e603b38c',source_closure=closure,child_commits=records,original_projection_clone_failure_preserved=True)
(transfer/'delivery.json').write_bytes((json.dumps(result,indent=2)+'\n').encode());print(json.dumps(result))
