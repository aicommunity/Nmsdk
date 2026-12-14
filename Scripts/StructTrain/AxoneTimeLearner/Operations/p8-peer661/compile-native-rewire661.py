"""Compile both consumers of the fixed shared construction header.

Reuse accepted507 compiler/link/dependency mechanisms and 94 objects.
Only private output paths and the explicitly published TU are new. No cache,
SDK, retained object or runtime used by a live task may be modified.
"""
from contextlib import ExitStack
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import traceback
import importlib.util
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer661-source-01'
spec=importlib.util.spec_from_file_location('attachment661_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_attachment661_engineering_codegen' and P['node']=='AQUA3060' and
    P['compiler_allowed'] is P['link_allowed'] is True and
    P['test_bodies_allowed'] is P['scientific_retry_allowed'] is P['new_claims_allowed'] is False and
    P['maximum_output_bytes']==4*1024**3 and P['controlled_own_vctip_retirement_allowed'] is True and
    P['limits']==dict(memory_bytes=6*1024**3,maximum_processes=16,maximum_wall_seconds=7200),
    'explicit_engineering_codegen_only')
ctx=support.PeerControl(661,Path(__file__),P,source_files=11)
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
OUT=D/'Reviews/p8-attachment661-build-01'
PREVIOUS=D/'Reviews/p8-scientific489-build-01'
ACCEPTED=D/'Reviews/p8-retained490-link-01'
TEST='Tests/Integration/Libraries/Test_PulseLib_AxoneP8ScientificTrainCal.cpp'
EVALUATION='Tests/Integration/Libraries/Test_PulseLib_AxoneP8ScientificEvaluation.cpp'
TUS={'traincal':TEST,'evaluation':EVALUATION}
HEADERS=['Tests/Integration/Support/AxoneP8ScientificModel.h','Tests/Integration/Support/AxoneP8ScientificFiles.h']
IDS=['AxoneP8ScientificTrainCal.BuildsSymmetricM4ArborWithoutCalculations',
     'AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration',
     'AxoneP8ScientificTrainCal.DiagnosesManagedControllerAttachmentWithoutCalculations',
     'AxoneP8ScientificTrainCal.ContinuesCalibrationFromIndependentlyReadTrainingWithoutTrain',
     'AxoneP8ScientificEvaluation.ImportsFrozenModelAndCapturesDeclaredPhases']
MIB,GIB=1024**2,1024**3
need,record,read,load=support.need,support.record,support.read,support.load


