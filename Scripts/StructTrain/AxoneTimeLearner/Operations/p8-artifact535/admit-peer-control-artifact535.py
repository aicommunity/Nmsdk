"""Read the closed534 compile/link and admit a separate control runtime.

No compiler, executable invocation, Native or models. Numerical equivalence
and actual peer control remain future operations, never inferred from this.
"""
import ast
from contextlib import ExitStack
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=C.parent/'nmsdk-axone-timelearner'
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
OLD=C.parent/'nmsdk-axone-sdks/686dbaf1'
OWN=C/'p8-artifact535-source-01'
OUT=D/'Reviews/p8-peer-control535-artifact-01'
JOB=C/'p8-artifact535-job-01'
BUILD=D/'Reviews/p8-peer-numerical534-build-01'
BUILD_JOB=C/'p8-codegen534-job-01'
SOURCE534='1dd827d41ef418036794b2ff43093294a7193195'
BIN534='1228e2865417ded517227042129527a95609aad8'
SOURCE507='7b1fb7cf99e6b243780e16aa1d9d0dc284d788f3'
BASE=D/'Reviews/p8-cal-continuation507-build-01'
ARTIFACT508=D/'Reviews/p8-cal-runtime508-artifact-01'
RUNTIME519=D/'Reviews/p8-longwall-runtime519-01'
TEST='Tests/Integration/Libraries/Test_PulseLib_AxoneP8PeerNumericalControl.cpp'
ID='AxoneP8PeerNumericalControl.ImportsAcceptedFrozenModelAndCapturesFirstTargetWithoutTraining'
FP519='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
MIB,GIB=1024**2,1024**3


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_artifact535_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_artifact535_'+reason)


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=8*MIB and Path(path).parent==OUT,'own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)
    return ref(path)


def declaration():
    helper.declaration();need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_artifact535_source' and len(own['files'])==2,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes');ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and p==dict(
        kind='axone_P8_peer_control535_artifact',schema_version=1,actual_build_root=SOURCE534,retained_source_root=SOURCE507,
        compiler_allowed=False,executable_invocation_allowed=False,Native_allowed=False,models_allowed=False,
        numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False,
        expected_objects=97,expected_retained_objects=96,expected_sources=648,expected_ID=ID,
        expected_build_actor=dict(pid=2332,creation_filetime='134414119132389874',job='Local\\AxoneWorker-93a55d12-36e2-4e50-a100-756ca01d61ad'),
        maximum_build_wait_seconds=7200,limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=10800)),'published_scope')
    path=C/'p8-codegen534-source-01/compile-peer-numerical-control534.py'
    need(path.read_bytes()==blob(SOURCE534,'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-codegen534/compile-peer-numerical-control534.py'),
        'actual534_source');parent=load('P8_artifact535_parent534',path);context=parent.initialize()
    need(context[0]['root_commit']==SOURCE534 and context[0]['bin_commit']==BIN534,'actual534_commit_pair')
    return own,p,context


def closed_build(policy):
    identity=read(BUILD_JOB/'owned-process.json');expected=policy['expected_build_actor']
    need(identity['pid']==expected['pid'] and identity['creation_filetime']==expected['creation_filetime'] and
        identity['job_name']==expected['job'] and identity['suspended_until_limits_applied'] is True,'actual_build_identity')
    deadline=time.monotonic()+policy['maximum_build_wait_seconds']
    while not (BUILD/'owner.json').is_file():
        need(time.monotonic()<deadline,'whole_build_wait_exhausted_no_recompile_authority');time.sleep(5)
    owner=read(BUILD/'owner.json');closed=read(BUILD_JOB/'result.json');request=read(BUILD_JOB/'request.json')
    need(owner==closed and natural(closed) and closed['process_times']['creation_filetime']==expected['creation_filetime'] and
        int(closed['process_times']['exit_filetime'])>int(expected['creation_filetime']) and
        closed['job_name']==request['job_name']==expected['job'] and request['memory_bytes']==6*GIB and
        request['maximum_processes']==16 and request['maximum_wall_seconds']==7200,'exact_natural_closed534')
    for name in ('limits-before-exec.json','limits-after.json'):
        value=read(BUILD_JOB/name);need(value['flags']==8712 and value['memory_bytes']==6*GIB and
            value['maximum_processes']==16 and value['peak_job_memory_bytes']<=6*GIB,'actual_compiler_Job_limits')
    return closed


