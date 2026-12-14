"""Retain the closed530 root clone; accept private packed and alternate stores.

No compiler, Native, scientific model, claim, global config or old SDK change.
All metadata/clone ownership is created by the real Scheduler User.
"""
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
OLD=C.parent/'nmsdk-axone-sdks/686dbaf1'
NEW=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
OWN=C/'p8-peer531-source-01'
RECEIVER=OWN/'git-receiver'
NODE=socket.gethostname().upper()
OUT=C/('p8-peer531-'+NODE.lower()+'-01')
JOB=OUT/'owned-job'
GIT=Path(r'C:\Program Files\Git\cmd\git.exe')
BASE='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
PROJECTION='fd6950fad4623217ed9661ad6aca8c5d676f0c8e'
BRANCH='work/axone_timelearner/516-frozen-longwall-sdk'
BACKEND='Scripts/StructTrain/TimeLearner/windows_process.py'
PACK=dict(bytes=20237,sha256='0fc65e5ab7cba6e494be6a0961a67f9bc0e2e09926e100c902b21245a81e2745')
BACKEND_RECORD=dict(bytes=26623,sha256='b526c4ee7fccc3271752bcb7f120a6a78a9a74f4124b09e93992eb4808f9de58')
HEADS={'root':BASE,'Bin':'e079fc8d44b29ae2434548ba9eafe65a06f2b8a9',
    'Libraries/Nmsdk-PulseLib':'a4ea9b145a6b2c2e69aa45d251c915b26b06f4b4','Rdk':'d59225a760d62de3ebb5843a0355e8130d6d0dc0',
    'Libraries/Nmsdk-MotionControlLib':'85e4494e8596b0998feebff7da2f8d421a6df66f',
    'Libraries/Rdk-BasicLib':'2927cad5a7456b301217b7abb228f12c9a359ea9',
    'Libraries/Rdk-CvBasicLib':'c471297811367abd348c6258bdaeaf8e1a40c7bd',
    'Libraries/Rdk-HardwareLib':'de40b008e990105856726e01230dde19f42a90a9'}
MIB,GIB=1024**2,1024**3


def need(condition,reason):
    if not condition:raise ValueError('P8_peer531_'+reason)


def record(path):
    path=Path(path);before=path.stat();need(path.is_file() and not path.is_symlink() and not path.is_junction(),'regular_file')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==
        (after.st_ino,after.st_size,after.st_mtime_ns),'immutable_file');return dict(bytes=before.st_size,sha256=sha)


def read(path):
    need(0<Path(path).stat().st_size<=MIB,'bounded_metadata');return json.loads(Path(path).read_bytes())


def ref(path):return dict(path=str(path),**record(path))


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB,'bounded_output')
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return ref(path)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def command(label,*args,stdin=None):
    done=subprocess.run([str(GIT),*args],stdin=stdin,capture_output=True,timeout=600,creationflags=0x08000000)
    need(len(done.stdout)+len(done.stderr)<=4*MIB,'bounded_git_output')
    for suffix,data in [('stdout.log',done.stdout),('stderr.log',done.stderr)]:
        with (OUT/(label+'-'+suffix)).open('xb') as stream:stream.write(data)
    need(done.returncode==0,'git_'+label);return done.stdout


def git(label,repo,*args):return command(label,'-C',str(repo),*args).decode().strip()


def source_blob(label,repo,commit,path):return command(label,'-C',str(repo),'show',commit+':'+path)


def bootstrap():
    need(os.name=='nt' and NODE=='RYZEN7-5825U' and os.environ.get('USERNAME','').casefold()=='user','authorized_actual_user')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    source=read(OWN/'source.json');packs=source['packs']
    need(not RECEIVER.exists() and len(packs)==2 and [r['name'] for r in packs]==['root.pack','Bin.pack'] and
        [r['repository_path'] for r in packs]==['','Bin'],'fresh_finite_receiver')
    for n,row in enumerate(packs):
        path=OWN/row['name'];need(0<row['bytes']<=MIB and record(path)=={k:row[k] for k in ('bytes','sha256')},'exact_source_pack')
        target=RECEIVER/row['repository_path'];target.mkdir(parents=True,exist_ok=False)
        command('receiver-init-'+str(n),'init','--bare','--quiet',str(target))
        with path.open('rb') as stream:command('receiver-import-'+str(n),'-C',str(target),'index-pack','--stdin',stdin=stream)
    save(OUT/'user-owned-Git-bootstrap.json',dict(complete=True,node=NODE,user=os.environ['USERNAME'],
        global_safe_directory_modified=False,old_receivers_and_SDKs_modified=False))


