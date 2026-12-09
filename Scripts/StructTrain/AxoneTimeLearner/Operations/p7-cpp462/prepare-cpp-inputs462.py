"""Audit and materialize the complete declared P7 CPP data/source input view.

No compiler, executable listing, Native, training, calibration or model call.
The immutable old corpus is checked before/after; a new view gets every
declared Root dependency from all66 scientific recipes plus the11-case control.
"""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import socket
import subprocess
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p7-cpp-input462-source-01'
VIEW=Path(r'C:\Projects\nmsdk-axone-sdks\4683d09e-p7read-01')
OLD=Path(r'C:\Projects\axp7-fade7f5a20c4-01')
NEW=OLD.with_name('axp7-fade7f5a20c4-02')
OUT=D/'Reviews/p7-cpp-input-closure462-01'
JOB=C/'p7-cpp-input462-job-01'
BUILD=D/'Reviews/full-bound-p7411-build-02'
NATIVE=D/'NativeChecks/p7wc-4683d09e-5983598977eb-s0-01'
ROOT='4683d09e347a2fcbfe3e8cdf60458204e24365ba'
BIN='fade7f5a20c4a4639faeb7018530a42a3926343a'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
PREFIX='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/'
MIB=1024**2


def need(condition,reason):
    if not condition:raise ValueError('P7_CPP_input_closure_'+reason)


def private(path,*,exists=True):
    path=Path(path).absolute()
    need(not any(p.is_symlink() or p.is_junction() for p in (path,*path.parents)) and
         path.resolve(strict=exists)==path,'canonical_private_path')
    return path


def record(path,bound=32*MIB):
    path=private(path);before=path.stat()
    need(path.is_file() and 0<=before.st_size<=bound,'regular_bounded_file')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==
                         (after.st_ino,after.st_size,after.st_mtime_ns),'file_changed_while_reading')
    return dict(bytes=before.st_size,sha256=sha)


def read(path,bound=MIB):record(path,bound);return json.loads(Path(path).read_bytes())


def save(path,value,bound=MIB):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    need(len(raw)<=bound,'output_budget')
    with Path(path).open('xb') as stream:stream.write(raw)


def git_blob(repo,commit,name):
    value=subprocess.run([str(GIT),'-C',str(repo),'show',commit+':'+name],capture_output=True,timeout=60,creationflags=0x08000000)
    need(value.returncode==0 and 0<len(value.stdout)<=MIB,'published_git_blob')
    return value.stdout


def own_binding():
    source=read(OWN/'source.json');policy=read(OWN/'protocol.json')
    need(source['kind']=='axone_P7_cpp_input_closure_source' and source['schema_version']==1 and
         len(source['files'])==1 and source['files'][0]['name']=='prepare-cpp-inputs462.py','source_roster')
    row=source['files'][0];path=OWN/row['name']
    need(record(path)=={key:row[key] for key in ('bytes','sha256')} and
         path.read_bytes()==Path(__file__).read_bytes()==git_blob(C.parent/'nmsdk-axone-timelearner',source['root_commit'],row['workspace_path']),
         'actual_entry_git_bytes')
    need((OWN/'protocol.json').read_bytes()==git_blob(C.parent/'nmsdk-axone-timelearner/Bin',source['bin_commit'],source['policy_workspace_path']) and
         policy['old_directory']==str(OLD) and policy['new_directory']==str(NEW) and
         policy['compiler_execution_allowed'] is False and policy['model_execution_allowed'] is False and
         policy['full_scientific_P7_admitted'] is False and policy['scientific_recipes']==66,
         'published_readonly_policy')
    actual_entry=Path(__file__).resolve(strict=True)
    return dict(root_commit=source['root_commit'],bin_commit=source['bin_commit'],entry=dict(path=str(actual_entry),**record(actual_entry)),
                source_file=dict(path=str(path),**record(path)),
                source_descriptor=dict(path=str(OWN/'source.json'),**record(OWN/'source.json')),
                policy=dict(path=str(OWN/'protocol.json'),**record(OWN/'protocol.json')))


