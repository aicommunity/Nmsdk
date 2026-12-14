"""Compile two new P8 scientific executors; retain all94 accepted442 objects.

No old test body, scientific model, input regeneration or full SDK build.
Each completed new OBJ/EXE is recorded before subsequent metadata work.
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
import time
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=C.parent/'nmsdk-axone-timelearner'
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
OWN=C/'p8-scientific489-source-01'
OUT=D/'Reviews/p8-scientific489-build-01'
JOB=C/'p8-scientific489-build-job-01'
OLD=C/'p8-codegen481-source-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
TUS={'traincal':'Tests/Integration/Libraries/Test_PulseLib_AxoneP8ScientificTrainCal.cpp',
     'evaluation':'Tests/Integration/Libraries/Test_PulseLib_AxoneP8ScientificEvaluation.cpp'}
HEADERS=['Tests/Integration/Support/AxoneP8ScientificModel.h','Tests/Integration/Support/AxoneP8ScientificFiles.h']
IDS=['AxoneP8ScientificTrainCal.BuildsSymmetricM4ArborWithoutCalculations',
     'AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration',
     'AxoneP8ScientificEvaluation.ImportsFrozenModelAndCapturesDeclaredPhases']
PRIOR_ROOT='06a7c2ce9ee833b45c908888b663d414d588c0c1'
PRIOR_SCRIPT='Scripts/StructTrain/AxoneTimeLearner/Operations/p8-codegen481/compile-historical-requests481.py'
MIB=1024**2


def need(condition,reason):
    if not condition:raise ValueError('P8_scientific489_'+reason)


def record(path):
    path=Path(path);before=path.stat()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path,*path.parents)),'regular_file')
    with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'changed_file')
    return dict(bytes=before.st_size,sha256=digest)


def read(path,maximum=MIB):
    need(0<Path(path).stat().st_size<=maximum,'metadata_size');return json.loads(Path(path).read_bytes())


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    need(len(raw)<=8*MIB and Path(path).parent==OUT,'own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)


def blob(commit,name,repo=CACHE):
    done=subprocess.run([str(GIT),'-C',str(repo),'show',commit+':'+name],capture_output=True,timeout=60,creationflags=0x08000000)
    need(done.returncode==0 and 0<len(done.stdout)<=MIB,'published_git_blob');return done.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and job['returncode']==0 and job['all_processes_closed'] is True and job['descendants_terminated'] is False


def wait_previous_compilation(actor):
    previous=C/'p8-scientific487-build-job-01'
    output=D/'Reviews/p8-scientific487-build-01'
    source=C/'p8-scientific487-source-01'
    need(actor==dict(pid=17376,creation_filetime='134413679027799105',job_guid='14f56f34-67b9-4b57-b965-7cd216454435'),'exact_previous_actor')
    save(OUT/'waiting-previous487.json',dict(previous_actor=actor,previous_job=str(previous),maximum_wait_seconds=3600,
        compiler_not_started=True,models_allowed=False,old_results_promoted=False))
    deadline=time.monotonic()+3600
    while not (previous/'result.json').is_file():
        need(time.monotonic()<deadline,'previous487_closure_wait_expired_no_new_compiler')
        time.sleep(.5)
    closed_record=record(previous/'result.json')
    closed=read(previous/'result.json');identity=read(previous/'owned-process.json');request=read(previous/'request.json')
    need(closed['all_processes_closed'] is True and identity['pid']==actor['pid'] and
        identity['creation_filetime']==closed['process_times']['creation_filetime']==actor['creation_filetime'] and
        identity['job_name']==request['job_name']==closed['job_name'] and closed['job_name'].endswith(actor['job_guid']) and
        int(closed['process_times']['exit_filetime'])>int(actor['creation_filetime']),'previous487_actual_whole_job_closure')
    need(record(previous/'result.json')==closed_record,'previous_owner_changed')
    proof=read(output/'verification.json');compiled=read(output/'traincal-compile-result.json')
    need(proof['finished'] is True and proof['complete'] is False and proof['compiler_executed'] is True and
        proof['new_executable_linked'] is False and proof['models_executed'] is False and
        'compile_traincal_failed' in proof['error'] and compiled['returncode']==2,'original_failed_compile_not_promoted')
    need(record(output/'traincal-compile-result.json')==dict(bytes=143,sha256='7ddfaef44171ae351c35f842fc2e3fd8d67085ef7bac838014a38cca47e76eac') and
        record(output/'compile-traincal.stdout.log')==dict(bytes=16966,sha256='5deb012059afb22b11461e0220e96488dfadcf5d0657de15bc1fbb853cb2dfeb'),'exact_original_compile_diagnostics')
    need(all(not (output/name).exists() for name in ('traincal-object.json','evaluation-object.json','linked-executable.json')),'no_old_successful_codegen_to_repeat')
    declaration=read(source/'source.json')
    need(declaration['root_commit']=='49b0d403f027d8f25d715f4055aff0a16c367b2c' and
        declaration['bin_commit']=='4762ea81a28c30d2ae6215cf88df372bd34be70e','original_source_epoch')
    for row in declaration['files']:
        need(record(source/row['name'])=={k:row[k] for k in ('bytes','sha256')},'original_source_unchanged')
    save(OUT/'previous487-closed-negative.json',dict(previous_actor=actor,closed_owner=dict(path=str(previous/'result.json'),**closed_record),
        original_negative_proof=dict(path=str(output/'verification.json'),**record(output/'verification.json')),
        original_compile_result=dict(path=str(output/'traincal-compile-result.json'),**record(output/'traincal-compile-result.json')),
        original_negative_preserved=True,old_runtime_promoted=False,processes_terminated_by489=False,
        foreign_processes_touched=False,new_compiler_now_allowed=True))


def initialize():
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    own,policy=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_scientific489_codegen_source' and len(own['files'])==7,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        if path.suffix=='.py':ast.parse(path.read_bytes(),filename=str(path))
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    link=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(link.returncode==0 and link.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and
        policy==dict(kind='axone_P8_scientific_executor489_codegen',schema_version=1,new_codegen_units=2,carried442_objects=94,
            materialized_source_files=647,test_ids=IDS,compiler_allowed=True,link_allowed=True,test_bodies_allowed=False,models_allowed=False,
            full_P8_accepted=False,P7_results_required=False,maximum_output_bytes=4*1024**3,
            previous_failed_actor=dict(pid=17376,creation_filetime='134413679027799105',job_guid='14f56f34-67b9-4b57-b965-7cd216454435'),
            limits=dict(memory_bytes=6*1024**3,maximum_processes=16,maximum_wall_seconds=7200)), 'published_policy')
    path=OLD/'compile-historical-requests481.py';need(path.read_bytes()==blob(PRIOR_ROOT,PRIOR_SCRIPT),'immutable481_lifecycle_body')
    prior=load('P8_scientific489_qualified481',path);original,original_policy=prior.declaration()
    base=prior.accepted(original,original_policy)
    need(natural(read(C/'p8-historical481-job-01/result.json')) and read(D/'Reviews/p8-historical481-build-01/verification.json')['complete'] is True,
         'previous481_compilation_is_closed_not_replayed')
    wait_previous_compilation(policy['previous_failed_actor'])
    return own,policy,prior,original_policy,base


def build(own,policy,prior,p,base,state):
    sys.path[:0]=[str(prior.OLD),str(SDK)]
    from native_test_extension import deploy_runtime_assets,run_command,resource_admission,saved_compiler_environment
    from owned_compiler_auxiliaries import compiler_auxiliary_scope
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    helper=load('P8_scientific489_qualified394',prior.OLD/'qualified_compile394.py');helper.OUT=OUT
    before=source_closure(SDK);need(before['root']['head']==p['compiled_base_root'] and
        all(before[k]['head']==value for k,value in p['compiled_submodule_heads'].items()),'same_base_sdk')
    admission=resource_admission(OUT);old_index=prior.bound(p['accepted442_source_index']);need(len(old_index)==643,'accepted643_source_inputs')
    scope=OUT/'source';scope.mkdir();materialized={}
    for name,ref in old_index.items():
        relative=Path(name);need(not relative.is_absolute() and '..' not in relative.parts,'source_path')
        original=prior.BASE/relative if relative.parts[0]=='source' else prior.BASE/'source'/relative
        need(record(original)==ref,'accepted442_source_bytes');target=scope/relative;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(original,target);need(record(target)==ref,'copied_source');materialized[name]=ref
    for name in [*TUS.values(),*HEADERS]:
        need(name not in materialized,'genuinely_new_source');target=scope/name;target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as stream:stream.write(blob(own['root_commit'],name))
        materialized[name]=record(target)
    need(len(materialized)==647,'all647_materialized_source_files');save(OUT/'materialized-source.json',materialized)
    plan=prior.bound(p['accepted442_build_plan']);objects=list(plan['object_inputs']);need(len(objects)==len(set(objects))==94,'all94_carried_objects')
    carried={name:record(name) for name in objects};need(all(carried[name]==ref for name,ref in plan['carried_object_records'].items()),'carried92_objects')
    for row in base['compiled_objects'].values():need(carried[row['object']['path']]=={k:row['object'][k] for k in ('bytes','sha256')},'carried442_new_objects')
    dependencies=prior.bound(p['carried394_inputs'])['dependencies'];old_headers=prior.bound(p['accepted442_consumed_headers'])
    need(all(record(path)==ref for path,ref in {**dependencies,**old_headers}.items()),'old_dependencies')
    build_dir=Path(p['build']);build_inputs={str(f):record(f) for f in (build_dir/'CMakeCache.txt',build_dir/'build.ninja')}
    compiler=Path(p['compiler']);need(record(compiler)==p['compiler_record'],'same_compiler')
    selected,wanted=helper.templates(build_dir,compiler);templates=prior.bound(p['carried394_templates'])
    need(selected==templates['commands'] and record(build_dir/'CMakeCache.txt')==templates['cache_record'],'same_compiler_templates')
    commands={};new_objects={}
    for stem,name in TUS.items():
        obj=OUT/(stem+'.obj')
        # The qualified native template checks its corpus macro under the
        # literal native role. Relocate ONLY its two owned diagnostic outputs
        # so the second TU cannot overwrite the first dependency/PDB record.
        command=helper.compile_arguments(selected['native'],wanted['native'],scope/name,scope,obj,'native',p)
        replacements={'/Fd'+str(OUT/'native.pdb'):'/Fd'+str(OUT/(stem+'.pdb')),
                      str(OUT/'native-dependencies.json'):str(OUT/(stem+'-dependencies.json'))}
        need(all(command.count(value)==1 for value in replacements),'exact_owned_diagnostic_outputs')
        commands[stem]=[replacements.get(value,value) for value in command]
        objects.append(str(obj));new_objects[stem]=obj
    need(len(objects)==len(set(objects))==96,'complete96_link_inputs')
    runtime=OUT/'runtime';runtime.mkdir();(OUT/'link').mkdir();link=list(plan['link_arguments']);changes=set()
    for i,value in enumerate(link):
        if value=='--intdir='+str(prior.BASE/'link'):link[i]='--intdir='+str(OUT/'link');changes.add('intdir')
        elif value=='@'+str(prior.BASE/'link-inputs.rsp'):link[i]='@'+str(OUT/'link-inputs.rsp');changes.add('response')
        else:
            for prefix,destination in (('/out:',runtime/'Test_PulseLib_StorageComponents.exe'),('/pdb:',OUT/'extension.pdb'),('/implib:',OUT/'extension.lib')):
                if value.lower().startswith(prefix):link[i]=prefix+str(destination);changes.add(prefix)
    need(changes=={'intdir','response','/out:','/pdb:','/implib:'},'owned_link_outputs')
    libraries=plan['library_arguments'];save(OUT/'build-plan.json',dict(compile_arguments=commands,link_arguments=link,object_inputs=objects,
        library_arguments=libraries,carried_object_records=carried,old_objects_recompiled=False,models_allowed=False,
        published_CMake_declaration=dict(workspace_path='Tests/Integration/Libraries/CMakeLists.txt',**record(OWN/'CMakeLists.txt')),
        frozen_cache_reconfigured=False))
    consumed={}
    with compiler_auxiliary_scope(OUT,timeout_seconds=p['compiler_auxiliary_wait_seconds']) as auxiliary:
        environment=saved_compiler_environment(p['compiler_environment_record'],compiler,OUT)
        for stem,name in TUS.items():
            state['compiler_executed']=True;compiled=run_command(commands[stem],OUT,'compile-'+stem,environment,OUT)
            save(OUT/(stem+'-compile-result.json'),compiled);need(compiled['returncode']==0 and new_objects[stem].is_file(),'compile_'+stem+'_failed')
            save(OUT/(stem+'-object.json'),dict(source=dict(path=str(scope/name),**record(scope/name)),object=dict(path=str(new_objects[stem]),**record(new_objects[stem])),compile_result=compiled,compiler=record(compiler)))
            external=[Path(value).resolve(strict=True) for value in p['external_header_roots']]
            with ExitStack() as stack:helper.actual_headers(stem,scope/name,scope,materialized,before,external,stack,{},consumed)
        save(OUT/'consumed-header-inputs.json',consumed)
        (OUT/'link-inputs.rsp').write_text(subprocess.list2cmdline(objects+libraries)+'\n',encoding='utf-8')
        linked=run_command(link,OUT,'link',environment,OUT);save(OUT/'link-result.json',linked)
        exe=runtime/'Test_PulseLib_StorageComponents.exe';need(linked['returncode']==0 and exe.is_file(),'link_failed')
        save(OUT/'linked-executable.json',dict(executable=dict(path=str(exe),**record(exe)),test_bodies_executed=False));state['new_executable_linked']=True
        deployed=deploy_runtime_assets(prior.BASE/'runtime',runtime)
        listed=run_command([str(exe),'--gtest_list_tests','--gtest_filter='+':'.join(IDS)],OUT,'linked-tests',environment,runtime)
        save(OUT/'linked-tests-result.json',listed);need(listed['returncode']==0,'list_new_tests')
        observed,suite=[],None
        for line in (OUT/'linked-tests.stdout.log').read_text(encoding='utf-8-sig').splitlines():
            if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*\.',line.strip()) and not line.startswith(' '):suite=line.strip()[:-1]
            elif line.startswith('  ') and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',line.strip()):
                need(suite is not None,'listed_suite');observed.append(suite+'.'+line.strip())
        need(observed==IDS,'exact_three_new_test_ids');save(OUT/'linked-inventory.json',dict(test_ids=observed,test_bodies_executed=False,scientific_P8_accepted=False))
    for collection in (carried,dependencies,old_headers,consumed,deployed,build_inputs):need(all(record(path)==ref for path,ref in collection.items()),'carried_input_changed')
    need(all(record(scope/name)==ref for name,ref in materialized.items()) and source_closure(SDK)==before,'source_changed')
    need(sum(path.stat().st_size for path in OUT.rglob('*') if path.is_file())<=policy['maximum_output_bytes'],'whole_output_budget')
    return dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],compiled_basis_root=base['producer_root'],compiled_basis_pulse=base['pulse_commit'],
        compiled_units=2,carried442_objects=94,source_files=647,old_objects_recompiled=False,new_executable_linked=True,
        executable=dict(path=str(exe),**record(exe)),compiled_objects={stem:read(OUT/(stem+'-object.json')) for stem in TUS},
        base_sdk_unchanged=True,carried_inputs_unchanged=True,consumed_headers_rechecked=True,
        test_bodies_executed=False,models_executed=False,full_P8_accepted=False,linked_required_tests=3,auxiliary=auxiliary,initial_resource_admission=admission)


def worker():
    OUT.mkdir(exist_ok=False);state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,new_executable_linked=False,full_P8_accepted=False)
    try:
        own,policy,prior,original,base=initialize();state.update(build(own,policy,prior,original,base,state))
    except Exception:
        state['error']=traceback.format_exc();state['successful_codegen_must_not_be_repeated_for_metadata']={stem:(OUT/(stem+'-object.json')).exists() for stem in TUS}
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_first_codegen');sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_scientific489_bounded_job_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,memory_bytes=6*1024**3,maximum_processes=16,maximum_wall_seconds=7200) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,component=record(OWN/'bounded_windows_job_membership.py'),observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