def declaration():
    need(os.name=='nt' and NODE=='RYZEN7-5825U','authorized_peer')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_peer531_source' and len(own['files'])==3,'source_descriptor')
    for n,row in enumerate(own['files']):
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==source_blob('source-'+str(os.getpid())+'-'+str(n),RECEIVER,own['root_commit'],row['workspace_path']),'source_bytes')
        if path.suffix=='.py':ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    need(git('source-link-'+str(os.getpid()),RECEIVER,'rev-parse',own['root_commit']+':Bin')==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==source_blob('policy-'+str(os.getpid()),RECEIVER/'Bin',own['bin_commit'],own['policy_workspace_path']) and p==dict(
        kind='axone_P8_peer531_clean_SDK',schema_version=1,node='RYZEN7-5825U',read_only_SDK=str(OLD),target=str(NEW),
        requires_closed530=True,existing_root_clone_preserved=True,
        base_heads=HEADS,projection_root=PROJECTION,projection_pack=PACK,changed_source=BACKEND,backend=BACKEND_RECORD,
        minimum_free_bytes=32*GIB,maximum_output_bytes=32*MIB,
        compiler_allowed=False,models_allowed=False,Native_allowed=False,new_claims_allowed=False,
        original_SDK_mutation_allowed=False,runtime_admitted=False,numerical_equivalence_attested=False,full_P8_accepted=False,
        limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=3600)),'published_scope')
    need(record(OWN/'projection.pack')==PACK,'accepted_exact_projection_pack')
    prior=C/'p8-peer530-ryzen7-5825u-01';negative=read(prior/'verification.json');closed530=read(prior/'owner.json')
    need(record(prior/'verification.json')==dict(bytes=1113,sha256='0955738e8cbdeaae80c882bcde8b79938fbb85de542f913df44969f098071f78') and
        negative['complete'] is False and 'P8_peer530_bounded_new_alternates' in negative['error'] and
        negative['models_executed'] is negative['compiler_executed'] is negative['Native_executed'] is False and
        closed530==read(prior/'owned-job/result.json') and closed530['execution']=='process_error' and
        closed530['returncode']==1 and closed530['validity']=='valid' and closed530['all_processes_closed'] is True and
        closed530['descendants_terminated'] is False and closed530['process_times']['creation_filetime']=='134414082743932131' and
        closed530['process_times']['exit_filetime']=='134414082878311289' and closed530['job_name']==
        'Local\\AxoneWorker-171c0717-dd98-454c-8257-b4caffadc52a','exact_closed530_clone_retained')
    prefix=C/'p8-peer529-ryzen7-5825u-01';v=read(prefix/'verification.json');closed=read(prefix/'owner.json')
    need(record(prefix/'verification.json')==dict(bytes=836,sha256='40c58c482e97333273f529e367af27fae32a14931ab7e8cba83f6ed225254d87') and
        v['complete'] is v['old_SDK_immutable'] is v['shared_storage_write_verified'] is True and natural(closed) and
        closed==read(prefix/'owned-job/result.json') and closed['process_times']['creation_filetime']=='134414075369983149' and
        closed['process_times']['exit_filetime']=='134414075441906817' and closed['job_name']==
        'Local\\AxoneWorker-a77f61de-724e-4f3a-aa23-aae354f51bb3','accepted_actual_peer529')
    for n,path in enumerate(('Scripts/StructTrain/AxoneTimeLearner/windows_owned_worker.py',
        'Scripts/StructTrain/TimeLearner/windows_process.py','Scripts/StructTrain/TimeLearner/runtime.py')):
        need((OLD/path).read_bytes()==source_blob('old-helper-'+str(os.getpid())+'-'+str(n),OLD,BASE,path),'old_bootstrap_helpers')
    sys.path.insert(0,str(OLD));return own,p


