"""One new canonical TU with the complete CPP corpus macro; carry other objects.

No old OBJ/EXE is overwritten or recompiled. Listing runs no test bodies.
Codegen/link checkpoints survive an independent auxiliary-lifetime failure.
"""
import copy
import hashlib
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
OWN=C/'p7-complete-macro463-source-02'
OUT=D/'Reviews/p7-complete-corpus-macro463-build-02'
JOB=C/'p7-complete-macro463-job-02'
ORIGINAL=D/'Reviews/full-bound-p7411-build-02'
COMPLETE=D/'Reviews/p7-cpp-input-closure462-01'
LEGACY=C/'full-bound-p7411-source-04'
BASESDK=Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1')
VIEW=BASESDK.parent/'4683d09e-p7read-01'
OLD_CORPUS=Path(r'C:\Projects\axp7-fade7f5a20c4-01')
NEW_CORPUS=OLD_CORPUS.with_name('axp7-fade7f5a20c4-02')
SOURCE_NAME='Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp'
EXE='Test_PulseLib_StorageComponents.exe'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MIB=1024**2


def need(condition,reason):
    if not condition:raise ValueError('P7_complete_macro_'+reason)


def record(path,bound=1024**3):
    path=Path(path);before=path.stat()
    need(path.is_file() and not path.is_symlink() and not path.is_junction() and 0<=before.st_size<=bound,'regular_bounded_file')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==
                         (after.st_ino,after.st_size,after.st_mtime_ns),'file_changed_while_hashing')
    return dict(bytes=before.st_size,sha256=sha)


def read(path,bound=MIB):record(path,bound);return json.loads(Path(path).read_bytes())


def save(path,value,bound=MIB):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=bound,'output_budget')
    with Path(path).open('xb') as stream:stream.write(raw)


def git_blob(repo,commit,name):
    value=subprocess.run([str(GIT),'-C',str(repo),'show',commit+':'+name],capture_output=True,timeout=60,creationflags=0x08000000)
    need(value.returncode==0 and 0<len(value.stdout)<=MIB,'published_source')
    return value.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and job['all_processes_closed'] and not job['descendants_terminated']


def binding():
    source=read(OWN/'source.json');policy=read(OWN/'protocol.json')
    need(source['kind']=='axone_P7_complete_corpus_macro_source' and source['schema_version']==1 and
         len(source['files'])==1 and source['files'][0]['name']=='build-complete-corpus463.py','source_roster')
    row=source['files'][0];path=OWN/row['name']
    need(record(path)=={key:row[key] for key in ('bytes','sha256')} and path.read_bytes()==Path(__file__).read_bytes()==
         git_blob(C.parent/'nmsdk-axone-timelearner',source['root_commit'],row['workspace_path']),'actual_entry_git_bytes')
    need((OWN/'protocol.json').read_bytes()==git_blob(C.parent/'nmsdk-axone-timelearner/Bin',source['bin_commit'],source['policy_workspace_path']) and
         policy['new_corpus']==str(NEW_CORPUS) and policy['old_corpus']==str(OLD_CORPUS) and
         policy['compiler_execution_allowed'] is True and policy['native_test_execution_allowed'] is False and
         policy['new_translation_units']==1 and policy['compiler_auxiliary_wait_seconds']==60 and
         policy['explicit_worker_git_directory']==str(GIT.parent),'published_policy')
    return policy,dict(root_commit=source['root_commit'],bin_commit=source['bin_commit'],
        actual_entry=dict(path=str(Path(__file__).resolve()),**record(__file__)),
        source_descriptor=dict(path=str(OWN/'source.json'),**record(OWN/'source.json')),
        policy=dict(path=str(OWN/'protocol.json'),**record(OWN/'protocol.json')))


def qualified_helpers():
    source=read(LEGACY/'source.json')
    need(source['root_commit']=='456b72ac5483b8de6fdb611e1ca1f7e5ffcc5628','original_build_helper_origin')
    refs={}
    for name in ('native_test_extension.py','owned_compiler_auxiliaries.py'):
        row=next(row for row in source['files'] if row['name']==name);path=LEGACY/name
        need(record(path)=={key:row[key] for key in ('bytes','sha256')} and
             path.read_bytes()==git_blob(C.parent/'nmsdk-axone-timelearner',source['root_commit'],row['workspace_path']),
             'original_compiler_helper_bytes')
        refs[name]=dict(path=str(path),**record(path))
    sys.path[:0]=[str(LEGACY),str(BASESDK),str(VIEW/'Scripts/StructTrain/AxoneTimeLearner')]
    helper=load('P7_macro463_unchanged_compiler_core',LEGACY/'native_test_extension.py')
    auxiliary=load('P7_macro463_unchanged_auxiliary_scope',LEGACY/'owned_compiler_auxiliaries.py')
    return helper,auxiliary,refs


