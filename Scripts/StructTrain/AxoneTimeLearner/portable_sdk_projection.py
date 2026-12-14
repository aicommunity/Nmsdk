"""Copy every working file and create independent current-tree Git stores."""
from pathlib import Path
import shutil
import subprocess


def copy_current_sdk(source,target,closure,*,git_program,inventory,functional,maximum_bytes,temporary,io_path):
    source,target,temporary=map(Path,(source,target,temporary))
    before=inventory(source);files=functional(before)
    assert not target.exists() and not temporary.exists()
    target.mkdir();temporary.mkdir()
    for name in files:
        dest=io_path(target/name);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(io_path(source/name),dest)
    assert functional(inventory(target))==files

    def run(repo,*args):
        return subprocess.check_output([str(git_program),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],creationflags=0x08000000)

    records=[];pack_total=0;working_bytes=sum(r['bytes'] for r in files.values())
    for ordinal,(name,state) in enumerate(closure.items()):
        origin=source if name=='root' else source/name
        dest=target if name=='root' else target/name;dest.mkdir(parents=True,exist_ok=True)
        current=state['head'];objects={current,run(origin,'rev-parse',current+'^{tree}').decode().strip()}
        for entry in run(origin,'ls-tree','-r','-t','-z',current).split(b'\0'):
            if not entry:continue
            header,_=entry.split(b'\t',1);mode,kind,oid=header.decode().split()
            if kind in ('tree','blob'):objects.add(oid)
            else:assert kind=='commit' and mode=='160000'
        meta=dest/'.git';assert not meta.exists()
        done=subprocess.run([str(git_program),'init','--bare','--object-format=sha1',str(meta)],capture_output=True,creationflags=0x08000000)
        assert done.returncode==0
        def local(*args):
            return subprocess.check_output([str(git_program),'--git-dir='+str(meta),'--work-tree='+str(dest),*args],creationflags=0x08000000)
        local('config','core.bare','false');local('config','core.worktree','..');local('config','core.filemode','false')
        for key,allowed,default in (('core.autocrlf',{'true','false','input'},'false'),('core.eol',{'lf','crlf','native'},'native'),('core.ignorecase',{'true','false'},'false'),('core.longpaths',{'true','false'},'false')):
            result=subprocess.run([str(git_program),'-C',str(origin),'config','--get',key],capture_output=True,creationflags=0x08000000)
            assert result.returncode in (0,1)
            value=result.stdout.decode().strip() if result.returncode==0 else default
            assert value in allowed;local('config',key,value)
        package=temporary/(str(ordinal)+'.pack')
        arguments=[str(git_program),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(origin),
            'pack-objects','--stdout','--no-reuse-delta','--no-reuse-object','--window=0','--compression=1']
        with package.open('xb') as out:
            done=subprocess.run(arguments,input=('\n'.join(sorted(objects))+'\n').encode('ascii'),stdout=out,stderr=subprocess.PIPE,creationflags=0x08000000)
        assert done.returncode==0;pack_total+=package.stat().st_size
        assert pack_total+working_bytes<=maximum_bytes
        with package.open('rb') as inp:
            done=subprocess.run([str(git_program),'--git-dir='+str(meta),'index-pack','--stdin'],stdin=inp,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0
        (meta/'HEAD').write_text(current+'\n',encoding='ascii');(meta/'shallow').write_text(current+'\n',encoding='ascii')
        local('read-tree',current)
        sparse=subprocess.run([str(git_program),'-C',str(origin),'--work-tree='+str(origin),'config','--get','core.sparseCheckout'],capture_output=True,creationflags=0x08000000)
        assert sparse.returncode in (0,1)
        if sparse.returncode==0 and sparse.stdout.decode().strip()=='true':
            from importlib import import_module
            restore_sparse_scope=import_module((__package__+'.' if __package__ else '')+'portable_git_scope').restore_sparse_scope
            restore_sparse_scope(origin,dest,temporary/(str(ordinal)+'.scope-backup'),git_program=git_program)
        records.append(dict(repository=name,head=current,tree_objects_and_blobs=len(objects),pack_bytes=package.stat().st_size,
            independent_git_directory=True,explicit_shallow_boundary=current,published_history_rewritten=False))
    assert functional(inventory(target))==files and inventory(source)==before
    return dict(functional_files=len(files),functional_bytes=working_bytes,copied_every_original_working_file=True,
        independent_repositories=records,temporary_pack_bytes=pack_total)