def blob(commit,name):return ctx.blob(ctx.receiver,commit,name)


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    need(len(raw)<=8*MIB and Path(path).parent==OUT,'engineering661_own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)


def build(own,policy,old,retained,prior,p,base,state):
    sys.path[:0]=[str(prior.OLD),str(SDK)]
    from native_test_extension import deploy_runtime_assets,run_command,resource_admission,saved_compiler_environment
    completion=load('attachment661_completion',OWN/'owned_compiler_completion.py')
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    helper=load('P8_codegen507_qualified394',prior.OLD/'qualified_compile394.py');helper.OUT=OUT
    before=source_closure(SDK);need(before['root']['head']==p['compiled_base_root'] and
        all(before[k]['head']==value for k,value in p['compiled_submodule_heads'].items()),'same_base_sdk')
    admission=resource_admission(OUT);old_index=read(ACCEPTED/'materialized-source.json',8*MIB)
    need(len(old_index)==647,'all647_retained_sources');scope=OUT/'source';scope.mkdir();materialized={};originals={}
    for name,ref in old_index.items():
        relative=Path(name);need(not relative.is_absolute() and '..' not in relative.parts,'source_path')
        original=PREVIOUS/'source'/relative;need(record(original)==ref,'immutable489_source_bytes');originals[str(original)]=ref
        target=scope/relative;target.parent.mkdir(parents=True,exist_ok=True)
        if name in set(TUS.values())|set(HEADERS):
            raw=blob(own['root_commit'],name)
            with target.open('xb') as stream:stream.write(raw)
        else:shutil.copyfile(original,target);need(record(target)==ref,'unchanged_source_copy')
        materialized[name]=record(target)
    need(all((scope/name).read_bytes()==blob(own['root_commit'],name) for name in HEADERS),'exact_current_shared_headers')
    need((scope/HEADERS[0]).read_bytes()!=(PREVIOUS/'source'/HEADERS[0]).read_bytes(),'genuinely_changed_builder_header')
    save(OUT/'materialized-source.json',materialized);save(OUT/'retained-source-inputs.json',originals)
    plan=read(PREVIOUS/'build-plan.json',8*MIB);objects=list(plan['object_inputs']);need(len(objects)==len(set(objects))==96,'original96_objects')
    need(objects[-2:]==[str(PREVIOUS/'traincal.obj'),str(PREVIOUS/'evaluation.obj')],'replace_both_shared_header_consumers')
    new_objects={stem:OUT/(stem+'.obj') for stem in TUS}
    objects[-2:]=[str(new_objects[stem]) for stem in TUS]
    carried={path:record(path) for path in objects[:-2]}
    need(len(carried)==94 and all(carried[name]==ref for name,ref in plan['carried_object_records'].items()),'all94_carried_objects')
    need(str(PREVIOUS/'evaluation.obj') not in objects,'old_Evaluation_OBJ_cannot_consume_new_header')
    for row in base['compiled_objects'].values():need(carried[row['object']['path']]=={k:row['object'][k] for k in ('bytes','sha256')},'accepted442_new_objects')
    dependencies=prior.bound(p['carried394_inputs'])['dependencies'];old_headers=read(ACCEPTED/'consumed-header-inputs.json',8*MIB)
    need(all(record(path)==ref for path,ref in {**dependencies,**old_headers}.items()),'retained_dependencies')
    build_dir=Path(p['build']);build_inputs={str(f):record(f) for f in (build_dir/'CMakeCache.txt',build_dir/'build.ninja')}
    compiler=Path(p['compiler']);need(record(compiler)==p['compiler_record'],'same_toolchain')
    selected,wanted=helper.templates(build_dir,compiler);templates=prior.bound(p['carried394_templates'])
    need(selected==templates['commands'] and record(build_dir/'CMakeCache.txt')==templates['cache_record'],'same_compiler_templates')
    commands={}
    for stem,name in TUS.items():
        command=helper.compile_arguments(selected['native'],wanted['native'],scope/name,scope,new_objects[stem],'native',p)
        replacements={'/Fd'+str(OUT/'native.pdb'):'/Fd'+str(OUT/(stem+'.pdb')),
                      str(OUT/'native-dependencies.json'):str(OUT/(stem+'-dependencies.json'))}
        need(all(command.count(value)==1 for value in replacements),'separate_owned_TU_diagnostic_outputs')
        commands[stem]=[replacements.get(value,value) for value in command]
    runtime=OUT/'runtime';runtime.mkdir();(OUT/'link').mkdir();link=list(plan['link_arguments']);changes=set()
    for i,value in enumerate(link):
        if value=='--intdir='+str(PREVIOUS/'link'):link[i]='--intdir='+str(OUT/'link');changes.add('intdir')
        elif value=='@'+str(PREVIOUS/'link-inputs.rsp'):link[i]='@'+str(OUT/'link-inputs.rsp');changes.add('response')
        else:
            for prefix,destination in (('/out:',runtime/'Test_PulseLib_StorageComponents.exe'),('/pdb:',OUT/'extension.pdb'),('/implib:',OUT/'extension.lib')):
                if value.lower().startswith(prefix):link[i]=prefix+str(destination);changes.add(prefix)
    need(changes=={'intdir','response','/out:','/pdb:','/implib:'},'owned_link_outputs')
    save(OUT/'build-plan.json',dict(compile_arguments=commands,link_arguments=link,object_inputs=objects,
        library_arguments=plan['library_arguments'],carried_object_records=carried,reused_Evaluation489_objects=0,
        new_codegen_units=2,old_objects_recompiled=False,frozen_cache_reconfigured=False,models_allowed=False))
    consumed={};object_records={}
    with completion.completion_scope(ctx,support,OUT,p['compiler'],timeout_seconds=p['compiler_auxiliary_wait_seconds']) as auxiliary:
        environment=saved_compiler_environment(p['compiler_environment_record'],compiler,OUT)
        for stem,name in TUS.items():
            state['compiler_executed']=True;compiled=run_command(commands[stem],OUT,'compile-'+stem,environment,OUT)
            save(OUT/(stem+'-compile-result.json'),compiled)
            need(compiled['returncode']==0 and new_objects[stem].is_file(),'changed_'+stem+'_compile_failed')
            object_records[stem]=dict(source=dict(path=str(scope/name),**record(scope/name)),
                object=dict(path=str(new_objects[stem]),**record(new_objects[stem])),compile_result=compiled,compiler=record(compiler))
            save(OUT/(stem+'-object.json'),object_records[stem]);state['successful_new_OBJ_saved']=True
            state['successful_new_objects']=list(object_records)
            external=[Path(value).resolve(strict=True) for value in p['external_header_roots']]
            current_headers={}
            with ExitStack() as stack:helper.actual_headers(stem,scope/name,scope,materialized,before,external,stack,{},current_headers)
            save(OUT/(stem+'-consumed-header-inputs.json'),current_headers)
            for path,ref in current_headers.items():
                need(path not in consumed or consumed[path]==ref,'same_header_in_both_current_TUs');consumed[path]=ref
        save(OUT/'consumed-header-inputs.json',consumed)
        (OUT/'link-inputs.rsp').write_text(subprocess.list2cmdline(objects+plan['library_arguments'])+'\n',encoding='utf-8')
        linked=run_command(link,OUT,'link',environment,OUT);save(OUT/'link-result.json',linked)
        exe=runtime/'Test_PulseLib_StorageComponents.exe';need(linked['returncode']==0 and exe.is_file(),'changed_TU_link_failed')
        save(OUT/'linked-executable.json',dict(executable=dict(path=str(exe),**record(exe)),test_bodies_executed=False));state['new_executable_linked']=True
        deployed=deploy_runtime_assets(ACCEPTED/'runtime',runtime)
        listed=run_command([str(exe),'--gtest_list_tests','--gtest_filter='+':'.join(IDS)],OUT,'linked-tests',environment,runtime)
        save(OUT/'linked-tests-result.json',listed);need(listed['returncode']==0,'list_required_test_ids')
        observed,suite=[],None
        for line in (OUT/'linked-tests.stdout.log').read_text(encoding='utf-8-sig').splitlines():
            if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*\.',line.strip()) and not line.startswith(' '):suite=line.strip()[:-1]
            elif line.startswith('  ') and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',line.strip()):
                need(suite is not None,'listed_suite');observed.append(suite+'.'+line.strip())
        need(observed==IDS,'exact_five_test_ids');save(OUT/'linked-inventory.json',dict(test_ids=observed,test_bodies_executed=False))
    for collection in (originals,carried,dependencies,old_headers,consumed,deployed,build_inputs):
        need(all(record(path)==ref for path,ref in collection.items()),'retained_or_runtime_input_changed')
    need(all(record(scope/name)==ref for name,ref in materialized.items()) and source_closure(SDK)==before,'source_changed')
    need(sum(path.stat().st_size for path in OUT.rglob('*') if path.is_file())<=policy['maximum_output_bytes'],'whole_output_budget')
    return dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],compiled_source_root=own['root_commit'],
        compiled_basis_root=base['producer_root'],compiled_basis_pulse=base['pulse_commit'],compiled_units=2,carried442_objects=94,
        reused_Evaluation489_objects=0,source_files=647,compiled_source_scope=str(scope),old_objects_recompiled=False,new_executable_linked=True,
        executable=dict(path=str(exe),**record(exe)),compiled_objects=object_records,
        base_sdk_unchanged=True,carried_inputs_unchanged=True,consumed_headers_rechecked=True,initial_resource_admission=admission,
        test_bodies_executed=False,models_executed=False,full_P8_accepted=False,linked_required_tests=5,auxiliary=auxiliary)


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,
        successful_new_OBJ_saved=False,new_executable_linked=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        previous=C/'p8-codegen507-source-01/compile-cal-continuation507.py'
        need(previous.read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],
             'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-codegen507/compile-cal-continuation507.py'),
             'actual_unchanged_qualified507_builder')
        accepted=load('attachment661_previous507',previous)
        _,_,old,retained,prior,p,base=accepted.initialize()
        state.update(build(own,P,old,retained,prior,p,base,state))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;support.save(ctx.out/'verification.json',state)
    if OUT.is_dir() and not (OUT/'verification.json').exists():save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())


