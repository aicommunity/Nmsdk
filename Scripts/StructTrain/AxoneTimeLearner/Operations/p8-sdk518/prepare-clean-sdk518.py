"""Independent clean SDK projection; only accepted515 backend changes.

No build, Native, model, reservation or modification of the live SDK. A new
one-file Git commit makes the projection honest to strict source_closure().
"""
import ast
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OLD=C.parent/'nmsdk-axone-sdks/686dbaf1'
NEW=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
OWN=C/'p8-sdk518-source-01'
OUT=D/'Reviews/p8-clean-sdk518-01'
JOB=C/'p8-sdk518-job-01'
BACKEND='Scripts/StructTrain/TimeLearner/windows_process.py'
BRANCH='work/axone_timelearner/516-frozen-longwall-sdk'
HEADS={'':'686dbaf1267f2844f9eab939038617f0e9f7ae5c','Bin':'e079fc8d44b29ae2434548ba9eafe65a06f2b8a9',
    'Libraries/Nmsdk-PulseLib':'a4ea9b145a6b2c2e69aa45d251c915b26b06f4b4','Rdk':'d59225a760d62de3ebb5843a0355e8130d6d0dc0'}
MIB,GIB=1024**2,1024**3


def need(condition,reason):
    if not condition:raise ValueError('P8_sdk518_'+reason)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_sdk518_qualified515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB,'bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)


def git(label,*arguments):
    done=subprocess.run([str(helper.GIT),*arguments],capture_output=True,timeout=600,creationflags=0x08000000)
    need(len(done.stdout)+len(done.stderr)<=4*MIB,'bounded_git_output')
    for suffix,data in [('stdout.log',done.stdout),('stderr.log',done.stderr)]:
        with (OUT/(label+'-'+suffix)).open('xb') as stream:stream.write(data)
    need(done.returncode==0,'git_'+label);return done.stdout.decode('utf-8').strip()


def declaration():
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    helper.declaration();own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_sdk518_source' and len(own['files'])==2,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes');ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_clean_sdk518_projection',schema_version=1,base_heads=HEADS,changed_source=BACKEND,
        requires_closed516_checkout_refusal=True,
        requires_closed517_alias_refusal=True,
        qualified_backend_root='845b13c13bc3a79a1dd4d4ed7ded8b27484b4875',
        qualified_backend=dict(bytes=26623,sha256='b526c4ee7fccc3271752bcb7f120a6a78a9a74f4124b09e93992eb4808f9de58'),
        target=str(NEW),projection_branch=BRANCH,models_allowed=False,compiler_allowed=False,Native_allowed=False,
        original_SDK_mutation_allowed=False,scientific_runtime_admitted=False,full_P8_accepted=False,
        limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=3600)),'published_scope')
    need(git('source-gitlink','-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin')==own['bin_commit'],'source_gitlink')
    proof=helper.OUT/'verification.json';owner=read(helper.OUT/'owner.json')
    need(record(proof)==dict(bytes=956,sha256='786ff60fbe26ad9a02363d58c1ebc03998cbc5a6ed44a6b6775a7a01ca6a43e8') and
        read(proof)['complete'] is True and natural(owner) and owner==read(helper.JOB/'result.json') and
        owner['process_times']['creation_filetime']=='134413952774838687' and owner['process_times']['exit_filetime']=='134413953110068035',
        'accepted_closed515')
    return own,p


