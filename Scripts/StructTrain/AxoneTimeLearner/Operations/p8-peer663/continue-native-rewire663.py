"""Read both saved661 OBJ, finish header audit and link; never rerun codegen."""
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
OWN=C/'p8-peer663-source-01';SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
spec=importlib.util.spec_from_file_location('link663_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_saved661_objects663_header_and_link' and P['node']=='AQUA3060' and
    P['compiler_allowed'] is P['test_bodies_allowed'] is P['scientific_retry_allowed'] is False and
    P['link_allowed'] is True and P['new_codegen_units']==0 and P['saved661_objects']==2 and
    P['limits']==dict(memory_bytes=6*1024**3,maximum_processes=16,maximum_wall_seconds=3600),'finite663_no_codegen')
ctx=support.PeerControl(663,Path(__file__),P,source_files=8)
BUILD=D/'Reviews/p8-attachment661-build-01';OUT=D/'Reviews/p8-native-rewire663-link-01'
ACCEPTED=D/'Reviews/p8-retained490-link-01'
MIB=1024**2
need,record,read,load=support.need,support.record,support.read,support.load


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    need(len(raw)<=8*MIB and Path(path).parent==OUT,'own663_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)


def execute(own):
    protected={};raw='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-closed661662/'
    for stage in (661,662):
        directory=C/('p8-peer'+str(stage)+'-aqua3060-01')
        for name in ('verification.json','owner.json'):
            path=directory/name
            need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],raw+str(stage)+'-'+name),'actual_closed661662_Git_receipt')
            protected[str(path)]=record(path)
    failed=read(C/'p8-peer661-aqua3060-01/verification.json');closed=read(C/'p8-peer661-aqua3060-01/owner.json')
    need(failed['complete'] is False and failed['successful_new_objects']==['traincal','evaluation'] and
        failed['new_executable_linked'] is False and 'FileExistsError' in failed['error'] and
        'git-headers-Rdk.stderr.log' in failed['error'] and closed['all_processes_closed'] is True and
        closed['descendants_terminated'] is False and closed['returncode']==1 and
        closed['process_times']['creation_filetime']=='134414981495403169','closed661_metadata_refusal_after_both_OBJ')
    auxiliary=read(C/'p8-peer662-aqua3060-01/verification.json')
    need(auxiliary['complete'] is auxiliary['controlled_auxiliary_termination'] is True and
        auxiliary['retirement']['identity']['creation_filetime']=='134414981779059526' and
        auxiliary['original_worker_terminated'] is auxiliary['scientific_process_modified'] is False and
        support.natural(read(C/'p8-peer662-aqua3060-01/owner.json')),'explicit662_auxiliary_exit')
    previous=C/'p8-codegen507-source-01/compile-cal-continuation507.py'
    need(previous.read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-codegen507/compile-cal-continuation507.py'),'unchanged507_basis')
    _,_,old,retained,prior,p,base=load('link663_qualified507',previous).initialize()
    source=C/'p8-peer661-source-01/compile-native-rewire661.py'
    need(source.read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-peer661/compile-native-rewire661.py'),'exact661_compilation_body')
    compiled=load('link663_compiled661',source)
    sys.path[:0]=[str(prior.OLD),str(SDK)]
    from native_test_extension import deploy_runtime_assets,run_command,resource_admission,saved_compiler_environment
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    before=source_closure(SDK);need(before['root']['head']==p['compiled_base_root'],'unchanged_base_SDK')
    admission=resource_admission(OUT);scope=BUILD/'source';materialized=read(BUILD/'materialized-source.json',8*MIB)
    need(len(materialized)==647,'all661_materialized_sources')
    for name,ref in materialized.items():
        need(not Path(name).is_absolute() and '..' not in Path(name).parts and record(scope/name)==ref,'immutable661_source_scope')
        protected[str(scope/name)]=ref
    plan=read(BUILD/'build-plan.json');objects=plan['object_inputs']
    need(len(objects)==len(set(objects))==96 and len(plan['carried_object_records'])==94 and
        objects[-2:]==[str(BUILD/'traincal.obj'),str(BUILD/'evaluation.obj')] and plan['new_codegen_units']==2,
        'exact96_objects_with_both_new661_TUs')
    for path,ref in plan['carried_object_records'].items():need(record(path)==ref,'all94_carried_objects');protected[path]=ref
    object_records={}
    for stem,name in compiled.TUS.items():
        row=read(BUILD/(stem+'-object.json'));need(row['compile_result']==read(BUILD/(stem+'-compile-result.json')) and
            row['compile_result']['returncode']==0 and row['source']['path']==str(scope/name),'actual661_successful_compile')
        for ref in (row['object'],row['source']):
            expected={k:ref[k] for k in ('bytes','sha256')};need(record(ref['path'])==expected,'saved661_OBJ_and_source');protected[ref['path']]=expected
        object_records[stem]=row
        for suffix in ('-object.json','-compile-result.json','-dependencies.json'):
            shutil.copyfile(BUILD/(stem+suffix),OUT/(stem+suffix))
    helper=load('link663_headers394',prior.OLD/'qualified_compile394.py');helper.OUT=OUT
    headers={};external=[Path(path).resolve(strict=True) for path in p['external_header_roots']]
    # One shared ExitStack/readers cache for BOTH TUs. No second exclusive
    # open of git-headers-Rdk.stderr.log and no overwrite of retained661 logs.
    with ExitStack() as stack:
        readers={}
        for stem,name in compiled.TUS.items():
            current={};helper.actual_headers(stem,scope/name,scope,materialized,before,external,stack,readers,current)
            save(OUT/(stem+'-consumed-header-inputs.json'),current)
            for path,ref in current.items():need(path not in headers or headers[path]==ref,'same_header_bytes_in_both_TUs');headers[path]=ref
    save(OUT/'consumed-header-inputs.json',headers);protected.update(headers)
    compiler=Path(p['compiler']);need(record(compiler)==p['compiler_record'],'same661_compiler_toolchain')
    link=list(plan['link_arguments']);changes=set();runtime=OUT/'runtime';runtime.mkdir();(OUT/'link').mkdir()
    for i,value in enumerate(link):
        if value=='--intdir='+str(BUILD/'link'):link[i]='--intdir='+str(OUT/'link');changes.add('intdir')
        elif value=='@'+str(BUILD/'link-inputs.rsp'):link[i]='@'+str(OUT/'link-inputs.rsp');changes.add('response')
        else:
            for prefix,destination in (('/out:',runtime/'Test_PulseLib_StorageComponents.exe'),('/pdb:',OUT/'extension.pdb'),('/implib:',OUT/'extension.lib')):
                if value.lower().startswith(prefix):link[i]=prefix+str(destination);changes.add(prefix)
    need(changes=={'intdir','response','/out:','/pdb:','/implib:'},'only_owned_new_link_outputs')
    save(OUT/'build-plan.json',dict(compile_arguments=plan['compile_arguments'],link_arguments=link,object_inputs=objects,
        library_arguments=plan['library_arguments'],carried_object_records=plan['carried_object_records'],new_codegen_units=0,
        declared_compiled_TU_count=2,compiled_source_root='92569735dd2b294dddeb16a07c61b19a9890610a',
        reused_successful661_objects=2,old_objects_recompiled=False,compiler_executed=False))
    completion=load('link663_completion',OWN/'owned_compiler_completion.py')
    with completion.completion_scope(ctx,support,OUT,compiler,timeout_seconds=p['compiler_auxiliary_wait_seconds']) as auxiliary_state:
        environment=saved_compiler_environment(p['compiler_environment_record'],compiler,OUT)
        (OUT/'link-inputs.rsp').write_text(subprocess.list2cmdline(objects+plan['library_arguments'])+'\n',encoding='utf-8')
        linked=run_command(link,OUT,'link',environment,OUT);save(OUT/'link-result.json',linked)
        exe=runtime/'Test_PulseLib_StorageComponents.exe';need(linked['returncode']==0 and exe.is_file(),'saved_OBJ_link_succeeded')
        save(OUT/'linked-executable.json',dict(executable=dict(path=str(exe),**record(exe)),test_bodies_executed=False))
        assets=deploy_runtime_assets(ACCEPTED/'runtime',runtime)
        listed=run_command([str(exe),'--gtest_list_tests','--gtest_filter='+':'.join(compiled.IDS)],OUT,'linked-tests',environment,runtime)
        save(OUT/'linked-tests-result.json',listed);need(listed['returncode']==0,'listed_five_engineering_and_scientific_entries')
        observed=[];suite=None
        for line in (OUT/'linked-tests.stdout.log').read_text(encoding='utf-8-sig').splitlines():
            if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*\.',line.strip()) and not line.startswith(' '):suite=line.strip()[:-1]
            elif line.startswith('  ') and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',line.strip()):observed.append(suite+'.'+line.strip())
        need(observed==compiled.IDS,'exact_five_ids_no_test_bodies');save(OUT/'linked-inventory.json',dict(test_ids=observed,test_bodies_executed=False))
    need(source_closure(SDK)==before and all(record(path)==ref for path,ref in {**protected,**assets}.items()),'all_old_inputs_and_SDK_unchanged')
    need(sum(path.stat().st_size for path in OUT.rglob('*') if path.is_file())<=4*1024**3,'finite663_link_primary')
    return dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],compiler_executed=False,
        new_codegen_units=0,reused_successful661_objects=2,compiled_objects=object_records,carried_objects=94,
        compiled_source_root='92569735dd2b294dddeb16a07c61b19a9890610a',compiled_source_scope=str(scope),
        executable=support.ref(exe),auxiliary=auxiliary_state,original661_inputs_unchanged=True,base_sdk_unchanged=True,
        test_bodies_executed=False,models_executed=False,scientific_runtime_admitted=False,full_P8_accepted=False,
        initial_resource_admission=admission)


def worker():
    value=dict(complete=False,finished=False,compiler_executed=False,Native_bodies_executed=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False);value.update(execute(own))
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
