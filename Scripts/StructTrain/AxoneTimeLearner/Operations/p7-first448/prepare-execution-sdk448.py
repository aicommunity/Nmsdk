"""Create an independent Python execution SDK with the six compiled686 heads.

No compiler or model. No original SDK/cache/alternate is repaired or switched.
Root and Bin packets contain all tree metadata and the declared sparse blobs;
the six full library snapshots are packed read-only from accepted SDK686.
"""
import ast
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import socket
import subprocess
import sys
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
BASE=C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE=C.parent/'nmsdk-axone-timelearner'
OWN=C/'p7-sdk448-source-03'
OWNER=C/'p7-sdk448-owner-03'
OUT=D/'Reviews/p7-sdk448-03'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0]=[str(OWN),str(BASE)]
from native_test_extension import git,read,record,save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure

MIB,GIB=1024**2,1024**3


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and
            job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref,maximum=MIB):
    assert record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')}
    return read(ref['path'],maximum)


def declaration():
    own=read(OWN/'source.json');assert record(__file__)==own['sdk_entry_record']
    checked=bound(dict(path=str(OWN/own['packet_verification']['name']),
                       **{k:own['packet_verification'][k] for k in ('bytes','sha256')}))
    assert checked['complete'] and not checked['project_code_or_tests_executed'] and not checked['builds_or_models_executed']
    assert all(r['all_selected_objects_present'] and not r['alternates_or_remotes_used'] for r in checked['checks'])
    assert checked['all_SDK_Root_and_Bin_tree_metadata_present']
    for package in own['packs']:
        path=OWN/package['name'];assert record(path)=={k:package[k] for k in ('bytes','sha256')}
        with path.open('rb') as stream:
            done=subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],
                                stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    for row in own['files']:
        path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
        assert path.read_bytes()==git(GIT,CACHE,'show',row.get('source_commit',own['root_commit'])+':'+row['workspace_path'])
        if path.suffix=='.py':ast.parse(path.read_bytes(),filename=str(path))
    assert git(GIT,CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
    assert record(OWN/'sdk-protocol.json')==own['sdk_policy_record']
    assert (OWN/'sdk-protocol.json').read_bytes()==git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+own['sdk_policy_workspace_path'])
    p=read(OWN/'sdk-protocol.json')
    assert p['kind']=='axone_independent_P7_execution_sdk' and p['schema_version']==1
    assert p['source_epoch']==3
    assert p['compiler_allowed'] is p['models_allowed'] is p['old_SDK_mutation_allowed'] is False
    assert p['limits']==dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=7200)
    return own,p


