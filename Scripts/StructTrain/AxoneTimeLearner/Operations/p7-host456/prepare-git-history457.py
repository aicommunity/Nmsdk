"""Read-only Git ancestry overlay for the existing immutable P7 execution SDK.

Only private bare object stores are created. No SDK object, reference, shallow
file or working file is changed; no compiler or model is executed.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\4683d09e')
PAYLOAD=C/'p7-history457-payload-02'
STORE=C/'p7-history457-objects-01'
OUT=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p7-history457-01')
JOB=C/'p7-history457-job-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
HEADS={'root':('4683d09e347a2fcbfe3e8cdf60458204e24365ba','746171d0de46eba27c8c367fe99273c4753fc139'),
       'Bin':('fade7f5a20c4a4639faeb7018530a42a3926343a','0132b37421544ea1f650c7c05c2cb4e25d73e745')}
MANIFEST_SHA='5993d56a763b5d19c052ffd3afb8eba0bd30f984bca34918d2da3f7ec00ac103'


def need(condition,reason):
    if not condition:raise ValueError('P7_history_'+reason)


def record(path,bound=8*1024**2):
    path=Path(path);need(path.is_file() and not path.is_symlink() and not path.is_junction() and path.stat().st_size<=bound,'file_bound')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(path=str(path),bytes=path.stat().st_size,sha256=sha)


def read(path):
    record(path,1024**2);return json.loads(Path(path).read_bytes())


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=1024**2,'output_bound')
    with path.open('xb') as stream:stream.write(raw)


def clean_environment():
    env=os.environ.copy()
    for key in ('GIT_DIR','GIT_COMMON_DIR','GIT_WORK_TREE','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_SHALLOW_FILE','GIT_GRAFT_FILE'):
        env.pop(key,None)
    env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_NO_LAZY_FETCH='1',GIT_NO_REPLACE_OBJECTS='1',GIT_OPTIONAL_LOCKS='0')
    return env


def git(arguments,*,env=None,input_bytes=None,allowed=(0,)):
    done=subprocess.run([str(GIT),*arguments],input=input_bytes,capture_output=True,timeout=120,
                        env=clean_environment() if env is None else env,creationflags=0x08000000)
    need(len(done.stdout)<=1024**2 and len(done.stderr)<=65536,'git_output_bound')
    need(done.returncode in allowed,'git_command_'+repr(arguments)+'_'+done.stderr.decode(errors='replace'))
    return done


def sdk_metadata(env):
    value={}
    for scope in HEADS:
        path=SDK if scope=='root' else SDK/'Bin'
        shallow=git(['-C',str(path),'rev-parse','--git-path','shallow'],env=env).stdout.decode().strip()
        shallow=Path(shallow);shallow=shallow if shallow.is_absolute() else path/shallow
        value[scope]=dict(shallow=record(shallow,1024**2),
            head=git(['-C',str(path),'rev-parse','HEAD'],env=env).stdout.decode().strip(),
            refs=git(['-C',str(path),'for-each-ref','--format=%(refname) %(objectname)'],env=env).stdout.decode(),
            status=git(['-C',str(path),'status','--porcelain','--untracked-files=all','--ignore-submodules=none'],env=env).stdout.decode())
        need(value[scope]['head']==HEADS[scope][0] and value[scope]['status']=='','original_clean_sdk')
    return value


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,
               sdk_files_or_refs_modified=False,runtime_execution_authorized=False)
    try:
        need(record(PAYLOAD/'history-overlay.json')['sha256']==MANIFEST_SHA,'exact_transport_manifest')
        manifest=read(PAYLOAD/'history-overlay.json')
        need(manifest['kind']=='axone_P7_readonly_git_ancestry_overlay_packet' and
             {row['scope'] for row in manifest['repositories']}==set(HEADS),'manifest_scope')
        base_env=clean_environment();before=sdk_metadata(base_env);state['sdk_before']=before
        need(not STORE.exists(),'fresh_private_object_store');STORE.mkdir()
        empty=STORE/'empty-shallow';empty.write_bytes(b'')
        repositories=[];objects=[]
        for row in manifest['repositories']:
            scope=row['scope'];need((row['head'],row['ancestor'])==HEADS[scope],'exact_real_history_heads')
            for key in ('pack','object_list'):
                ref=row[key];need(Path(ref['name']).name==ref['name'],'transport_leaf')
                actual=record(PAYLOAD/ref['name'])
                need(all(actual[k]==ref[k] for k in ('bytes','sha256')),'transport_bytes')
            oids=(PAYLOAD/row['object_list']['name']).read_text().splitlines()
            need(len(oids)==row['objects'] and len(oids)==len(set(oids)) and
                 all(len(oid)==40 and all(c in '0123456789abcdef' for c in oid) for oid in oids),'explicit_oid_roster')
            bare=STORE/(scope+'.git');git(['init','--bare','--template=',str(bare)])
            with (PAYLOAD/row['pack']['name']).open('rb') as stream:
                done=subprocess.run([str(GIT),'--git-dir',str(bare),'index-pack','--stdin'],stdin=stream,
                    capture_output=True,timeout=120,env=base_env,creationflags=0x08000000)
            need(done.returncode==0,'metadata_pack_import')
            kinds=git(['--git-dir',str(bare),'cat-file','--batch-check=%(objectname) %(objecttype)'],
                      input_bytes=('\n'.join(oids)+'\n').encode()).stdout.decode().splitlines()
            need(len(kinds)==len(oids) and all(line==oid+' '+('tree' if oid in row['root_trees'] else 'commit')
                 for oid,line in zip(oids,kinds)),'only_declared_commits_and_root_trees')
            need(not (bare/'objects/info/alternates').exists() and
                 git(['--git-dir',str(bare),'remote']).stdout==b'','isolated_no_network_fallback')
            objects.append(str(bare/'objects'))
            repositories.append(dict(scope=scope,head=row['head'],ancestor=row['ancestor'],objects=len(oids),
                                     commits=row['commits'],pack=record(PAYLOAD/row['pack']['name']),directory=str(bare)))
        overlay_env=base_env.copy()
        overlay_env.update(GIT_ALTERNATE_OBJECT_DIRECTORIES=os.pathsep.join(objects),GIT_SHALLOW_FILE=str(empty))
        sys.path[:0]=[str(SDK),str(SDK/'Scripts/StructTrain/AxoneTimeLearner')]
        import robustness_runtime_projection as runtime
        condition_dir=SDK/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/window-batches-v1/conditions'
        pairs=set();count=0
        for path in condition_dir.glob('*.json'):
            value=read(path);pairs.add((value['binding_source_root_commit'],value['binding_source_bin_commit']));count+=1
        need(count==16740 and pairs=={(HEADS['root'][1],HEADS['Bin'][1])},'all_16740_condition_origins')
        old_env=os.environ.copy();origins=[]
        try:
            os.environ.update(overlay_env)
            for root,bin_head in sorted(pairs):
                origins.append(runtime.source_provenance(SDK,dict(binding_source_root_commit=root,binding_source_bin_commit=bin_head)))
            after=sdk_metadata(overlay_env)
        finally:
            os.environ.clear();os.environ.update(old_env)
        need(after==before,'frozen_sdk_metadata_changed')
        baseline=git(['-C',str(SDK),'ls-tree',HEADS['root'][1],'Bin'],allowed=(1,128))
        need(baseline.returncode!=0,'original_missing_history_no_longer_distinct')
        admission=dict(kind='axone_P7_readonly_git_history_overlay',schema_version=1,
            packet_manifest=record(PAYLOAD/'history-overlay.json'),repositories=repositories,
            environment={key:overlay_env[key] for key in ('GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_SHALLOW_FILE','GIT_NO_REPLACE_OBJECTS','GIT_NO_LAZY_FETCH')},
            empty_shallow=record(empty),all_condition_files=count,original_source_provenance=origins,
            original_sdk_metadata_before=before,original_sdk_metadata_after=after,
            original_without_overlay_still_rejected=True,sdk_files_or_refs_modified=False,
            models_executed=False,compiler_executed=False,runtime_execution_authorized=False)
        save(STORE/'history-overlay-admission.json',admission)
        state.update(complete=True,admission=record(STORE/'history-overlay-admission.json'),all_condition_files=count,
                     repositories=repositories,original_source_provenance=origins)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'arguments');OUT.mkdir(exist_ok=False)
    sys.path.insert(0,str(SDK.parent/'686dbaf1'))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
                     memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=1800) as owned:
        result=owned.wait()
    save(OUT/'owner.json',result)
    return 0 if result['returncode']==0 and result['all_processes_closed'] and not result['descendants_terminated'] else 1


if __name__=='__main__':raise SystemExit(main())