def complete_inputs():
    proof_path=COMPLETE/'verification.json';contract_path=COMPLETE/'complete-cpp-corpus-v2.json'
    need(record(proof_path)['sha256']=='788741502965795a481b40d2daaa91979b867a0a8f30ba77efe5284310187952' and
         record(contract_path)['sha256']=='9a833681907dd4fd9f50e614f21e846947d37782a3467f8bae651a7ba8e80164',
         'accepted_complete_input_proof')
    proof=read(proof_path);owner=read(COMPLETE/'owner.json');contract=read(contract_path)
    need(natural(owner) and proof['complete'] is True and proof['finished'] is True and
         proof['all66_scientific_recipes_and_control_checked'] is True and proof['original_files_byte_identical'] is True and
         proof['catalogue_cpp_reader_digest_matches'] is True and proof['new_root_dependencies']==67 and
         contract['directory']==str(NEW_CORPUS) and contract['source_files']==36958,'closed_input_view')
    ref=contract['complete_inventory'];need(record(ref['path'])=={key:ref[key] for key in ('bytes','sha256')},'full_inventory_bytes')
    rows=read(ref['path'],32*MIB);need(len(rows)==36958 and sum(row['bytes'] for row in rows.values())==148717483,'full_input_counts')
    return contract,rows


def check_namespace(rows):
    found=set()
    for folder,directories,files in os.walk(NEW_CORPUS):
        for name in directories:
            path=Path(folder)/name;need(not path.is_symlink() and not path.is_junction(),'input_directory_alias')
        for name in files:
            path=Path(folder)/name;key=path.relative_to(NEW_CORPUS).as_posix()
            need(key in rows and record(path,MIB)==rows[key],'compiled_input_changed_or_added');found.add(key)
    need(found==set(rows),'compiled_input_missing')


def commands(plan):
    old_compile=plan['compile_arguments'];arguments=[];changes=[]
    obj=OUT/'canonical-complete-corpus.obj';pdb=OUT/'compiler.pdb'
    for index,value in enumerate(old_compile):
        if value=='-DNMSDK_AXONE_CORPUS_ROOT="'+OLD_CORPUS.as_posix()+'"':
            new='-DNMSDK_AXONE_CORPUS_ROOT="'+NEW_CORPUS.as_posix()+'"';role='corpus_macro'
        elif Path(value)==OLD_CORPUS/SOURCE_NAME:new=str(NEW_CORPUS/SOURCE_NAME);role='same_cpp_source_new_location'
        elif value.lower().startswith('/fo'):
            need(Path(value[3:])==ORIGINAL/'canonical-extension.obj','old_object_output')
            new='/Fo'+str(obj);role='new_object_output'
        elif value.lower().startswith('/fd'):
            need(Path(value[3:])==ORIGINAL/'compiler.pdb','old_pdb_output')
            new='/Fd'+str(pdb);role='new_pdb_output'
        else:new=value;role=None
        if role:changes.append(dict(index=index,role=role,before=value,after=new))
        arguments.append(new)
    need(len(changes)==4 and {row['role'] for row in changes}=={'corpus_macro','same_cpp_source_new_location','new_object_output','new_pdb_output'},
         'only_four_compile_argument_changes')
    objects=[];replaced=0
    for value in plan['object_inputs']:
        if Path(value)==ORIGINAL/'canonical-extension.obj':objects.append(str(obj));replaced+=1
        else:objects.append(value)
    need(replaced==1,'one_object_replacement')
    runtime=OUT/'runtime';executable=runtime/EXE;link=[];link_changes=[]
    for value in plan['link_arguments']:
        if value=='--intdir='+str(ORIGINAL/'link'):new='--intdir='+str(OUT/'link')
        elif value=='@'+str(ORIGINAL/'link-inputs.rsp'):new='@'+str(OUT/'link-inputs.rsp')
        elif value=='/out:'+str(ORIGINAL/'runtime'/EXE):new='/out:'+str(executable)
        elif value=='/pdb:'+str(ORIGINAL/'extension.pdb'):new='/pdb:'+str(OUT/'extension.pdb')
        elif value=='/implib:'+str(ORIGINAL/'extension.lib'):new='/implib:'+str(OUT/'extension.lib')
        else:new=value
        if new!=value:link_changes.append(dict(before=value,after=new))
        link.append(new)
    need(len(link_changes)==5 and len(arguments)==len(old_compile),'only_link_output_changes')
    return dict(compile_arguments=arguments,link_arguments=link,object_inputs=objects,
        library_arguments=plan['library_arguments'],compile_delta=changes,link_delta=link_changes,
        carried_objects=len(objects)-1,new_translation_units=1,new_object=str(obj),new_executable=str(executable))