def run(repo,*arguments,input_file=None):
    command=[str(GIT),'--no-optional-locks','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*arguments]
    if input_file is None:
        done=subprocess.run(command,capture_output=True,creationflags=0x08000000)
    else:
        with Path(input_file).open('rb') as source:
            done=subprocess.run(command,stdin=source,capture_output=True,creationflags=0x08000000)
    assert done.returncode==0,(arguments,done.stderr.decode(errors='replace'))
    assert len(done.stdout)<=32*MIB and len(done.stderr)<=MIB
    return done.stdout


def independent_repo(target,commit,packages,scopes=None):
    assert not target.is_symlink() and not target.is_junction()
    # Checkout creates empty root-level gitlink directories even when a cone
    # excludes them. The enclosing SDK was absent at this worker's preflight.
    if target.exists():assert target.is_dir() and not any(target.iterdir())
    target.mkdir(parents=True,exist_ok=True)
    run(target,'init','--quiet','--template=','--initial-branch=axone_execution')
    for key,value in (('core.autocrlf','false'),('core.eol','lf'),('core.filemode','false'),
                      ('core.longpaths','true'),('gc.auto','0'),('maintenance.auto','false')):
        run(target,'config','--local',key,value)
    for package in packages:run(target,'index-pack','--stdin',input_file=package)
    (target/'.git/shallow').write_bytes((commit+'\n').encode('ascii'))
    if scopes is not None:
        run(target,'sparse-checkout','init','--cone','--sparse-index')
        run(target,'sparse-checkout','set','--',*scopes)
    run(target,'checkout','--detach',commit)
    assert Path(run(target,'rev-parse','--show-toplevel').decode().strip()).resolve()==target.resolve()
    assert not (target/'.git/objects/info/alternates').exists() and not run(target,'remote').strip()
    assert not run(target,'status','--porcelain','--untracked-files=no').strip()


def library_packet(source,head,label,maximum):
    metadata=git(GIT,source,'ls-tree','-r','-t','-z',head)
    assert 0<len(metadata)<=32*MIB
    ids={head,git(GIT,source,'rev-parse',head+'^{tree}').decode().strip()}
    for item in metadata.split(b'\0'):
        if not item:continue
        header,name=item.split(b'\t',1);mode,kind,oid=header.decode().split()
        path=PurePosixPath(name.decode('utf-8'));assert not path.is_absolute() and '..' not in path.parts
        assert kind in ('tree','blob'),'unexpected_nested_gitlink_in_compiled_library'
        ids.add(oid)
    package=OUT/(label+'.pack')
    with package.open('xb') as stream,(OUT/(label+'-pack.stderr.log')).open('xb') as errors:
        done=subprocess.run([str(GIT),'--no-optional-locks','-c','gc.auto=0','-c','maintenance.auto=false',
            '-C',str(source),'pack-objects','--stdout','--no-reuse-delta','--no-reuse-object',
            '--window=0','--compression=1'],input=('\n'.join(sorted(ids))+'\n').encode('ascii'),
            stdout=stream,stderr=errors,creationflags=0x08000000)
    assert done.returncode==0 and 0<package.stat().st_size<=maximum
    return package,len(ids)


def measured_git_scope(repository,head,scopes=None):
    arguments=['ls-tree','-r','-l','-z',head]
    if scopes is not None:arguments+=['--',*scopes]
    raw=git(GIT,repository,*arguments);assert 0<len(raw)<=32*MIB
    count,total=0,0
    for item in raw.split(b'\0'):
        if not item:continue
        header,name=item.split(b'\t',1);mode,kind,oid,size=header.decode().split()
        assert kind=='blob' and mode in ('100644','100755','120000') and len(oid)==40
        length=int(size);assert 0<=length<=64*MIB
        total+=length;count+=1
    if scopes is not None:
        # Cone checkout includes files in every parent, not only the root.
        parents={''}
        for scope in scopes:
            parts=PurePosixPath(scope).parts
            parents.update('/'.join(parts[:i]) for i in range(1,len(parts)))
        for parent in sorted(parents):
            selector=head+':'+parent if parent else head
            top=git(GIT,repository,'ls-tree','-l','-z',selector)
            for item in top.split(b'\0'):
                if not item:continue
                header,name=item.split(b'\t',1);mode,kind,oid,size=header.decode().split()
                if kind=='blob':
                    length=int(size);assert 0<=length<=64*MIB
                    total+=length;count+=1
    return dict(commit=head,files=count,Git_blob_bytes=total,scopes=scopes)


def physical_inventory(root,maximum):
    rows={};total=0
    for directory,dirs,names in os.walk(root,followlinks=False):
        dirs[:]=sorted(name for name in dirs if name!='.git')
        parent=Path(directory);assert not parent.is_symlink() and not parent.is_junction()
        for name in dirs:
            child=parent/name;assert not child.is_symlink() and not child.is_junction()
        for name in sorted(names):
            if name=='.git':raise AssertionError('unexpected_gitdir_file_alias')
            path=parent/name;assert not path.is_symlink() and not path.is_junction() and path.is_file()
            assert path.stat().st_size<=64*MIB
            ref=record(path);rows[path.relative_to(root).as_posix()]=ref;total+=ref['bytes']
            assert total<=maximum
    return dict(files=rows,total_bytes=total,file_count=len(rows))


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(complete=False,models_executed=False,compiler_executed=False,old_SDKs_changed=False,
               scientific_P7_admitted=False,full_current_SDK_rebuilt=False)
    try:
        own,p=declaration();before=source_closure(BASE)
        assert before['root']['head']==p['compiled_base_root']
        links=p['compiled_library_links'];assert len(links)==6
        assert all(before[name]['head']==head and git(GIT,CACHE,'rev-parse',own['root_commit']+':'+name).decode().strip()==head
                   for name,head in links.items())
        inputs=bound(p['inputs446']['proof']);inputs_owner=bound(p['inputs446']['owner'])
        assert inputs_owner['complete'] and inputs_owner['finished'] and natural(inputs_owner['owned_job']) and inputs['complete']
        assert inputs_owner['verification']==p['inputs446']['proof'] and inputs['qualified_dependency_records']==79
        assert inputs['actual_source_quotas']['measured_common_source_bytes']==147811791
        target=C.parent/'nmsdk-axone-sdks'/own['root_commit'][:8]
        assert not target.exists() and shutil.disk_usage(target.parent).free>=7*GIB and shutil.disk_usage(D).free>=66*GIB
        source_plan={'root':measured_git_scope(CACHE,own['root_commit'],p['root_sparse_scopes']),
                     'Bin':measured_git_scope(CACHE/'Bin',own['bin_commit'],p['bin_sparse_scopes'])}
        source_plan.update({name:measured_git_scope(BASE/name,head) for name,head in links.items()})
        assert sum(row['Git_blob_bytes'] for row in source_plan.values())<=p['maximum_working_source_bytes']
        save(OUT/'measured-sdk-source-plan.json',source_plan)
        root_packages=[OWN/row['name'] for row in own['packs'] if row.get('execution_snapshot_role')=='root']
        bin_packages=[OWN/row['name'] for row in own['packs'] if row.get('execution_snapshot_role')=='Bin']
        assert root_packages and bin_packages
        independent_repo(target,own['root_commit'],root_packages,p['root_sparse_scopes'])
        independent_repo(target/'Bin',own['bin_commit'],bin_packages,p['bin_sparse_scopes'])
        libraries=[];pack_bytes=0
        for index,(name,head) in enumerate(sorted(links.items())):
            package,objects=library_packet(BASE/name,head,'library'+str(index),p['maximum_temporary_pack_bytes']-pack_bytes)
            pack_bytes+=package.stat().st_size
            independent_repo(target/name,head,[package])
            libraries.append(dict(repository=name,head=head,objects=objects,pack=dict(path=str(package),**record(package))))
            assert shutil.disk_usage(target.parent).free>=2*GIB and shutil.disk_usage(D).free>=64*GIB
        execution=source_closure(target)
        import importlib.util
        spec=importlib.util.spec_from_file_location('sdk448_full_build',target/'Scripts/StructTrain/AxoneTimeLearner/full_bound_p7_build.py')
        full=importlib.util.module_from_spec(spec);sys.path.insert(0,str(target/'Scripts/StructTrain/AxoneTimeLearner'))
        spec.loader.exec_module(full)
        identity=full.execution_identity(own,execution,before)
        inventory=physical_inventory(target,p['maximum_working_source_bytes'])
        inventory_ref=save(OUT/'working-files.json',inventory,maximum=32*MIB)
        assert source_closure(target)==execution and source_closure(BASE)==before
        state.update(complete=True,producer_root=own['root_commit'],bin_commit=own['bin_commit'],
            execution_sdk=str(target),execution_source_identity=identity,independent_libraries=libraries,
            working_source_files=inventory['file_count'],working_source_bytes=inventory['total_bytes'],source_plan=source_plan,
            working_inventory=dict(path=str(OUT/'working-files.json'),**inventory_ref),temporary_library_pack_bytes=pack_bytes,
            all_eight_repositories_independent=True,source_closure_verified=True,
            library_physical_bytes_are_declared_Git_checkout_with_LF_policy=True,
            first_full_P7_build_still_required=True,python_Root_and_Bin_sparse_source_only=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:]
    own=read(OWN/'source.json');assert record(__file__)==own['sdk_entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(complete=False,finished=False,models_executed=False,scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'p7-sdk448-job-03',
                         **read(OWN/'sdk-protocol.json')['limits']) as owned:
            job=owned.wait()
        state['owned_job']=job
        if (OUT/'verification.json').is_file():
            state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
            state['complete']=natural(job) and read(OUT/'verification.json')['complete']
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
