"""Compile the corrected owned-output request TU; carry94 accepted442 objects.

No old test body, scientific model, P7, full SDK rebuild or native fixture
generation. Successful OBJ/EXE records survive any later metadata failure.
"""
import ast
from contextlib import ExitStack
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import traceback

sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'p8-codegen481-source-01'
OLD = C/'evaluation-decoder442-source-01'
OUT = D/'Reviews/p8-historical481-build-01'
JOB = C/'p8-historical481-job-01'
BASE = D/'Reviews/evaluation-decoder442-build-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
TEST = 'Tests/Integration/Libraries/Test_PulseLib_AxoneArborHistoricalRequestMatrix.cpp'
ID = 'AxoneArborHistoricalRequestMatrix.DecodesEveryPublishedRequestWithoutCreatingModels'
HELPER_ROOT = '112ae76f7060d37495817857adb3788f85b68e6f'
HELPERS = {'native_test_extension.py':'Scripts/StructTrain/AxoneTimeLearner/native_test_extension.py',
    'owned_compiler_auxiliaries.py':'Scripts/StructTrain/AxoneTimeLearner/owned_compiler_auxiliaries.py',
    'qualified_compile394.py':'Scripts/StructTrain/AxoneTimeLearner/Operations/store-runtime-394/compile-arbor-store394.py'}


def need(value, reason):
    if not value:raise ValueError('P8_codegen481_'+reason)


def record(path):
    path = Path(path);before=path.stat()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path,*path.parents)), 'regular_input')
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for raw in iter(lambda:stream.read(1024**2), b''):digest.update(raw)
    after=path.stat()
    need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns), 'changed_input')
    return dict(bytes=before.st_size,sha256=digest.hexdigest())


