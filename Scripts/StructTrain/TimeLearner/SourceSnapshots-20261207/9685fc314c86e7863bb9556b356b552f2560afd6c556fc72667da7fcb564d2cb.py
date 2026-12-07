from pathlib import Path,PurePosixPath
import hashlib,json,os,subprocess,sys,traceback
try:
    b=Path('/home/user/timelearner-refactor');source=b/'source-n0-length-full-sdk-elder-ax22';transfer=b/'git-transfers/n0-length-full-sdk-elder-complete-ax28';donor=b/'source-n0-proposal-full-sdk-elder-aa10'
    head='49c4f08cc4cbc4675ce3e6dba160b931ab18d556';assert donor.is_dir() and source.is_dir() and not transfer.exists();transfer.mkdir();assert not(b/'build-n0-length-full-sdk-elder-ax24').exists()
    env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never',PYTHONDONTWRITEBYTECODE='1',GIT_NO_LAZY_FETCH='1')
    def git(repo,*args,data=None):return subprocess.run(['git','-c','maintenance.auto=false','-c','gc.auto=0','-c','submodule.recurse=false','-C',str(repo),*args],env=env,input=data,capture_output=True,timeout=120,check=True).stdout
    archive=Path('/mnt/nmsdk-structtrain-archive');catalog=json.loads((archive/'experiments/2026-11-24/N0-full-source-Git-projections-ax21.json').read_bytes())
    packages={r['role']:r for r in catalog['records']};packages['Bin']=json.loads((archive/'experiments/2026-11-24/Bin-exact-source-Git-projection-ax27.json').read_bytes())
    def install(repo,role):
        record=packages[role];sha=record['commit'];obj=record['object'];pack=archive/obj['object']
        assert pack.is_file() and pack.stat().st_size==obj['bytes']
        assert hashlib.sha256(pack.read_bytes()).hexdigest()==obj['sha256']
        repo.mkdir(parents=True,exist_ok=True);git(repo,'init','-q')
        with pack.open('rb')as stream:subprocess.run(['git','-C',str(repo),'index-pack','--stdin','--promisor'],stdin=stream,env=env,capture_output=True,timeout=120,check=True)
        (repo/'.git/shallow').write_text(sha+'\n')
        url='https://github.com/aicommunity/'+{'root':'Nmsdk','Bin':'Nmsdk-Bin','Libraries/Nmsdk-PulseLib':'Nmsdk-PulseLib'}[role]+'.git'
        for key,value in [('core.repositoryformatversion','1'),('extensions.partialClone','origin'),('remote.origin.promisor','true'),('remote.origin.url',url),('core.autocrlf','false'),('gc.auto','0'),('maintenance.auto','false')]:git(repo,'config',key,value)
        names=record['projection']['prefixes'];patterns=['/'+''.join(('\\'+c)if c in '\\*?[]!'else c for c in n)for n in names]
        git(repo,'sparse-checkout','init','--no-cone');git(repo,'sparse-checkout','set','--no-cone','--stdin',data=('\n'.join(patterns)+'\n').encode());git(repo,'checkout','--detach',sha)
        assert git(repo,'rev-parse','HEAD').decode().strip()==sha
        return dict(role=role,commit=sha,transport='verified Git object projection through shared archive',files=record['projection']['selected_files'],pack_sha256=obj['sha256'])
    assert git(source,'rev-parse','HEAD').decode().strip()==head
    sys.path.insert(0,str(source));sys.dont_write_bytecode=True
    from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection,POLICY_FILES
    records=[]
    roles=['Rdk','Bin','Libraries/Rdk-BasicLib','Libraries/Rdk-CvBasicLib','Libraries/Rdk-HardwareLib','Libraries/Nmsdk-MotionControlLib','Libraries/Nmsdk-PulseLib']
    for role in roles:
        repo=source/role;sha=git(source,'rev-parse','HEAD:'+role).decode().strip();url='https://github.com/aicommunity/'+({'Bin':'Nmsdk-Bin'}.get(role,role.split('/')[-1]))+'.git'
        if(repo/'.git').is_dir():
            assert git(repo,'rev-parse','HEAD').decode().strip()==sha and not git(repo,'status','--porcelain','--ignore-submodules=all').strip();records.append(dict(role=role,commit=sha,transport='previous verified projection in unfinished preparation retained'));continue
        assert not repo.exists() or (repo.is_dir() and not list(repo.iterdir()))
        if role in('Libraries/Nmsdk-PulseLib','Bin'):
            records.append(install(repo,role))
        else:
            old=donor/role;assert git(old,'rev-parse','HEAD').decode().strip()==sha,(role,sha)
            names=[]
            entries=git(old,'ls-tree','-r','-z',sha).split(b'\0')
            for entry in entries:
                if not entry:continue
                header,raw=entry.split(b'\t',1);mode,kind,oid=header.decode().split();name=raw.decode()
                if kind=='blob' and (old/name).is_file():names.append(name)
                if kind=='blob' and PurePosixPath(name).name in POLICY_FILES:git(old,'cat-file','blob',oid)
            assert names
            pack=transfer/(role.replace('/','-')+'.pack');record=build_projection(old,sha,names,pack)
            (pack.with_suffix('.json')).write_text(json.dumps(record,indent=2)+'\n')
            repo.mkdir(parents=True,exist_ok=True);git(repo,'init','-q')
            with pack.open('rb') as stream:subprocess.run(['git','-C',str(repo),'index-pack','--stdin','--promisor'],stdin=stream,env=env,capture_output=True,timeout=120,check=True)
            (repo/'.git/shallow').write_text(sha+'\n')
            for key,value in [('core.repositoryformatversion','1'),('extensions.partialClone','origin'),('remote.origin.promisor','true'),('remote.origin.url',url),('core.autocrlf','false'),('gc.auto','0'),('maintenance.auto','false')]:git(repo,'config',key,value)
            patterns=['/'+''.join(('\\'+c) if c in '\\*?[]!' else c for c in n) for n in names]
            git(repo,'sparse-checkout','init','--no-cone');git(repo,'sparse-checkout','set','--no-cone','--stdin',data=('\n'.join(patterns)+'\n').encode());git(repo,'checkout','--detach',sha)
            assert not (repo/'.git/objects/info/alternates').exists()
            records.append(dict(role=role,commit=sha,transport='standalone verified Git object projection',files=len(names),pack_sha256=record['pack']['sha256']))
        assert not git(repo,'status','--porcelain','--ignore-submodules=all').strip()
    for repo in [source,source/'Libraries/Nmsdk-PulseLib']:
        for entry in git(repo,'ls-tree','-r','-z','HEAD').split(b'\0'):
            if not entry:continue
            header,name=entry.split(b'\t',1);mode,kind,oid=header.decode().split()
            if kind=='blob' and PurePosixPath(name.decode()).name in POLICY_FILES:git(repo,'cat-file','blob',oid)
    os.environ['GIT_NO_LAZY_FETCH']='1'
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    closure=source_closure(source)
    assert closure['root']['head']==head and closure['Libraries/Nmsdk-PulseLib']['head']=='f52713ce3d807c9a0abd8655caff82daba400519'
    result=dict(kind='timelearner_n0_length_full_sdk_source_delivery',schema_version=1,source=str(source),records=records,source_closure=closure,donor_code_not_modified=True,existing_runtime_untouched=True,build_started=False,scientific_verdict=None)
    (transfer/'delivery.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
except BaseException as e:print(json.dumps(dict(reason=str(e),traceback=traceback.format_exc(),build_started=False)))