def flatten(target,label):
    metadata=Path(git('metadata-'+label,target,'rev-parse','--absolute-git-dir')).resolve()
    need(metadata.is_relative_to(NEW.resolve()) and not metadata.is_relative_to(OLD.resolve()),'only_new_metadata')
    path=metadata/'objects/info/alternates'
    if not path.exists():
        need((metadata/'objects').is_dir(),'private_object_directory')
        counts=git('private-object-count-'+label,target,'count-objects','-v')
        need(not any(row.startswith('alternate:') for row in counts.splitlines()),'no_hidden_alternate_in_private_store')
        save(OUT/('flattened-'+label+'.json'),dict(complete=True,new_metadata=str(metadata),
            storage_format='private_objects_without_alternates',count_objects=counts,
            object_availability_still_requires_checkout_and_strict_closure=True,old_alternates_modified=False))
        return
    need(path.is_file() and path.stat().st_size<=65536,'bounded_new_alternates')
    pending=[(path.parent.parent,row) for row in path.read_text(encoding='utf-8').splitlines() if row];roots=[];seen=set()
    while pending:
        parent,row=pending.pop(0);need(not row.startswith('"'),'explicit_alternate_path')
        root=Path(row);root=(root if root.is_absolute() else parent/root).resolve(strict=True)
        need(root.is_dir() and not root.is_symlink() and not root.is_junction(),'regular_object_store')
        if str(root).casefold() in seen:continue
        seen.add(str(root).casefold());roots.append(root);need(len(roots)<=64,'bounded_alternate_graph')
        nested=root/'info/alternates'
        if nested.exists():
            need(nested.stat().st_size<=65536,'bounded_nested_alternates')
            pending.extend((root,line) for line in nested.read_text(encoding='utf-8').splitlines() if line)
    path.write_text(''.join(root.as_posix()+'\n' for root in roots),encoding='utf-8',newline='\n')
    save(OUT/('flattened-'+label+'.json'),dict(complete=True,new_metadata=str(metadata),
        read_only_stores=[str(r) for r in roots],old_alternates_modified=False))


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,Native_executed=False,
        original_SDK_modified=False,runtime_admitted=False,numerical_equivalence_attested=False,
        scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,p=declaration()
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        before=source_closure(OLD);need({name:v['head'] for name,v in before.items()}==HEADS,'exact_eight_repository_basis')
        need(NEW.is_dir() and (NEW/'.git').is_dir() and NEW.parent.resolve()==OLD.parent.resolve() and
            shutil.disk_usage(NEW.parent).free>=p['minimum_free_bytes'],'retained_private_SDK_and_free_space')
        save(OUT/'original-source-closure.json',before)
        save(OUT/'retained530.json',dict(complete=True,original_refusal=ref(C/'p8-peer530-ryzen7-5825u-01/verification.json'),
            closed_owner=ref(C/'p8-peer530-ryzen7-5825u-01/owner.json'),retained_root=str(NEW),root_clone_repeated=False))
        repos=[('',BASE)]+[(part,head) for part,head in HEADS.items() if part!='root']
        for n,(part,head) in enumerate(repos):
            label=str(n);source=OLD/part;target=NEW/part
            need(Path(git('source-root-'+label,source,'rev-parse','--show-toplevel')).resolve()==source.resolve(),'source_alias_refused')
            need(target.resolve().is_relative_to(NEW.resolve()) and not target.resolve().is_relative_to(OLD.resolve()),'only_new_private_tree')
            if (target/'.git').exists():
                need(n==0 and Path(git('retained-root',target,'rev-parse','--show-toplevel')).resolve()==NEW.resolve() and
                    git('retained-head',target,'rev-parse','HEAD')==BASE and
                    Path(git('retained-metadata',target,'rev-parse','--absolute-git-dir')).resolve().is_relative_to(NEW.resolve()),
                    'only_the_actual_closed530_root_is_retained')
            else:command('clone-'+label,'clone','--shared','--no-checkout',str(source),str(target))
            git('autocrlf-'+label,target,'config','core.autocrlf','false');git('longpaths-'+label,target,'config','core.longpaths','true')
            flatten(target,label)
            pattern=Path(git('sparse-source-'+label,source,'rev-parse','--path-format=absolute','--git-path','info/sparse-checkout'))
            if pattern.exists():
                need(pattern.stat().st_size<=65536,'bounded_sparse_pattern')
                cone=git('cone-source-'+label,source,'config','--default','false','--get','core.sparseCheckoutCone')
                git('sparse-enable-'+label,target,'config','core.sparseCheckout','true');git('cone-enable-'+label,target,'config','core.sparseCheckoutCone',cone)
                destination=Path(git('sparse-target-'+label,target,'rev-parse','--path-format=absolute','--git-path','info/sparse-checkout'))
                need(destination.resolve().is_relative_to(NEW.resolve()),'only_new_sparse_metadata')
                destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(pattern.read_bytes())
            git('checkout-'+label,target,'-c','submodule.recurse=false','checkout','-q','-f','-B',BRANCH,head)
            need(Path(git('new-root-'+label,target,'rev-parse','--show-toplevel')).resolve()==target.resolve(),'new_alias_refused')
        need(source_closure(NEW)==before,'exact_clean_cloned_basis')
        with (OWN/'projection.pack').open('rb') as stream:command('projection-import','-C',str(NEW),'index-pack','--stdin',stdin=stream)
        need(git('projection-parent',NEW,'rev-parse',PROJECTION+'^')==BASE and
            git('projection-diff',NEW,'diff','--name-only',BASE,PROJECTION)==BACKEND,'one_accepted_backend_change')
        git('projection-checkout',NEW,'-c','submodule.recurse=false','checkout','-q','-f','-B',BRANCH,PROJECTION)
        closure=source_closure(NEW)
        need(closure['root']['head']==PROJECTION and record(NEW/BACKEND)==BACKEND_RECORD and
            all(closure[name]==row for name,row in before.items() if name!='root') and source_closure(OLD)==before,
            'accepted_projection_and_unchanged_old_SDK')
        save(OUT/'projection.json',dict(complete=True,source_closure=closure,old_source_closure=before,
            projection_pack=ref(OWN/'projection.pack'),source_root=str(NEW),backend=ref(NEW/BACKEND),
            original_SDK_unchanged=True,source_commit_recreated=False,runtime_admitted=False))
        need(sum(v.stat().st_size for v in OUT.rglob('*') if v.is_file())<=p['maximum_output_bytes'],'audit_output_budget')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            projection_root=PROJECTION,repository_count=len(closure),source_root=str(NEW),all_repositories_clean=True,
            already_accepted_projection_commit_imported=True,projection=ref(OUT/'projection.json'))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and
        job['all_processes_closed'] is True and job['descendants_terminated'] is False)


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_peer_SDK');OUT.mkdir(exist_ok=False);bootstrap();declaration()
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_peer531_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=3600) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
