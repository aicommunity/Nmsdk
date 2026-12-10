"""Compile one added M4 peer-control TU; retain all96 accepted507 objects.

No scientific binary replacement, model, Train/Cal/Test or native test body.
A successful new OBJ is retained even if later metadata/linking fails.
"""
import ast
from contextlib import ExitStack
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=C.parent/'nmsdk-axone-timelearner'
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
OWN=C/'p8-codegen534-source-01'
OUT=D/'Reviews/p8-peer-numerical534-build-01'
JOB=C/'p8-codegen534-job-01'
BASE=D/'Reviews/p8-cal-continuation507-build-01'
ARTIFACT=D/'Reviews/p8-cal-runtime508-artifact-01'
RUNTIME519=D/'Reviews/p8-longwall-runtime519-01'
TEST='Tests/Integration/Libraries/Test_PulseLib_AxoneP8PeerNumericalControl.cpp'
ID='AxoneP8PeerNumericalControl.ImportsAcceptedFrozenModelAndCapturesFirstTargetWithoutTraining'
SOURCE507='7b1fb7cf99e6b243780e16aa1d9d0dc284d788f3'
MIB,GIB=1024**2,1024**3


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_codegen534_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_codegen534_'+reason)


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=8*MIB and Path(path).parent==OUT,'own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)
    return ref(path)


def initialize():
    helper.declaration();need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_codegen534_source' and len(own['files'])==3,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        if path.suffix=='.py':ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and p==dict(
        kind='axone_P8_peer_numerical534_codegen',schema_version=1,new_codegen_units=1,retained507_objects=96,
        materialized_previous_sources=647,materialized_total_sources=648,test_ID=ID,added_source=TEST,
        previous_source_root=SOURCE507,comparison_baseline='actual525_IndependentTest_0_accepted526',
        future_control_samples=30001,future_dense_scalars=450015,future_frequency_hz=20000,
        compiler_allowed=True,link_allowed=True,test_inventory_invocation_allowed=True,test_bodies_allowed=False,models_allowed=False,
        original_scientific_runtime_mutation_allowed=False,Train_or_Cal_reexecution_allowed=False,
        numerical_equivalence_attested=False,full_P8_accepted=False,P7_results_required=False,
        maximum_output_bytes=4*GIB,limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=7200)),'published_scope')
    need(record(ARTIFACT/'verification.json')==dict(bytes=1989,sha256='83d0fe0e389576f1e8ff493a2cbfdd90bdada7ae2980dc845e1f819f48686017') and
        read(ARTIFACT/'verification.json')['complete'] is True and natural(read(ARTIFACT/'owner.json')),'independently_accepted508_basis')
    need(record(RUNTIME519/'runtime.json')==dict(bytes=16368,sha256='ff1be4cd886b7d9f4dfc6925dde37a65396b7bd7c5db875345565fa0f939fc80'),
        'accepted519_assets_not_mutated')
    source=C/'p8-codegen507-source-01/compile-cal-continuation507.py'
    need(source.read_bytes()==blob(SOURCE507,'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-codegen507/compile-cal-continuation507.py'),
        'qualified507_context')
    old=load('P8_codegen534_accepted507',source);context=old.initialize()
    proof=read(BASE/'verification.json');owner=read(BASE/'owner.json')
    need(proof['complete'] is True and proof['producer_root']==SOURCE507 and proof['compiled_units']==1 and
        proof['source_files']==647 and natural(owner) and owner==read(C/'p8-codegen507-job-01/result.json') and
        owner['process_times']['creation_filetime']=='134413836593693741' and owner['process_times']['exit_filetime']=='134413846038928793',
        'exact_closed507_not_recompiled')
    return own,p,context