def safe_name(name):
    need(type(name) is str and PurePosixPath(name).as_posix()==name and
         not PurePosixPath(name).is_absolute() and '..' not in PurePosixPath(name).parts and
         not any(c in name for c in ('\\',':','\r','\n','\0')),'relative_input_name')
    return name


def inventory(root):
    root=private(root);rows={};total=0
    for folder,directories,files in os.walk(root):
        for name in directories:private(Path(folder)/name)
        for name in files:
            path=Path(folder)/name;key=safe_name(path.relative_to(root).as_posix());value=record(path,MIB)
            rows[key]=value;total+=value['bytes']
            need(len(rows)<=60000 and total<=512*MIB,'whole_namespace_budget')
    need(rows,'nonempty_input_namespace');return rows


def root_requirements():
    paths=[VIEW/(PREFIX+'window-native-v1/contracts/'+f'shard{i:03d}.json') for i in range(66)]
    paths.append(NATIVE/'source-protocol.json')
    refs={};recipes=[]
    for i,path in enumerate(paths):
        recipe=read(path)
        if i<66:need(recipe['scope'] and recipe['shard_index']==i,'scientific_recipe_ordinal')
        else:need(recipe['source_model_count']==310 and recipe['source_task_count']==16740 and
                  len(recipe['expected_test_ids'])==11,'full_control_scope')
        current=set()
        for row in recipe['source_records']:
            name=safe_name(row['workspace_path'])
            if name.startswith('Bin/'):continue
            need(name.startswith(('Tests/Integration/','Scripts/StructTrain/AxoneTimeLearner/')),
                 'declared_cpp_root_dependency_scope')
            need(type(row['canonical_lf_bytes']) is int and 0<row['canonical_lf_bytes']<=MIB and
                 type(row['canonical_lf_sha256']) is str and len(row['canonical_lf_sha256'])==64,'canonical_record')
            value=dict(bytes=row['canonical_lf_bytes'],sha256=row['canonical_lf_sha256'])
            need(name not in refs or refs[name]==value,'inconsistent_dependency_versions')
            refs[name]=value;current.add(name)
        need(current and len(current)<=256,'bounded_recipe_root_dependencies')
        recipes.append(dict(path=str(path),**record(path),root_members=len(current)))
    need('Scripts/StructTrain/AxoneTimeLearner/accounted_parent_catalog.py' in refs and len(refs)<=256,
         'actual_missing_dependency_in_full_scope')
    return refs,recipes


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,
               old_corpus_modified=False,old_sdk_modified=False,old_native_replayed=False,
               scientific_P7_admitted=False,new_cpp_macro_artifact_required=True)
    try:
        need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
        os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')
        binding=own_binding();state['source_binding']=binding
        owner=read(C/'p7-input-control460-control-owner-02/result.json')
        proof=D/'Reviews/p7-input-control460-control-02/verification.json'
        need(record(proof)['sha256']=='d059e4781a022a7beb80bff29c1d056e9125396b3e555f3abdf62922b994c646' and
             owner['complete'] is False and owner['finished'] is True and owner['owned_job']['all_processes_closed'] is True and
             owner['owned_job']['descendants_terminated'] is False,'closed_original_negative')
        old_index=read(BUILD/'extension-source-files.json',32*MIB)
        expected=dict(old_index['root']);expected.update({'Bin/'+name:row for name,row in old_index['Bin'].items()})
        before=inventory(OLD);need(before==expected,'original_compiled_namespace_matches_full_build_inventory')
        save(OUT/'original-input-inventory.json',before,32*MIB)
        requirements,recipes=root_requirements();payloads={};origins={}
        for name,wanted in sorted(requirements.items()):
            raw=git_blob(C.parent/'nmsdk-axone-timelearner',ROOT,name)
            actual=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
            need(actual==wanted,'canonical_git_runtime_dependency_'+name)
            sdk=(VIEW/name).read_bytes().replace(b'\r\n',b'\n')
            need(sdk==raw,'execution_sdk_dependency_changed_'+name)
            payloads[name]=raw;origins[name]=dict(root_commit=ROOT,blob_oid=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),**actual)
        parent=read(NATIVE/'P7-parent-admission-before.json')
        catalogue=next(row for row in parent['external_data_inputs'] if row['name']=='P7_accounted_catalogue_result')
        need(record(catalogue['path'])=={key:catalogue[key] for key in ('bytes','sha256')},'actual_catalogue_bytes')
        catalog=read(catalogue['path'],32*MIB)
        reader_name='Scripts/StructTrain/AxoneTimeLearner/accounted_parent_catalog.py'
        need(requirements[reader_name]['sha256']==catalog['reader_canonical_lf_sha256'],'cpp_expected_catalogue_reader_digest')
        missing={name:origins[name] for name in requirements if name not in before}
        need(reader_name in missing,'original_missing_reader_preserved')
        for name in requirements:
            if name in before:need(before[name]==requirements[name],'existing_runtime_dependency_bytes')
        save(OUT/'cpp-root-input-requirements.json',dict(kind='axone_P7_declared_cpp_root_runtime_inputs',schema_version=1,
            source_root=ROOT,bin_commit=BIN,scientific_recipes=66,control_aliases=11,parents=310,conditions=16740,
            requirements=origins,recipes=recipes,missing_in_original=missing,
            catalogue_reader_sha256=catalog['reader_canonical_lf_sha256'],compiler_executed=False,models_executed=False))
        need(not NEW.exists() and private(NEW,exists=False)==NEW and
             shutil.disk_usage(NEW.parent).free>=1536*MIB+sum(row['bytes'] for row in before.values()),'fresh_complete_view')
        shutil.copytree(OLD,NEW)
        for name in missing:
            path=NEW/name;path.parent.mkdir(parents=True,exist_ok=True);private(path,exists=False)
            with path.open('xb') as stream:stream.write(payloads[name])
        after=inventory(NEW);need(after=={**before,**requirements},'complete_exact_declared_superset')
        need(inventory(OLD)==before and own_binding()==binding,'old_namespace_or_controller_changed')
        save(OUT/'complete-input-inventory.json',after,32*MIB)
        # This contract is source/data only. A new compile-time path must be
        # bound by its own scoped artifact before any Native or scientific run.
        policy=dict(kind='axone_full_bound_P7_complete_cpp_corpus',schema_version=2,bin_commit=BIN,attempt='02',
            directory=str(NEW),original_directory=str(OLD),execution_source_root=ROOT,
            root_runtime_inputs=origins,corpus_scopes=['Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6',
            'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7'],maximum_source_bytes=512*MIB,
            source_files=len(after),source_bytes=sum(row['bytes'] for row in after.values()),
            original_inventory=dict(path=str(OUT/'original-input-inventory.json'),**record(OUT/'original-input-inventory.json')),
            complete_inventory=dict(path=str(OUT/'complete-input-inventory.json'),**record(OUT/'complete-input-inventory.json')),
            compiler_execution_authorized=False,scientific_P7_admitted=False)
        save(OUT/'complete-cpp-corpus-v2.json',policy)
        state.update(complete=True,original_files=len(before),complete_files=len(after),
            original_source_bytes=sum(row['bytes'] for row in before.values()),complete_source_bytes=policy['source_bytes'],
            declared_root_dependencies=len(requirements),new_root_dependencies=len(missing),
            all66_scientific_recipes_and_control_checked=True,original_files_byte_identical=True,
            catalogue_cpp_reader_digest_matches=True,old_negative_owner_promoted=False,
            requirements=dict(path=str(OUT/'cpp-root-input-requirements.json'),**record(OUT/'cpp-root-input-requirements.json')),
            new_contract=dict(path=str(OUT/'complete-cpp-corpus-v2.json'),**record(OUT/'complete-cpp-corpus-v2.json')))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'arguments');OUT.mkdir(exist_ok=False)
    sys.path.insert(0,str(VIEW.parent/'686dbaf1'))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
                     memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=1800) as owned:closed=owned.wait()
    save(OUT/'owner.json',closed)
    return 0 if closed['returncode']==0 and closed['all_processes_closed'] and not closed['descendants_terminated'] else 1


if __name__=='__main__':raise SystemExit(main())