def audit(own,policy,context):
    closed=closed_build(policy)
    _,_,context507=context;_,_,old490,retained,prior,p,base=context507
    sys.path[:0]=[str(SDK),str(prior.OLD)]
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    before=source_closure(SDK);old_closure=source_closure(OLD)
    old=read(RUNTIME519/'runtime.json');need(record(RUNTIME519/'runtime.json')==dict(bytes=16368,
        sha256='ff1be4cd886b7d9f4dfc6925dde37a65396b7bd7c5db875345565fa0f939fc80') and
        old['runtime_fingerprint']==FP519 and old['source_closure']==before and len(before)==8,'exact_scientific_basis519')
    verify_runtime(old);proof=read(BUILD/'verification.json')
    need(proof['complete'] is proof['finished'] is proof['compiler_executed'] is proof['successful_new_OBJ_saved'] is proof['new_executable_linked'] is True and
        proof['producer_root']==SOURCE534 and proof['producer_bin']==BIN534 and proof['compiled_units']==1 and proof['retained507_objects']==96 and
        proof['source_files']==648 and proof['retained_source_root']==SOURCE507 and proof['new_source_root']==SOURCE534 and
        proof['old_objects_recompiled'] is proof['models_executed'] is proof['test_bodies_executed'] is proof['numerical_equivalence_attested'] is False,
        'actual534_complete_compile_and_link_scope')
    protected={str(BUILD/'verification.json'):record(BUILD/'verification.json'),str(BUILD/'owner.json'):record(BUILD/'owner.json')}
    for name in ('materialized-source.json','retained-source-inputs.json','protected-scientific-runtime.json','build-plan.json',
        'peer-numerical-object.json','peer-numerical-compile-result.json','native-dependencies.json','consumed-header-inputs.json',
        'native-consumed-headers.json','link-inputs.rsp','link-result.json','linked-executable.json','linked-inventory.json',
        'linked-tests-result.json','linked-tests.stdout.log','compiler-auxiliary-lifecycle.json'):
        protected[str(BUILD/name)]=record(BUILD/name)
    for name in ('result.json','owned-process.json','request.json','limits-before-exec.json','limits-after.json'):
        protected[str(BUILD_JOB/name)]=record(BUILD_JOB/name)
    original=read(BASE/'materialized-source.json',8*MIB);materialized=read(BUILD/'materialized-source.json',8*MIB)
    need(len(original)==647 and len(materialized)==648 and set(materialized)==set(original)|{TEST} and
        all(materialized[k]==v for k,v in original.items()),'exact647_retained_plus_one_added_source')
    for name,row in materialized.items():
        path=BUILD/'source'/name;need(record(path)==row,'actual_materialized_source');protected[str(path)]=row
        if name==TEST:need(path.read_bytes()==blob(SOURCE534,TEST),'new_CPP_Git_bytes')
        else:need(record(BASE/'source'/name)==row,'retained507_source_bytes')
    inherited_ref=read(ARTIFACT508/'verification.json')['protected_inputs']
    need(record(inherited_ref['path'])=={k:inherited_ref[k] for k in ('bytes','sha256')},'exact508_protected_index')
    inherited=read(inherited_ref['path'],8*MIB)
    for path,row in inherited.items():need(record(path)==row,'unchanged508_source_objects_headers_dependencies');protected[path]=row
    plan=read(BUILD/'build-plan.json',8*MIB);old_plan=read(BASE/'build-plan.json',8*MIB);objects=plan['object_inputs']
    need(len(objects)==len(set(objects))==97 and objects[:-1]==old_plan['object_inputs'] and objects[-1]==str(BUILD/'peer-numerical.obj') and
        len(plan['carried_object_records'])==96 and set(plan['carried_object_records'])==set(objects[:-1]) and
        plan['new_codegen_units']==1 and plan['old_objects_recompiled'] is False,'exact97_objects_no_repeated_codegen')
    for path,row in plan['carried_object_records'].items():need(record(path)==row,'all96_actual_retained_objects');protected[path]=row
    fresh=read(BUILD/'peer-numerical-object.json');compiled=read(BUILD/'peer-numerical-compile-result.json')
    need(fresh==proof['compiled_object'] and fresh['compile_result']==compiled and compiled['returncode']==0 and
        fresh['source']['path']==str(BUILD/'source'/TEST) and record(fresh['source']['path'])=={k:fresh['source'][k] for k in ('bytes','sha256')} and
        fresh['object']['path']==objects[-1] and record(objects[-1])=={k:fresh['object'][k] for k in ('bytes','sha256')} and
        fresh['compiler']==p['compiler_record'],'actual_new_successful_OBJ')
    protected[objects[-1]]=record(objects[-1]);rsp=BUILD/'compile-peer-numerical.rsp'
    need(record(rsp)==compiled['response'] and rsp.read_text(encoding='utf-8').replace('\r\n','\n')==
        subprocess.list2cmdline(plan['compile_arguments']['native'][1:])+'\n','actual_compiler_response');protected[str(rsp)]=record(rsp)
    dep=read(BUILD/'native-dependencies.json',16*MIB);headers=read(BUILD/'consumed-header-inputs.json',8*MIB)
    need(dep['Version'] in ('1.0','1.1','1.2') and os.path.samefile(dep['Data']['Source'],fresh['source']['path']) and
        not dep['Data'].get('ImportedModules') and not dep['Data'].get('ImportedHeaderUnits') and
        {str(Path(v).resolve(strict=True)) for v in dep['Data']['Includes']}==set(headers) and
        len(headers)==proof['consumed_headers'] and 0<len(headers)<=4096,'all_actual_consumed_headers')
    external=[Path(v).resolve(strict=True) for v in p['external_header_roots']]
    qualified=load('P8_artifact535_qualified394',prior.OLD/'qualified_compile394.py');qualified.OUT=OUT;readers={}
    with ExitStack() as stack:
        for path,row in headers.items():
            value=Path(path);need(record(value)==row,'actual_header_bytes');protected[path]=row
            if value.is_relative_to(BUILD/'source'):
                need(materialized[value.relative_to(BUILD/'source').as_posix()]==row,'added_scope_header')
            elif value.is_relative_to(OLD):
                relative=value.relative_to(OLD).as_posix();parts=sorted((k for k in old_closure if k!='root'),key=len,reverse=True)
                module=next((k for k in parts if relative.startswith(k+'/')),'');key=module or 'root'
                if key not in readers:readers[key]=stack.enter_context(qualified.Blobs(OLD/module,key.replace('/','-')))
                item=relative[len(module)+1:] if module else relative
                need(value.read_bytes().replace(b'\r\n',b'\n')==readers[key].get(old_closure[key]['head'],item).replace(b'\r\n',b'\n'),'base_header_Git_bytes')
            else:need(any(value.is_relative_to(root) for root in external),'declared_external_toolchain_header')
    linked=read(BUILD/'link-result.json');exe=BUILD/'runtime/Test_PulseLib_StorageComponents.exe';exe_ref=read(BUILD/'linked-executable.json')['executable']
    need(linked['returncode']==0 and proof['executable']==exe_ref and exe_ref['path']==str(exe) and
        record(exe)=={k:exe_ref[k] for k in ('bytes','sha256')},'actual_linked_control_EXE')
    expected_link=list(old_plan['link_arguments'])
    for i,value in enumerate(expected_link):
        if value=='--intdir='+str(BASE/'link'):expected_link[i]='--intdir='+str(BUILD/'link')
        elif value=='@'+str(BASE/'link-inputs.rsp'):expected_link[i]='@'+str(BUILD/'link-inputs.rsp')
        else:
            for prefix,destination in (('/out:',exe),('/pdb:',BUILD/'extension.pdb'),('/implib:',BUILD/'extension.lib')):
                if value.lower().startswith(prefix):expected_link[i]=prefix+str(destination)
    need(plan['link_arguments']==expected_link and plan['library_arguments']==old_plan['library_arguments'],'same_link_semantics_only_new_outputs')
    need((BUILD/'link-inputs.rsp').read_text(encoding='utf-8').replace('\r\n','\n')==
        subprocess.list2cmdline(objects+plan['library_arguments'])+'\n','all_actual_link_inputs')
    inventory=read(BUILD/'linked-inventory.json')
    need(inventory['test_ids']==[ID] and inventory['test_bodies_executed'] is False and
        inventory['auxiliary_CLI_native_module_map_unknown'] is True and read(BUILD/'linked-tests-result.json')['returncode']==0,
        'only_added_test_listed_no_body_or_auxiliary_mapping_claim')
    observed=[];suite=None
    for line in (BUILD/'linked-tests.stdout.log').read_text(encoding='utf-8-sig').splitlines():
        if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*\.',line.strip()) and not line.startswith(' '):suite=line.strip()[:-1]
        elif line.startswith('  ') and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',line.strip()):observed.append(suite+'.'+line.strip())
    need(observed==[ID],'actual_listing_stdout')
    runtime=BUILD/'runtime';rows=[old['app_ini'],*old['resolved_libraries'],*old['runtime_auxiliary_files'].values()]
    need({v.name for v in runtime.iterdir()}=={'Test_PulseLib_StorageComponents.exe',*[Path(v['path']).name for v in rows]},'exact20_control_runtime_namespace')
    for row in rows:
        path=runtime/Path(row['path']).name;need(record(path)==dict(bytes=row['size'],sha256=row['sha256']),'same19_nonEXE_assets');protected[str(path)]=record(path)
    manifest=dict(old);manifest.update(executable=file_record(exe),app_ini=file_record(runtime/Path(old['app_ini']['path']).name),
        resolved_libraries=[file_record(runtime/Path(v['path']).name) for v in old['resolved_libraries']],
        runtime_auxiliary_files={k:file_record(runtime/Path(v['path']).name) for k,v in old['runtime_auxiliary_files'].items()})
    manifest['loader_environment']=dict(old['loader_environment'],PATH=str(runtime)+os.pathsep+str(helper.GIT.parent)+r';C:\Windows\System32')
    manifest['build_flags']=dict(old['build_flags'],role='axon_P8_peer_numerical_control_runtime',
        compiled_added_test_root=SOURCE534,compiled_added_test_sha256=record(BUILD/'source'/TEST)['sha256'],
        retained507_object_count='96',linked_object_count='97',new_codegen_units='1',repeated_codegen_units='0',
        numerical_control_ID=ID,original_scientific_runtime_fingerprint=FP519,runtime_projection_producer_root=own['root_commit'])
    manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity']);verify_runtime(manifest)
    need(manifest['runtime_fingerprint']!=FP519,'separate_control_runtime_not_scientific_replacement')
    for path,row in read(BUILD/'protected-scientific-runtime.json').items():need(record(path)==row,'unchanged_actual_scientific_runtime');protected[path]=row
    need(source_closure(SDK)==before and source_closure(OLD)==old_closure and all(record(path)==row for path,row in protected.items()),'unchanged_sources_and_artifact_basis')
    save(OUT/'runtime.json',manifest);save(OUT/'protected-inputs.json',protected)
    save(OUT/'compilation-provenance.json',dict(complete=True,retained_source_root=SOURCE507,retained_objects=96,
        added_source_root=SOURCE534,added_source=ref(BUILD/'source'/TEST),new_objects=1,actual_closed_build=closed,
        mixed_source_basis_explicit=True,original_scientific_runtime_unchanged=True,models_executed=False))
    return dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],runtime_fingerprint=manifest['runtime_fingerprint'],
        runtime_manifest=ref(OUT/'runtime.json'),objects=97,retained_objects=96,sources=648,consumed_headers=len(headers),
        original_scientific_runtime_fingerprint=FP519,original_scientific_runtime_unchanged=True,
        protected_inputs=ref(OUT/'protected-inputs.json'),separate_peer_deployment_and_numerical_control_still_required=True,
        compiler_executed=False,Native_executed=False,models_executed=False,numerical_equivalence_attested=False,
        scientific_dispatch_admitted=False,full_P8_accepted=False)


def worker():
    OUT.mkdir(exist_ok=False);state=dict(complete=False,finished=False,compiler_executed=False,Native_executed=False,models_executed=False,
        numerical_equivalence_attested=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:state.update(audit(*declaration()))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_control_artifact_reading');sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_artifact535_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=10800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