def build(own,policy,context,state):
    _,_,old490,retained,prior,p,base=context
    sys.path[:0]=[str(prior.OLD),str(SDK)]
    from native_test_extension import deploy_runtime_assets,run_command,resource_admission,saved_compiler_environment
    from owned_compiler_auxiliaries import compiler_auxiliary_scope
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    qualified=load('P8_codegen534_qualified394',prior.OLD/'qualified_compile394.py');qualified.OUT=OUT
    before=source_closure(SDK);need(before['root']['head']==p['compiled_base_root'] and
        all(before[k]['head']==value for k,value in p['compiled_submodule_heads'].items()),'same_compiler_SDK_basis')
    admission=resource_admission(OUT);old_index=read(BASE/'materialized-source.json',8*MIB)
    need(len(old_index)==647 and TEST not in old_index,'exact_baseline_and_one_genuinely_added_TU')
    protected_ref=read(ARTIFACT/'verification.json')['protected_inputs'];need(record(protected_ref['path'])==
        {k:protected_ref[k] for k in ('bytes','sha256')},'accepted508_protected_index')
    protected=read(protected_ref['path'],8*MIB)
    need(all(record(path)==row for path,row in protected.items()),'all_accepted_source_object_header_library_inputs')
    scientific=read(RUNTIME519/'runtime.json');scientific_inputs={str(RUNTIME519/'runtime.json'):record(RUNTIME519/'runtime.json')}
    need(scientific['runtime_fingerprint']=='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c','same_live_scientific_runtime')
    for row in [scientific['executable'],scientific['app_ini'],scientific['compiler'],*scientific['resolved_libraries'],
        *scientific['runtime_auxiliary_files'].values(),scientific['windows_backend']]:
        value=record(row['path']);need(value==dict(bytes=row['size'],sha256=row['sha256']),'actual_scientific_runtime_inputs')
        scientific_inputs[row['path']]=value
    save(OUT/'protected-scientific-runtime.json',scientific_inputs)
    scope=OUT/'source';scope.mkdir();materialized={};originals={}
    for name,row in old_index.items():
        relative=Path(name);need(not relative.is_absolute() and '..' not in relative.parts,'source_path')
        original=BASE/'source'/relative;need(record(original)==row,'immutable507_source_bytes');originals[str(original)]=row
        target=scope/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(original,target)
        need(record(target)==row,'exact_retained_source_copy');materialized[name]=row
    source=scope/TEST;source.parent.mkdir(parents=True,exist_ok=True)
    with source.open('xb') as stream:stream.write(blob(own['root_commit'],TEST))
    materialized[TEST]=record(source);need(len(materialized)==648,'exact_source_inventory')
    save(OUT/'materialized-source.json',materialized);save(OUT/'retained-source-inputs.json',originals)
    plan=read(BASE/'build-plan.json',8*MIB);objects=list(plan['object_inputs'])
    need(len(objects)==len(set(objects))==96,'retain_all96_objects');carried={path:record(path) for path in objects}
    need(all(carried[path]==row for path,row in plan['carried_object_records'].items()),'all_previously_carried_objects')
    own_traincal=read(BASE/'traincal-object.json')['object'];need(carried[own_traincal['path']]=={k:own_traincal[k] for k in ('bytes','sha256')},'retained507_TrainCal_OBJ')
    new_obj=OUT/'peer-numerical.obj';objects.append(str(new_obj));need(len(objects)==97,'one_added_object_only')
    build_dir=Path(p['build']);compiler=Path(p['compiler']);need(record(compiler)==p['compiler_record'],'same_toolchain')
    selected,wanted=qualified.templates(build_dir,compiler);templates=prior.bound(p['carried394_templates'])
    need(selected==templates['commands'] and record(build_dir/'CMakeCache.txt')==templates['cache_record'],'same_compile_templates')
    command=qualified.compile_arguments(selected['native'],wanted['native'],source,scope,new_obj,'native',p)
    runtime=OUT/'runtime';runtime.mkdir();(OUT/'link').mkdir();link=list(plan['link_arguments']);changes=set()
    for i,value in enumerate(link):
        if value=='--intdir='+str(BASE/'link'):link[i]='--intdir='+str(OUT/'link');changes.add('intdir')
        elif value=='@'+str(BASE/'link-inputs.rsp'):link[i]='@'+str(OUT/'link-inputs.rsp');changes.add('response')
        else:
            for prefix,destination in (('/out:',runtime/'Test_PulseLib_StorageComponents.exe'),('/pdb:',OUT/'extension.pdb'),('/implib:',OUT/'extension.lib')):
                if value.lower().startswith(prefix):link[i]=prefix+str(destination);changes.add(prefix)
    need(changes=={'intdir','response','/out:','/pdb:','/implib:'},'only_owned_link_outputs')
    save(OUT/'build-plan.json',dict(compile_arguments={'native':command},link_arguments=link,object_inputs=objects,
        library_arguments=plan['library_arguments'],carried_object_records=carried,new_codegen_units=1,old_objects_recompiled=False,
        new_source_root=own['root_commit'],retained_source_root=SOURCE507,models_allowed=False))
    consumed={}
    with compiler_auxiliary_scope(OUT,timeout_seconds=p['compiler_auxiliary_wait_seconds']) as auxiliary:
        environment=saved_compiler_environment(p['compiler_environment_record'],compiler,OUT)
        state['compiler_executed']=True;compiled=run_command(command,OUT,'compile-peer-numerical',environment,OUT)
        save(OUT/'peer-numerical-compile-result.json',compiled);need(compiled['returncode']==0 and new_obj.is_file(),'new_TU_compile_failed')
        object_record=dict(source=dict(path=str(source),**record(source)),object=dict(path=str(new_obj),**record(new_obj)),
            compile_result=compiled,compiler=record(compiler))
        save(OUT/'peer-numerical-object.json',object_record);state['successful_new_OBJ_saved']=True
        external=[Path(value).resolve(strict=True) for value in p['external_header_roots']]
        with ExitStack() as stack:qualified.actual_headers('native',source,scope,materialized,before,external,stack,{},consumed)
        save(OUT/'consumed-header-inputs.json',consumed)
        (OUT/'link-inputs.rsp').write_text(subprocess.list2cmdline(objects+plan['library_arguments'])+'\n',encoding='utf-8')
        linked=run_command(link,OUT,'link',environment,OUT);save(OUT/'link-result.json',linked)
        exe=runtime/'Test_PulseLib_StorageComponents.exe';need(linked['returncode']==0 and exe.is_file(),'added_TU_link_failed')
        save(OUT/'linked-executable.json',dict(executable=dict(path=str(exe),**record(exe)),test_bodies_executed=False));state['new_executable_linked']=True
        deployed=deploy_runtime_assets(RUNTIME519/'runtime',runtime)
        listed=run_command([str(exe),'--gtest_list_tests','--gtest_filter='+ID],OUT,'linked-tests',environment,runtime)
        save(OUT/'linked-tests-result.json',listed);need(listed['returncode']==0,'list_added_ID')
        observed=[];suite=None
        for line in (OUT/'linked-tests.stdout.log').read_text(encoding='utf-8-sig').splitlines():
            if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*\.',line.strip()) and not line.startswith(' '):suite=line.strip()[:-1]
            elif line.startswith('  ') and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',line.strip()):
                need(suite is not None,'listed_suite');observed.append(suite+'.'+line.strip())
        need(observed==[ID],'exact_added_control_ID');save(OUT/'linked-inventory.json',dict(test_ids=observed,test_bodies_executed=False,
            auxiliary_CLI_native_module_map_unknown=True))
    for collection in (protected,scientific_inputs,originals,carried,consumed,deployed):
        need(all(record(path)==row for path,row in collection.items()),'retained_or_runtime_input_changed')
    need(all(record(scope/name)==row for name,row in materialized.items()) and source_closure(SDK)==before,'source_or_SDK_changed')
    need(sum(path.stat().st_size for path in OUT.rglob('*') if path.is_file())<=policy['maximum_output_bytes'],'whole_output_budget')
    return dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],compiled_units=1,retained507_objects=96,
        source_files=648,retained_source_root=SOURCE507,new_source_root=own['root_commit'],old_objects_recompiled=False,
        executable=dict(path=str(exe),**record(exe)),compiled_object=object_record,consumed_headers=len(consumed),
        original_scientific_runtime_unchanged=True,original_models_not_executed=True,linked_required_tests=1,
        initial_resource_admission=admission,auxiliary=auxiliary,numerical_equivalence_attested=False,full_P8_accepted=False)


def worker():
    OUT.mkdir(exist_ok=False);state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,
        test_bodies_executed=False,new_executable_linked=False,successful_new_OBJ_saved=False,numerical_equivalence_attested=False,full_P8_accepted=False)
    try:state.update(build(*initialize(),state))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_one_added_TU');sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_codegen534_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=7200) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