def flatten(target,label):
    metadata=Path(git('metadata-'+label,'-C',str(target),'rev-parse','--absolute-git-dir')).resolve()
    need(metadata.is_relative_to(NEW.resolve()) and not metadata.is_relative_to(OLD.resolve()),'only_new_metadata')
    path=metadata/'objects/info/alternates';need(path.is_file() and path.stat().st_size<=65536,'bounded_new_alternates')
    pending=[(path.parent.parent,row) for row in path.read_text(encoding='utf-8').splitlines() if row]
    roots=[];seen=set()
    while pending:
        parent,row=pending.pop(0);need(not row.startswith('"'),'unquoted_explicit_object_path')
        root=Path(row);root=(root if root.is_absolute() else parent/root).resolve(strict=True)
        need(root.is_dir() and not root.is_symlink() and not root.is_junction(),'regular_existing_object_store')
        if str(root).casefold() in seen:continue
        seen.add(str(root).casefold());roots.append(root);need(len(roots)<=64,'bounded_alternate_graph')
        nested=root/'info/alternates'
        if nested.exists():
            need(nested.stat().st_size<=65536,'bounded_nested_alternates')
            pending.extend((root,line) for line in nested.read_text(encoding='utf-8').splitlines() if line)
    path.write_text(''.join(root.as_posix()+'\n' for root in roots),encoding='utf-8',newline='\n')
    save(OUT/('flattened-'+label+'.json'),dict(complete=True,new_metadata=str(metadata),direct_read_only_object_stores=[str(r) for r in roots],
        old_alternate_files_modified=False))


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,Native_executed=False,
        original_SDK_modified=False,scientific_runtime_admitted=False,full_P8_accepted=False)
    try:
        own,p=declaration();sys.path.insert(0,str(OLD))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        before=source_closure(OLD)
        refusal=D/'Reviews/p8-clean-sdk516-01/verification.json';closed=read(C/'p8-sdk516-job-01/result.json')
        need(record(refusal)==dict(bytes=1060,sha256='0a1089f4d8558117d7f2a847f0c5600d5c1068f0cbe5ec1adaf165663d56cb78') and
            read(refusal)['complete'] is False and 'git_checkout-0' in read(refusal)['error'] and
            closed==read(D/'Reviews/p8-clean-sdk516-01/owner.json') and closed['execution']=='process_error' and closed['returncode']==1 and
            closed['validity']=='valid' and closed['all_processes_closed'] is True and closed['descendants_terminated'] is False and
            closed['process_times']['creation_filetime']=='134413968341920470' and closed['process_times']['exit_filetime']=='134413968662006244',
            'actual_closed516_refusal')
        need(NEW.is_dir() and (NEW/'.git').is_dir(),'owned_partial_clone_required')
        need(git('partial-head','-C',str(NEW),'rev-parse','HEAD')==HEADS[''],'partial_head_unchanged')
        save(OUT/'retained516.json',dict(complete=True,original_refusal=ref(refusal),closed_job=ref(C/'p8-sdk516-job-01/result.json'),
            retained_target=str(NEW),new_clone_of_root=False))
        need(NEW.resolve().parent==OLD.resolve().parent,'owned_SDK_parent')
        alias_refusal=D/'Reviews/p8-clean-sdk517-01/verification.json';alias_closed=read(C/'p8-sdk517-job-01/result.json')
        need(record(alias_refusal)==dict(bytes=1130,sha256='d0f1ddf9958fa7fcff67df2e2a5303df156e1b30722ee4700175b418047f002c') and
            read(alias_refusal)['complete'] is False and 'Nmsdk-MotionControlLib' in read(alias_refusal)['error'] and
            alias_closed==read(D/'Reviews/p8-clean-sdk517-01/owner.json') and alias_closed['execution']=='process_error' and
            alias_closed['returncode']==1 and alias_closed['validity']=='valid' and alias_closed['all_processes_closed'] is True and
            alias_closed['descendants_terminated'] is False and alias_closed['process_times']['creation_filetime']=='134413973085714845' and
            alias_closed['process_times']['exit_filetime']=='134413973600160609','actual_closed517_alias_refusal')
        repos=list(HEADS.items())+[(name,row['head']) for name,row in before.items() if name!='root' and name not in HEADS]
        need(len(repos)==len(before) and len({name for name,_ in repos})==len(repos),'all_registered_gitlinks_not_only_major')
        save(OUT/'complete-source-manifest.json',dict(complete=True,repositories=dict(repos),original_source_closure=before,
            original517_refusal=ref(alias_refusal),alias_check_relaxed=False))
        for n,(part,head) in enumerate(repos):
            source=OLD/part;target=NEW/part
            need(Path(git('source-root-'+str(n),'-C',str(source),'rev-parse','--show-toplevel')).resolve()==source.resolve(),
                'source_alias_refused')
            need(git('source-head-'+str(n),'-C',str(source),'rev-parse','HEAD')==head,'same_base_head')
            if (target/'.git').exists():
                need(Path(git('retained-root-'+str(n),'-C',str(target),'rev-parse','--show-toplevel')).resolve()==target.resolve() and
                    git('retained-head-'+str(n),'-C',str(target),'rev-parse','HEAD')==head,'retained_complete_repository_basis')
                metadata=Path(git('retained-metadata-'+str(n),'-C',str(target),'rev-parse','--absolute-git-dir')).resolve()
                need(metadata.is_relative_to(NEW.resolve()) and not metadata.is_relative_to(OLD.resolve()),'retained_independent_metadata')
                continue
            else:
                git('clone-'+str(n),'clone','--shared','--no-checkout',str(source),str(target))
            git('autocrlf-'+str(n),'-C',str(target),'config','core.autocrlf','false')
            git('longpaths-'+str(n),'-C',str(target),'config','core.longpaths','true')
            flatten(target,str(n))
            pattern=Path(git('sparse-source-'+str(n),'-C',str(source),'rev-parse','--path-format=absolute','--git-path','info/sparse-checkout'))
            if pattern.exists():
                need(pattern.stat().st_size<=65536,'bounded_source_sparse_pattern')
                cone=git('cone-source-'+str(n),'-C',str(source),'config','--default','false','--get','core.sparseCheckoutCone')
                git('sparse-enable-'+str(n),'-C',str(target),'config','core.sparseCheckout','true')
                git('cone-enable-'+str(n),'-C',str(target),'config','core.sparseCheckoutCone',cone)
                destination=Path(git('sparse-target-'+str(n),'-C',str(target),'rev-parse','--path-format=absolute','--git-path','info/sparse-checkout'))
                need(destination.resolve().is_relative_to(NEW.resolve()),'only_new_sparse_metadata')
                destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(pattern.read_bytes())
            # Only this newly generated partial workspace is restored. No old
            # SDK or external working tree is a checkout target.
            need(target.resolve().is_relative_to(NEW.resolve()) and target.resolve()!=OLD.resolve(),'owned_checkout_path')
            git('checkout-'+str(n),'-C',str(target),'-c','submodule.recurse=false','checkout','-q','-f','-B',BRANCH,head)
            need(Path(git('new-root-'+str(n),'-C',str(target),'rev-parse','--show-toplevel')).resolve()==target.resolve(),'new_alias_refused')
            metadata=Path(git('new-metadata-'+str(n),'-C',str(target),'rev-parse','--absolute-git-dir')).resolve()
            need(metadata.is_relative_to(NEW.resolve()) and not metadata.is_relative_to(OLD.resolve()),'independent_metadata_not_copied_git_alias')
        initial=source_closure(NEW);need(initial==before,'identical_clean_four_repository_basis')
        backend=helper.OWN/'windows_process.py';need(record(backend)==p['qualified_backend'],'exact_qualified_backend')
        (NEW/BACKEND).write_bytes(backend.read_bytes())
        git('stage-backend','-C',str(NEW),'add','--',BACKEND)
        need(git('staged-only-backend','-C',str(NEW),'diff','--cached','--name-only')==BACKEND,'one_source_file_only')
        git('commit-projection','-C',str(NEW),'-c','user.name=Codex','-c','user.email=codex@local',
            '-c','gc.auto=0','-c','maintenance.auto=false','commit','-q','-m','Project qualified bounded long-wall backend onto immutable SDK686 basis')
        closure=source_closure(NEW);head=closure['root']['head']
        need(git('projection-parent','-C',str(NEW),'rev-parse','HEAD^')==HEADS[''] and
            git('projection-diff','-C',str(NEW),'diff','--name-only','HEAD^','HEAD')==BACKEND and record(NEW/BACKEND)==p['qualified_backend'],
            'clean_one_file_projection_commit')
        need(all(closure[k]==v for k,v in before.items() if k!='root') and source_closure(OLD)==before,
            'submodules_and_live_SDK_unchanged')
        save(OUT/'projection.json',dict(complete=True,kind='axone_p8_clean_longwall_SDK_projection',schema_version=1,
            base_source_closure=before,source_closure=closure,source_root=str(NEW),projection_branch=BRANCH,
            qualified_backend_root=p['qualified_backend_root'],backend=ref(NEW/BACKEND),original_backend=ref(OLD/BACKEND),
            original_SDK_unchanged=True,source_commit_publication_still_required=True,
            scientific_runtime_admitted=False,models_executed=False))
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],projection_root=head,
            source_root=str(NEW),all_registered_repositories_clean=True,repository_count=len(closure),changed_sources=[BACKEND],
            actual_runtime_and_Native_gate_admission_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_projection');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(OLD))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_sdk518_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,memory_bytes=2*GIB,
        maximum_processes=16,maximum_wall_seconds=3600) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
