"""Compile one numerical control with fixed headers, retain all96 audited663 objects."""
from contextlib import ExitStack
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer668-source-01';SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
spec=importlib.util.spec_from_file_location('control668_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json');GIB,MIB=1024**3,1024**2
support.need(P['kind']=='axone_P8_fixed_header_numerical668_codegen' and P['node']=='AQUA3060' and
    P['new_codegen_units']==1 and P['retained_objects']==96 and P['compiler_allowed'] is P['link_allowed'] is True and
    P['test_bodies_allowed'] is P['scientific_retry_allowed'] is False and P['maximum_output_bytes']==4*GIB and
    P['limits']==dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=7200),'finite668_single_added_TU')
ctx=support.PeerControl(668,Path(__file__),P,source_files=11)
OUT=D/'Reviews/p8-fixed-header668-control-build-01'
BUILD=D/'Reviews/p8-native-rewire663-link-01';SOURCE=D/'Reviews/p8-attachment661-build-01'
ADMISSION=D/'Reviews/p8-dependency664-runtime-admission-01'
TEST='Tests/Integration/Libraries/Test_PulseLib_AxoneP8PeerNumericalControl.cpp'
HEADERS=['Tests/Integration/Support/AxoneP8ScientificModel.h','Tests/Integration/Support/AxoneP8ScientificFiles.h']
ID='AxoneP8PeerNumericalControl.ImportsAcceptedFrozenModelAndCapturesFirstTargetWithoutTraining'
need,read,record,load=support.need,support.read,support.record,support.load


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    need(len(raw)<=8*MIB and Path(path).parent==OUT,'own668_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)


def build(own,state):
    for stage,receipt in ((664,'p8-admission664'),(667,'p8-closed667')):
        directory=C/('p8-peer'+str(stage)+'-aqua3060-01')
        for name in ('verification.json','owner.json'):
            need((directory/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                'Docs/StructTrain/AxoneTimeLearner/Attempts/'+receipt+'/'+name),'exact_closed_'+str(stage))
        need(read(directory/'verification.json')['complete'] is True and support.natural(read(directory/'owner.json')),'positive_closed_'+str(stage))
    proof=read(ADMISSION/'verification.json');ref=proof['protected_inputs']
    need(record(ref['path'])=={k:ref[k] for k in ('bytes','sha256')},'audited664_protected_index')
    protected=read(ref['path'],8*MIB)
    need(all(record(path)==row for path,row in protected.items()),'all664_source_header_object_assets_unchanged')
    previous=C/'p8-codegen507-source-01/compile-cal-continuation507.py'
    need(previous.read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-codegen507/compile-cal-continuation507.py'),'same507_compiler_basis')
    _,_,old,retained,prior,p,base=load('control668_qualified507',previous).initialize()
    sys.path[:0]=[str(prior.OLD),str(SDK)]
    from native_test_extension import deploy_runtime_assets,run_command,resource_admission,saved_compiler_environment
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    helper=load('control668_headers394',prior.OLD/'qualified_compile394.py');helper.OUT=OUT
    completion=load('control668_completion',OWN/'owned_compiler_completion.py')
    before=source_closure(SDK);need(before['root']['head']==p['compiled_base_root'],'same_sdk')
    admission=resource_admission(OUT);scope=OUT/'source';scope.mkdir();index=read(SOURCE/'materialized-source.json',8*MIB)
    need(len(index)==647 and TEST not in index,'exact647_fixed_baseline')
    materialized={};originals={}
    for name,row in index.items():
        rel=Path(name);need(not rel.is_absolute() and '..' not in rel.parts,'relative_source')
        original=SOURCE/'source'/rel;need(record(original)==row,'source661_unchanged');originals[str(original)]=row
        target=scope/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(original,target)
        need(record(target)==row,'source_copy_exact');materialized[name]=row
    for name in HEADERS:need((scope/name).read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],name),'same_current_fixed_header')
    source=scope/TEST
    with source.open('xb') as stream:stream.write(ctx.blob(ctx.receiver,own['root_commit'],TEST))
    materialized[TEST]=record(source);save(OUT/'materialized-source.json',materialized);save(OUT/'retained-source-inputs.json',originals)
    plan=read(BUILD/'build-plan.json',8*MIB);objects=list(plan['object_inputs'])
    need(len(objects)==len(set(objects))==96 and objects[-2:]==[str(SOURCE/'traincal.obj'),str(SOURCE/'evaluation.obj')],'all96_fixed_objects')
    carried={path:record(path) for path in objects};need(all(path in protected and protected[path]==row for path,row in carried.items()),'all_objects_audited664')
    newobj=OUT/'peercontrol.obj';objects.append(str(newobj));compiler=Path(p['compiler']);need(record(compiler)==p['compiler_record'],'same_toolchain')
    selected,wanted=helper.templates(Path(p['build']),compiler);templates=prior.bound(p['carried394_templates'])
    need(selected==templates['commands'] and record(Path(p['build'])/'CMakeCache.txt')==templates['cache_record'],'same_compile_templates')
    command=helper.compile_arguments(selected['native'],wanted['native'],source,scope,newobj,'native',p)
    need(command.count(str(OUT/'native-dependencies.json'))==1,'one_native_dependency_output')
    command=[str(OUT/'peercontrol-dependencies.json') if v==str(OUT/'native-dependencies.json') else v for v in command]
    runtime=OUT/'runtime';runtime.mkdir();(OUT/'link').mkdir();link=list(plan['link_arguments']);changes=set()
    for i,value in enumerate(link):
        if value=='--intdir='+str(BUILD/'link'):link[i]='--intdir='+str(OUT/'link');changes.add('intdir')
        elif value=='@'+str(BUILD/'link-inputs.rsp'):link[i]='@'+str(OUT/'link-inputs.rsp');changes.add('response')
        else:
            for prefix,destination in (('/out:',runtime/'Test_PulseLib_StorageComponents.exe'),('/pdb:',OUT/'extension.pdb'),('/implib:',OUT/'extension.lib')):
                if value.lower().startswith(prefix):link[i]=prefix+str(destination);changes.add(prefix)
    need(changes=={'intdir','response','/out:','/pdb:','/implib:'},'only_owned_link_outputs')
    save(OUT/'build-plan.json',dict(compile_arguments={'peercontrol':command},link_arguments=link,object_inputs=objects,
        library_arguments=plan['library_arguments'],carried_object_records=carried,new_codegen_units=1,declared_compiled_TU_count=1,
        retained_fixed661_units=2,retained_source_root='92569735dd2b294dddeb16a07c61b19a9890610a',new_source_root=own['root_commit'],models_allowed=False))
    consumed={}
    with completion.completion_scope(ctx,support,OUT,compiler,timeout_seconds=p['compiler_auxiliary_wait_seconds']) as auxiliary:
        environment=saved_compiler_environment(p['compiler_environment_record'],compiler,OUT)
        state['compiler_executed']=True;compiled=run_command(command,OUT,'compile-peercontrol',environment,OUT)
        save(OUT/'peercontrol-compile-result.json',compiled);need(compiled['returncode']==0 and newobj.is_file(),'peercontrol_compile_success')
        obj=dict(source=support.ref(source),object=support.ref(newobj),compile_result=compiled,compiler=record(compiler))
        save(OUT/'peercontrol-object.json',obj);state['successful_new_OBJ_saved']=True
        external=[Path(v).resolve(strict=True) for v in p['external_header_roots']]
        with ExitStack() as stack:helper.actual_headers('peercontrol',source,scope,materialized,before,external,stack,{},consumed)
        need(all(str((scope/h).resolve()) in consumed for h in HEADERS),'control_consumed_both_current_headers')
        save(OUT/'consumed-header-inputs.json',consumed)
        (OUT/'link-inputs.rsp').write_text(subprocess.list2cmdline(objects+plan['library_arguments'])+'\n',encoding='utf-8')
        linked=run_command(link,OUT,'link',environment,OUT);save(OUT/'link-result.json',linked)
        exe=runtime/'Test_PulseLib_StorageComponents.exe';need(linked['returncode']==0 and exe.is_file(),'control_link_success')
        save(OUT/'linked-executable.json',dict(executable=support.ref(exe),test_bodies_executed=False));state['new_executable_linked']=True
        assets=deploy_runtime_assets(BUILD/'runtime',runtime)
        listed=run_command([str(exe),'--gtest_list_tests','--gtest_filter='+ID],OUT,'linked-tests',environment,runtime)
        save(OUT/'linked-tests-result.json',listed);need(listed['returncode']==0,'control_ID_listing')
        observed=[];suite=None
        for line in (OUT/'linked-tests.stdout.log').read_text(encoding='utf-8-sig').splitlines():
            if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*\.',line.strip()) and not line.startswith(' '):suite=line.strip()[:-1]
            elif line.startswith('  ') and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',line.strip()):observed.append(suite+'.'+line.strip())
        need(observed==[ID],'exact_control_ID_no_bodies');save(OUT/'linked-inventory.json',dict(test_ids=observed,test_bodies_executed=False))
    for collection in (protected,originals,carried,consumed,assets):need(all(record(path)==row for path,row in collection.items()),'inputs_unchanged')
    need(source_closure(SDK)==before and all(record(scope/name)==row for name,row in materialized.items()),'source_and_sdk_unchanged')
    need(sum(path.stat().st_size for path in OUT.rglob('*') if path.is_file())<=P['maximum_output_bytes'],'finite_output')
    return dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],source_files=648,compiled_units=1,
        retained_objects=96,retained_fixed661_units=2,compiled_object=obj,executable=support.ref(exe),auxiliary=auxiliary,
        numerical_equivalence_attested=False,scientific_runtime_admitted=False,full_P8_accepted=False,
        old_objects_recompiled=False,initial_resource_admission=admission)


def worker():
    state=dict(complete=False,compiler_executed=False,successful_new_OBJ_saved=False,new_executable_linked=False,Native_bodies_executed=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False);state.update(build(own,state))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;support.save(ctx.out/'verification.json',state)
    if OUT.is_dir():save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())