def worker():
    state=dict(complete=False,finished=False,models_executed=False,test_bodies_executed=False,
               compiler_executed=False,old_obj_or_exe_recompiled=False,scientific_P7_admitted=False)
    try:
        need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
        os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',
                          PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
        policy,source=binding();state['source_binding']=source
        original_failure=D/'Reviews/p7-complete-corpus-macro463-build-01/verification.json'
        original_owner=read(original_failure.with_name('owner.json'))
        need(record(original_failure)['sha256']=='a59cdac828cf17570fff34392bd79d28fcb74e976e7f15537a1f442eaf4dcfa3' and
             read(original_failure)['compiler_executed'] is False and original_owner['returncode']==1 and
             original_owner['all_processes_closed'] is True and original_owner['descendants_terminated'] is False and
             not original_failure.with_name('compile-result.json').exists(),'original_precompiler_failure_preserved')
        state['original_negative463']=dict(proof=dict(path=str(original_failure),**record(original_failure)),
            owner=dict(path=str(original_failure.with_name('owner.json')),**record(original_failure.with_name('owner.json'))),
            compiler_was_started=False,original_negative_promoted=False)
        helper,auxiliary,helper_refs=qualified_helpers();state['qualified_helper_records']=helper_refs
        contract,rows=complete_inputs();check_namespace(rows)
        state['complete_cpp_input_contract']=dict(path=str(COMPLETE/'complete-cpp-corpus-v2.json'),**record(COMPLETE/'complete-cpp-corpus-v2.json'))
        plan=read(ORIGINAL/'build-plan.json');inputs=read(ORIGINAL/'build-inputs.json')
        changed=commands(plan);state['argument_projection']=changed
        actual_response=helper.argv((ORIGINAL/'link-inputs.rsp').read_text(encoding='utf-8').rstrip('\r\n'))
        count=len(plan['object_inputs'])
        need(actual_response[:count]==plan['object_inputs'] and
             len(actual_response)==count+len(plan['library_arguments']),'original_actual_link_response')
        # The plan was written before resolving system-library paths. Carry
        # the actual old link response, not an earlier unresolved description.
        changed['library_arguments']=actual_response[count:]
        need((OLD_CORPUS/SOURCE_NAME).read_bytes()==(NEW_CORPUS/SOURCE_NAME).read_bytes(),'identical_neural_cpp_source')
        old_inputs={path:ref for path,ref in inputs['dependencies'].items()}
        for path,ref in old_inputs.items():need(record(path)==ref,'old_carried_input_changed')
        for path in changed['object_inputs']:
            if Path(path)!=Path(changed['new_object']):need(path in old_inputs and record(path)==old_inputs[path],'exact_carried_object')
        need(record(inputs['compiler']['path'])=={key:inputs['compiler'][key] for key in ('bytes','sha256')},'same_compiler_binary')
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        before=source_closure(BASESDK);need(before==read(ORIGINAL/'base-source-before.json'),'same_compiled_base_source')
        state['initial_resource_admission']=helper.resource_admission(OUT)
        (OUT/'runtime').mkdir();(OUT/'link').mkdir()
        save(OUT/'build-plan.json',changed);save(OUT/'source-before.json',before)
        tools={}
        for value in [changed['compile_arguments'][0],changed['link_arguments'][0],*changed['link_arguments']]:
            path=value.split('=',1)[1] if value.startswith(('--rc=','--mt=')) else value
            if path.lower().endswith('.exe') and Path(path).is_file():tools[path]=record(path)
        save(OUT/'input-records.json',dict(legacy_build_plan=dict(path=str(ORIGINAL/'build-plan.json'),**record(ORIGINAL/'build-plan.json')),
            legacy_build_inputs=dict(path=str(ORIGINAL/'build-inputs.json'),**record(ORIGINAL/'build-inputs.json')),
            legacy_actual_link_response=dict(path=str(ORIGINAL/'link-inputs.rsp'),**record(ORIGINAL/'link-inputs.rsp')),
            carried_inputs=old_inputs,tools=tools,source_cpp=dict(path=str(NEW_CORPUS/SOURCE_NAME),**record(NEW_CORPUS/SOURCE_NAME)),
            complete_cpp_contract=state['complete_cpp_input_contract']))
        environment_ref=dict(path=str(D/'Reviews/native-extension361-build-04/compiler-environment.json'),
            bytes=5491,sha256='42102501fd126c2dd46b8b41c1aa526a87047c94f9621ec77bfa4dc82a8a6f14')
        with auxiliary.compiler_auxiliary_scope(OUT,timeout_seconds=policy['compiler_auxiliary_wait_seconds']) as lifecycle:
            environment=helper.saved_compiler_environment(environment_ref,Path(inputs['compiler']['path']),OUT)
            (OUT/'link-inputs.rsp').write_text(subprocess.list2cmdline(changed['object_inputs']+changed['library_arguments'])+'\n',encoding='utf-8')
            state['compiler_executed']=True
            compiled=helper.run_command(changed['compile_arguments'],OUT,'compile',environment,OUT)
            save(OUT/'compile-result.json',compiled);need(compiled['returncode']==0 and Path(changed['new_object']).is_file(),'new_macro_compile')
            linked=helper.run_command(changed['link_arguments'],OUT,'link',environment,OUT)
            save(OUT/'link-result.json',linked);need(linked['returncode']==0 and Path(changed['new_executable']).is_file(),'new_macro_link')
            assets=helper.deploy_runtime_assets(ORIGINAL/'runtime',OUT/'runtime')
            listed=helper.run_command([changed['new_executable'],'--gtest_list_tests','--gtest_filter=P7Windows/*:P7Control/*'],
                OUT,'linked-tests',environment,OUT/'runtime')
            save(OUT/'listing-result.json',listed);need(listed['returncode']==0,'listing_only')
            from Scripts.StructTrain.TimeLearner.gtest_full_names import parse_listing
            names=parse_listing((OUT/'linked-tests.stdout.log').read_text(encoding='utf-8'))
            original_names=parse_listing((ORIGINAL/'linked-tests.stdout.log').read_text(encoding='utf-8'))
            need(len(names)==16751 and set(names)==set(original_names),'same_exact_full_16751_listing')
            raw=(json.dumps(sorted(names),separators=(',',':'))+'\n').encode()
            save(OUT/'linked-inventory.json',dict(complete=True,total_cases=16751,scientific_cases=16740,control_cases=11,
                exact_inventory_sha256=hashlib.sha256(raw).hexdigest(),test_bodies_executed=False))
            # Saved before auxiliary scope exit: do not repeat successful
            # code generation if a telemetry-helper lifetime later fails.
            checkpoint=dict(kind='axone_P7_complete_corpus_macro_codegen_checkpoint',schema_version=1,
                compile_returncode=0,link_returncode=0,listing_returncode=0,listed_cases=16751,
                object=dict(path=changed['new_object'],**record(changed['new_object'])),
                executable=dict(path=changed['new_executable'],**record(changed['new_executable'])),
                complete_cpp_contract=state['complete_cpp_input_contract'],argument_projection=changed,
                carried_objects=changed['carried_objects'],deployed_assets=assets,
                auxiliary_closure_still_required=True,models_executed=False,scientific_P7_admitted=False)
            save(OUT/'codegen-checkpoint.json',checkpoint);state['successful_codegen_must_not_be_repeated']=True
        check_namespace(rows)
        need(source_closure(BASESDK)==before,'base_sdk_changed')
        for path,ref in old_inputs.items():need(record(path)==ref,'old_carried_inputs_changed_after_build')
        for path,ref in tools.items():need(record(path)==ref,'tool_changed_after_build')
        for path,ref in assets.items():need(record(path)==ref,'old_runtime_assets_changed')
        need(binding()[1]==source,'actual_build_source_changed')
        state.update(complete=True,codegen_checkpoint=dict(path=str(OUT/'codegen-checkpoint.json'),**record(OUT/'codegen-checkpoint.json')),
            identical_neural_cpp_bytes=True,new_corpus_macro_bound=True,carried_objects=changed['carried_objects'],
            compiler_auxiliary_lifecycle=lifecycle,executable=checkpoint['executable'],object=checkpoint['object'],
            linked_cases=16751,old_inputs_unchanged=True,complete_corpus_unchanged=True,
            artifact_admission_and_actual_1plus10_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'arguments');OUT.mkdir(exist_ok=False)
    sys.path.insert(0,str(BASESDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
                     memory_bytes=6*1024**3,maximum_processes=16,maximum_wall_seconds=7200) as owned:closed=owned.wait()
    save(OUT/'owner.json',closed)
    return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