def read(path,maximum=1024**2):
    need(0<Path(path).stat().st_size<=maximum, 'metadata_size');return json.loads(Path(path).read_bytes())


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    need(len(raw)<=8*1024**2 and Path(path).parent==OUT, 'own_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)


def blob(repo,commit,name):
    done=subprocess.run([str(GIT),'-C',str(repo),'show',commit+':'+name],capture_output=True,timeout=60,creationflags=0x08000000)
    need(done.returncode==0 and 0<len(done.stdout)<=1024**2, 'published_blob');return done.stdout


def bound(ref):
    need(record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')}, 'bound_metadata');return read(ref['path'])


def natural(job):
    return (job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and
        job['returncode']==0 and job['all_processes_closed'] is True and job['descendants_terminated'] is False)


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def declaration():
    own,policy=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_historical_single_TU481_source' and len(own['files'])==2, 'source_schema')
    need({r['workspace_path'] for r in own['files']}=={TEST,
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-codegen481/'+Path(__file__).name}, 'exact_new_source_roster')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(CACHE,own['root_commit'],row['workspace_path']), 'actual_source_bytes')
        if path.suffix=='.py':ast.parse(path.read_bytes(),filename=str(path))
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(), 'actual_entry')
    pair=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'], 'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(CACHE/'Bin',own['bin_commit'],own['policy_workspace_path']) and
        policy['kind']=='axone_P8_historical_request_single_TU_codegen481' and policy['schema_version']==1 and
        policy['new_codegen_units']==1 and policy['carried442_objects']==94 and policy['test_ids']==[ID] and
        policy['compiler_allowed'] is policy['link_allowed'] is True and
        all(policy[k] is False for k in ('test_bodies_allowed','models_allowed','full_P8_accepted','P7_results_required')) and
        policy['previous_codegen480_closed_required'] is True and policy['superseded480_must_not_execute'] is True and
        policy['limits']==dict(memory_bytes=6*1024**3,maximum_processes=16,maximum_wall_seconds=7200) and
        policy['compiler_auxiliary_wait_seconds']==1800, 'published_scope_and_limits')
    for name,path in HELPERS.items():
        need(record(OLD/name)==policy['qualified_helpers'][name] and
            (OLD/name).read_bytes()==blob(CACHE,HELPER_ROOT,path), 'accepted_helper_bytes')
    return own,policy


def accepted(own,policy):
    original=read(C/'p8-historical480-job-01/result.json')
    need(original['all_processes_closed'] is True and original['validity']=='valid' and
        original['job_name']=='Local\\AxoneWorker-3cd7a330-0d2a-474e-a427-841e4fb3dc0d' and
        original['process_times']['creation_filetime']=='134413594992120953' and
        int(original['process_times']['exit_filetime'])>134413594992120953,
        'original480_job_must_be_closed_before_new_codegen')
    proof,owner=bound(policy['accepted442']['proof']),bound(policy['accepted442']['owner'])
    need(proof['complete'] is True and owner['complete'] is True and owner['finished'] is True and natural(owner['owned_job']) and
        owner['verification']==policy['accepted442']['proof'] and proof['compiled_units']==2 and proof['carried438_objects']==92 and
        proof['test_bodies_executed'] is proof['models_executed'] is False and
        proof['pulse_commit']=='e9d93b800014f5de3201ed1738d5c33a896848c8' and
        proof['producer_root']=='297733cd6c6096d13de587126f00c08f66d99398', 'closed442_artifacts')
    job=C/'evaluation-decoder442-job-01'
    closed,identity,request=[read(job/name) for name in ('result.json','owned-process.json','request.json')]
    need(closed==owner['owned_job'] and identity['creation_filetime']==closed['process_times']['creation_filetime'] and
        identity['job_name']==request['job_name']==closed['job_name'], 'bound442_owner')
    closed479=read(C/'p8-native-requests479-job-01/result.json')
    owner479=read(D/'Reviews/p8-native-requests479-01/owner.json');proof479=bound(policy['accepted479_proof'])
    need(natural(closed479) and owner479==closed479 and proof479['complete'] is True and
        proof479['panels']==400 and proof479['phase_requests']==1920 and proof479['models_executed'] is False,
        'complete_historical_input_preparation')
    lifecycle_owner,lifecycle=bound(policy['compiler_lifecycle_qualification']['owner']),bound(policy['compiler_lifecycle_qualification']['proof'])
    need(lifecycle_owner['complete'] is True and natural(lifecycle_owner['owned_job']) and lifecycle['complete'] is True and
        lifecycle_owner['verification']==policy['compiler_lifecycle_qualification']['proof'] and
        lifecycle['source_tests']==dict(tests_run=11,failures=0,errors=0,skipped=0), 'retained_compiler_lifecycle')
    return proof


def build(own,policy,state):
    base=accepted(own,policy)
    sys.path[:0]=[str(OLD),str(SDK)]
    from native_test_extension import (deploy_runtime_assets,run_command,resource_admission,saved_compiler_environment)
    from owned_compiler_auxiliaries import compiler_auxiliary_scope
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    helper=load('P8_codegen481_qualified394',OLD/'qualified_compile394.py');helper.OUT=OUT
    initial=source_closure(SDK)
    need(initial['root']['head']==policy['compiled_base_root'] and
        all(initial[k]['head']==v for k,v in policy['compiled_submodule_heads'].items()), 'same_base_sdk')
    admission=resource_admission(OUT)
    previous=bound(policy['accepted442_source_index']);need(len(previous)==643 and TEST not in previous, 'one_new_TU')
    scope=OUT/'source';scope.mkdir();materialized={}
    for name,ref in previous.items():
        relative=Path(name);need(not relative.is_absolute() and '..' not in relative.parts, 'source_relative_path')
        old=BASE/'source'/relative;need(record(old)==ref, 'unchanged442_materialized_source')
        target=scope/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(old,target)
        need(record(target)==ref, 'copied442_source');materialized[name]=ref
    target=scope/TEST;target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb') as stream:stream.write(blob(CACHE,own['root_commit'],TEST))
    materialized[TEST]=record(target);need(len(materialized)==644, 'complete_source_roster')
    need(re.findall(r'TEST\((AxoneArborHistoricalRequestMatrix),\s*(\w+)\)',target.read_text())==
        [('AxoneArborHistoricalRequestMatrix','DecodesEveryPublishedRequestWithoutCreatingModels')], 'exact_new_test')
    save(OUT/'materialized-source.json',materialized)
    plan=bound(policy['accepted442_build_plan']);objects=list(plan['object_inputs'])
    need(len(objects)==len(set(objects))==94, 'all94_prior_objects')
    carried={name:record(name) for name in objects}
    need(all(carried[name]==ref for name,ref in plan['carried_object_records'].items()), 'old92_records')
    for row in base['compiled_objects'].values():
        need(carried[row['object']['path']]=={k:row['object'][k] for k in ('bytes','sha256')}, 'two442_object_records')
    dependencies=bound(policy['carried394_inputs'])['dependencies']
    old_headers=bound(policy['accepted442_consumed_headers'])
    need(all(record(path)==ref for path,ref in {**dependencies,**old_headers}.items()), 'carried_library_and_header_inputs')
    build_dir=Path(policy['build']);before_build={str(f):record(f) for f in (build_dir/'CMakeCache.txt',build_dir/'build.ninja')}
    compiler=Path(policy['compiler']);need(record(compiler)==policy['compiler_record'], 'exact_compiler')
    selected,wanted=helper.templates(build_dir,compiler);templates=bound(policy['carried394_templates'])
    need(selected==templates['commands'] and record(build_dir/'CMakeCache.txt')==templates['cache_record'], 'same_compiler_templates')
    obj=OUT/'historical-requests.obj'
    command=helper.compile_arguments(selected['native'],wanted['native'],target,scope,obj,'native',policy)
    objects.append(str(obj));need(len(objects)==len(set(objects))==95, '95_link_inputs')
    runtime=OUT/'runtime';runtime.mkdir();(OUT/'link').mkdir()
    link=list(plan['link_arguments']);changes=set()
    for i,value in enumerate(link):
        if value=='--intdir='+str(BASE/'link'):link[i]='--intdir='+str(OUT/'link');changes.add('intdir')
        elif value=='@'+str(BASE/'link-inputs.rsp'):link[i]='@'+str(OUT/'link-inputs.rsp');changes.add('response')
        else:
            for prefix,destination in (('/out:',runtime/'Test_PulseLib_StorageComponents.exe'),('/pdb:',OUT/'extension.pdb'),('/implib:',OUT/'extension.lib')):
                if value.lower().startswith(prefix):link[i]=prefix+str(destination);changes.add(prefix)
    need(changes=={'intdir','response','/out:','/pdb:','/implib:'}, 'own_link_outputs_only')
    libraries=plan['library_arguments']
    save(OUT/'build-plan.json',dict(compile_arguments={'native':command},link_arguments=link,object_inputs=objects,
        library_arguments=libraries,carried_object_records=carried,old_objects_recompiled=False,models_allowed=False))
    consumed={}
    with compiler_auxiliary_scope(OUT,timeout_seconds=policy['compiler_auxiliary_wait_seconds']) as auxiliary:
        environment=saved_compiler_environment(policy['compiler_environment_record'],compiler,OUT)
        state['compiler_executed']=True
        compiled=run_command(command,OUT,'compile-native',environment,OUT);save(OUT/'compile-native-result.json',compiled)
        need(compiled['returncode']==0 and obj.is_file(), 'first_new_TU_compile_failed')
        save(OUT/'native-object.json',dict(source=dict(path=str(target),**record(target)),object=dict(path=str(obj),**record(obj)),
            compile_result=compiled,compiler=record(compiler)))
        external=[Path(p).resolve(strict=True) for p in policy['external_header_roots']]
        with ExitStack() as stack:helper.actual_headers('native',target,scope,materialized,initial,external,stack,{},consumed)
        save(OUT/'consumed-header-inputs.json',consumed)
        (OUT/'link-inputs.rsp').write_text(subprocess.list2cmdline(objects+libraries)+'\n',encoding='utf-8')
        linked=run_command(link,OUT,'link',environment,OUT);save(OUT/'link-result.json',linked)
        exe=runtime/'Test_PulseLib_StorageComponents.exe';need(linked['returncode']==0 and exe.is_file(), 'first_link_failed')
        save(OUT/'linked-executable.json',dict(executable=dict(path=str(exe),**record(exe)),test_bodies_executed=False))
        state['new_executable_linked']=True;deployed=deploy_runtime_assets(BASE/'runtime',runtime)
        listed=run_command([str(exe),'--gtest_list_tests','--gtest_filter='+ID],OUT,'linked-tests',environment,runtime)
        save(OUT/'linked-tests-result.json',listed);need(listed['returncode']==0, 'list_new_test')
        observed,suite=[],None
        for line in (OUT/'linked-tests.stdout.log').read_text(encoding='utf-8-sig').splitlines():
            if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*\.',line.strip()) and not line.startswith(' '):suite=line.strip()[:-1]
            elif line.startswith('  ') and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',line.strip()):
                need(suite is not None, 'listed_suite');observed.append(suite+'.'+line.strip())
        need(observed==[ID], 'exact_new_test_listing')
        save(OUT/'linked-inventory.json',dict(test_ids=observed,test_bodies_executed=False,scientific_P8_accepted=False))
    for collection in (carried,dependencies,old_headers,consumed,deployed,before_build):
        need(all(record(path)==ref for path,ref in collection.items()), 'carried_inputs_changed')
    need(all(record(scope/name)==ref for name,ref in materialized.items()) and source_closure(SDK)==initial, 'source_changed')
    need(sum(path.stat().st_size for path in OUT.rglob('*') if path.is_file())<=policy['maximum_output_bytes'], 'output_budget')
    return dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
        compiled_basis_root=base['producer_root'],compiled_basis_pulse=base['pulse_commit'],
        compiled_units=1,carried442_objects=94,old_objects_recompiled=False,new_executable_linked=True,
        source_files=644,base_sdk_unchanged=True,carried_inputs_unchanged=True,consumed_headers_rechecked=True,
        executable=dict(path=str(exe),**record(exe)),compiled_object=read(OUT/'native-object.json'),
        test_bodies_executed=False,models_executed=False,full_P8_accepted=False,linked_required_tests=1,
        auxiliary=auxiliary,initial_resource_admission=admission)


def worker():
    OUT.mkdir(exist_ok=False)
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,new_executable_linked=False,full_P8_accepted=False)
    try:
        need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060', 'server15_only')
        os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
        own,policy=declaration();state.update(build(own,policy,state))
    except Exception:
        state['error']=traceback.format_exc()
        state['successful_new_codegen_must_not_be_repeated_for_metadata']=(OUT/'native-object.json').exists()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:], 'explicit_first_codegen');sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=6*1024**3,maximum_processes=16,maximum_wall_seconds=7200) as job:closed=job.wait()
    save(OUT/'owner.json',closed)
    return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
