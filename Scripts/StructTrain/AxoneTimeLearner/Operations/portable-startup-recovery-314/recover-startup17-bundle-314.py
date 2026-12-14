"""Recover six omitted files in a closed preparatory copy; publish no Native claim."""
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
import zipfile

assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
BASE=Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4');CACHE=Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN=C/'portable-startup314-source-01';OWNER=C/'portable-startup314-owner-01';OUT=D/'Reviews/portable-startup314-bundle-01'
PUBLISH=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Startup17\310-04');SHORT_SDK=D/'S03'
HELPER_ROOT='0ee370c46c67eb83a83d6b008362928d3cf28701'
POLICY='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-startup17-portable-recovery-source-v1.json'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH']=str(GIT.parent)+os.pathsep+os.environ.get('PATH','');os.environ['GIT_NO_LAZY_FETCH']='1'
sys.path.insert(0,str(BASE))
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,build_flags
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker

def read(path,maximum=1024**2):
    path=Path(path);assert 0<path.stat().st_size<=maximum
    return json.loads(path.read_bytes())

def record(path):
    path=Path(path)
    with path.open('rb') as f:return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(f,'sha256').hexdigest())

def save(path,value,maximum=1024**2):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw)<=maximum
    with Path(path).open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())

def git(repo,*args):return subprocess.check_output([str(GIT),'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),'--work-tree='+str(repo),*args],creationflags=0x08000000)

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module

def natural(job):return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']

def checked(row):
    path=Path(row['path']);assert record(path)=={k:row[k] for k in ('bytes','sha256')};return path

def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_portable_startup314_preparatory_recovery',finished=False,complete=False,models_executed=False,
        native17_started=False,compiler_executed=False,executable_inventory_repeated=False,full_P8_accepted=False,
        original_compiled_sdk_modified=False,old_preparation_promoted=False)
    try:
        own=read(OWN/'source.json');assert record(__file__)==own['entry_record'];ast.parse(Path(__file__).read_bytes())
        for item in own['packs']:
            path=C/item['name'];assert record(path)=={k:item[k] for k in ('bytes','sha256')}
            with path.open('rb') as f:done=subprocess.run([str(GIT),'-C',str(CACHE/item['repository_path']),'index-pack','--stdin'],stdin=f,capture_output=True,creationflags=0x08000000)
            assert done.returncode==0
        assert git(CACHE,'show',own['root_commit']+':'+own['workspace_path'])==Path(__file__).read_bytes()
        assert git(CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
        policy=json.loads(git(CACHE/'Bin','show',own['bin_commit']+':'+POLICY))
        assert policy['kind']=='axone_startup17_portable_preparatory_recovery' and policy['schema_version']==1
        assert policy['runtime_execution_allowed'] is policy['native17_started'] is False
        assert policy['qualified_helper_root']==HELPER_ROOT and policy['allowed_missing_files']==6 and policy['allowed_missing_bytes']==65683
        assert policy['member_length_maximum']==240 and policy['member_count_maximum']==150000 and policy['package_uncompressed_bytes_maximum']==2*1024**3
        assert policy['source_limits']==dict(memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=3600)
        assert policy['publish_directory']=='310-04' and Path(policy['preparatory_copy'])==SHORT_SDK
        assert policy['allowed_extra_files']==policy['allowed_changed_files']==0
        assert policy['original_functional_files']==113160 and policy['original_functional_bytes']==1022666583
        assert policy['git_configuration_backup_required_before_mutation'] is True and policy['frozen_original_sdk_mutation_allowed'] is False
        qualifier=read(C/'portable-longpaths313-owner-02/result.json')
        proof_path=D/'Reviews/portable-longpaths313-source-02/verification.json'
        assert qualifier['finished'] and qualifier['complete'] and natural(qualifier['owned_job'])
        assert record(proof_path)==dict(bytes=961,sha256='9ab055183c4fafa97ec961e2affbdb22de47c774fe75373e1076c4313312e4f4')
        proof=read(proof_path);assert proof['complete'] and proof['producer_root']==HELPER_ROOT and proof['source_tests']==dict(tests_run=14,failures=0,errors=0,skipped=0)
        tools=OUT/'tools';tools.mkdir();raw=git(CACHE,'show',HELPER_ROOT+':Scripts/StructTrain/AxoneTimeLearner/portable_startup17.py');ast.parse(raw)
        assert raw==git(CACHE,'show',own['root_commit']+':Scripts/StructTrain/AxoneTimeLearner/portable_startup17.py')
        (tools/'portable_startup17.py').write_bytes(raw);portable=load('portable314_qualified_helper',tools/'portable_startup17.py')
        assert portable.MAX_MEMBER_LENGTH==240
        ast.parse(git(CACHE,'show',own['root_commit']+':Scripts/StructTrain/AxoneTimeLearner/Operations/portable-startup-recovery-314/stage-node-startup17-314.py'))
        closed=read(C/'portable-startup310-owner-03/result.json')
        assert closed['finished'] and not closed['complete'] and closed['owned_job']['all_processes_closed'] and not closed['owned_job']['descendants_terminated']
        inventory_owner=read(C/'portable-longpaths313-inventory-owner-01/result.json')
        assert inventory_owner['finished'] and inventory_owner['complete'] and natural(inventory_owner['owned_job'])
        measurement=read(D/'Reviews/portable-longpaths313-inventory-01/verification.json')
        assert measurement['complete'] and measurement['missing_files']==6 and measurement['extra_files']==measurement['changed_files']==0
        assert measurement['source_inventory']==policy['source_inventory'] and measurement['partial_differences']==policy['partial_differences']
        expected_doc=read(checked(policy['source_inventory']),64*1024**2);expected=expected_doc['files']
        differences=read(checked(policy['partial_differences']))
        assert len(expected)==113160 and sum(r['bytes'] for r in expected.values())==1022666583
        assert len(differences['missing'])==6 and not differences['extra'] and not differences['changed']
        before={n:source_closure(BASE.parent/n) for n in ('2d04abb4','4429c5d8','3fad7436','732244a2','ce7def2e','b80d969b','d23db61e')}
        assert policy['compiled_root']==portable.ROOT and policy['compiled_pulse']==portable.PULSE and policy['compiled_bin']==portable.BIN
        actual=portable.functional(portable.inventory(SHORT_SDK))
        assert sorted(expected.keys()-actual.keys())==differences['missing'] and not actual.keys()-expected.keys()
        assert all(actual[name]==expected[name] for name in actual)
        assert sum(expected[name]['bytes'] for name in differences['missing'])==65683
        assert not PUBLISH.exists() and shutil.disk_usage(D).free>=64*1024**3+3*portable.MAX_BYTES
        backups=OUT/'config-backups';backups.mkdir();configs=[]
        for ordinal,(name,entry) in enumerate(before['d23db61e'].items()):
            origin=portable.SDK if name=='root' else portable.SDK/name
            target=SHORT_SDK if name=='root' else SHORT_SDK/name
            assert git(target,'rev-parse','HEAD').decode().strip()==entry['head']
            assert Path(git(target,'rev-parse','--show-toplevel').decode().strip()).resolve()==target.resolve()
            config=target/'.git/config';assert config.is_file() and not config.is_symlink() and config.stat().st_size<=65536
            backup=backups/(str(ordinal)+'.before');shutil.copyfile(config,backup);assert record(config)==record(backup)
            value=subprocess.run([str(GIT),'-C',str(origin),'--work-tree='+str(origin),'config','--get','core.longpaths'],capture_output=True,creationflags=0x08000000)
            assert value.returncode in (0,1);effective=value.stdout.decode().strip() if value.returncode==0 else 'false';assert effective in ('true','false')
            configs.append(dict(repository=name,path=str(config),backup=str(backup),before=record(config),effective_original_longpaths=effective))
        save(OUT/'before-mutation.json',dict(original_negative_owner=record(C/'portable-startup310-owner-03/result.json'),
            missing_files=differences['missing'],configs=configs,existing_functional_files_verified=len(actual),existing_files_changed=False))
        # The closed preparatory copy is the only mutable SDK path. Original
        # config bytes are retained before any setting or working-file change.
        for name in differences['missing']:
            portable.member('sdk/'+name);source=portable.io_path(portable.SDK/name);target=portable.io_path(SHORT_SDK/name)
            assert portable.record(source)==expected[name] and not target.exists()
            target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target);assert portable.record(target)==expected[name]
        for row in configs:
            target=SHORT_SDK if row['repository']=='root' else SHORT_SDK/row['repository']
            assert record(row['path'])==row['before'];git(target,'config','core.longpaths',row['effective_original_longpaths']);row['after']=record(row['path'])
        assert source_closure(SHORT_SDK)==before['d23db61e']
        assert portable.functional(portable.inventory(SHORT_SDK))==expected
        recovery=dict(kind='axone_closed_preparatory_copy_recovery',copied_missing_files=6,copied_bytes=65683,
            existing_functional_files_reused=len(actual),existing_files_changed=False,original_frozen_sdk_changed=False,configs=configs,
            closed_failure_preserved=True,source_inventory=policy['source_inventory'],partial_differences=policy['partial_differences'])
        save(OUT/'recovery.json',recovery)
        original=D/'Reviews/startup-targeted307-source-01/tools'
        contract=load('portable314_original_contract',original/'startup_targeted_contract.py');gate=load('portable314_original_gate',original/'Run-Server15NativeGate.py')
        recipe=read(D/'Reviews/startup17-publication308-01/diagnostic-contract.json')
        cache=Path(r'C:\Projects\nmsdk-axone-builds\d23db61e-axone-startup-release-01\CMakeCache.txt');runtime=D/'Runtime/d23db61e-startup-targeted-projection-01'
        admission=contract.admit_runtime(recipe,portable.SDK,original/'Run-Server15NativeGate.py',data=D,runtime=runtime,cache=cache,
            wall_seconds=86400,memory_bytes=8*1024**3,partition='all',case_id=None)
        stage=OUT/'package';stage.mkdir();shutil.copytree(runtime,stage/'runtime')
        assert portable.inventory(stage/'runtime')==portable.inventory(runtime)==admission['runtime_files']
        attestation=stage/'attestation';attestation.mkdir();compiler_dir=stage/'compiler';compiler_dir.mkdir()
        compiler,info=gate.compiler_record(cache,file_record);shutil.copyfile(compiler['path'],compiler_dir/'cl.exe')
        assert record(compiler_dir/'cl.exe')==dict(bytes=compiler['size'],sha256=compiler['sha256'])
        shutil.copyfile(D/'Reviews/startup17-publication308-01/diagnostic-contract.json',attestation/'diagnostic-contract.json')
        assert record(attestation/'diagnostic-contract.json')==dict(bytes=9559,sha256=portable.RECIPE_SHA)
        save(attestation/'original-admission.json',admission);save(attestation/'source-recovery.json',recovery)
        shutil.copytree(backups,attestation/'recovery-configs')
        for label,path in (('artifact-proof',D/'Reviews/startup-targeted307-artifacts-01/verification.json'),('artifact-owner',C/'startup-targeted307-artifacts-owner-01/result.json'),
            ('publication-proof',D/'Reviews/startup17-publication308-01/verification.json'),('publication-owner',C/'startup17-publication308-owner-01/result.json')):shutil.copyfile(path,attestation/(label+'.json'))
        backend=portable.SDK/'Scripts/StructTrain/TimeLearner/windows_process.py'
        template=dict(schema_version=2,windows_source_root=str(portable.SDK),source_closure=before['d23db61e'],executable=file_record(runtime/'Test_PulseLib_StorageComponents.exe'),
            app_ini=file_record(runtime/'NeuroModelerConsole.ini'),compiler=compiler,build_flags=build_flags(cache),
            resolved_libraries=[file_record(runtime/n) for n in admission['runtime_files'] if n.lower().endswith('.dll')],loaded_process_files=None,windows_backend=file_record(backend))
        save(attestation/'runtime-template.json',template);save(attestation/'build-provenance.json',dict(cache=file_record(cache),compiler_info=info))
        stage_files=portable.inventory(stage);sdk_files=portable.inventory(SHORT_SDK);files={'sdk/'+name:row for name,row in sdk_files.items()}|stage_files
        value=dict(kind='axone_portable_startup17_bundle',schema_version=1,producer_root=own['root_commit'],compiled_root=portable.ROOT,compiled_pulse=portable.PULSE,compiled_bin=portable.BIN,
            source_CPP_namespace_files=615,linked_required_inventory=306,targeted_count=17,original_recipe_record=dict(bytes=9559,sha256=portable.RECIPE_SHA),source_target_path=str(portable.SDK),
            runtime_target_path=str(portable.RUNTIME),package_target_path=str(portable.PACKAGE),files=files,total_bytes=sum(r['bytes'] for r in files.values()),
            runtime_files=admission['runtime_files'],runtime_file_count=len(admission['runtime_files']),models_executed=False,runtime_execution_allowed=False,native17_started=False,full_P8_accepted=False)
        portable.validate(value);PUBLISH.mkdir(parents=True);save(PUBLISH/'contents.json',value,64*1024**2)
        package=PUBLISH/'startup17.zip'
        with zipfile.ZipFile(package,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as archive:
            for name in sorted(files):archive.write(portable.io_path(SHORT_SDK/name[4:] if name.startswith('sdk/') else stage/name),name)
        assert record(package)['bytes']<=portable.MAX_BYTES and portable.inventory(stage)==stage_files and portable.inventory(SHORT_SDK)==sdk_files
        assert portable.functional(portable.inventory(portable.SDK))==expected
        assert before=={n:source_closure(BASE.parent/n) for n in before}
        index=dict(kind='axone_portable_startup17_bundle_index',schema_version=1,producer_root=own['root_commit'],compiled_root=portable.ROOT,
            contents=dict(name='contents.json',**record(PUBLISH/'contents.json')),package=dict(name='startup17.zip',**record(package)),member_count=len(files),uncompressed_bytes=value['total_bytes'],
            runtime_file_count=value['runtime_file_count'],models_executed=False,runtime_execution_allowed=False,native17_started=False,full_P8_accepted=False)
        save(PUBLISH/'index.json',index)
        state.update(complete=True,producer_root=own['root_commit'],index=dict(path=str(PUBLISH/'index.json'),**record(PUBLISH/'index.json')),member_count=len(files),
            uncompressed_bytes=value['total_bytes'],all_seven_original_sdks_unchanged=True,source_bundle_is_not_native_admission=True,recovered_files=6,
            recovery=dict(path=str(OUT/'recovery.json'),**record(OUT/'recovery.json')))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1

def main():
    if sys.argv[1:]==['--worker']:return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_portable_startup314_owner',finished=False,complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/portable-startup314-job-01',memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=3600) as owned:job=owned.wait()
        state['owned_job']=job;state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        assert natural(job) and read(OUT/'verification.json')['complete'];state['complete']=True
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state);return 0 if state['complete'] else 1

if __name__=='__main__':raise SystemExit(main())
