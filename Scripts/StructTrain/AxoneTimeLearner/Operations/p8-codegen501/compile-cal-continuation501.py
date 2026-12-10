"""Compile only changed P8 TrainCal TU; reuse95 accepted objects, no model.

Old490 and489 remain immutable. A successful new OBJ is recorded immediately;
header or final metadata refusal must reuse that OBJ rather than compile again.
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

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE=C.parent/'nmsdk-axone-timelearner'
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
OWN=C/'p8-codegen501-source-01'
OUT=D/'Reviews/p8-cal-continuation501-build-01'
JOB=C/'p8-codegen501-job-01'
PREVIOUS=D/'Reviews/p8-scientific489-build-01'
ACCEPTED=D/'Reviews/p8-retained490-link-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
TEST='Tests/Integration/Libraries/Test_PulseLib_AxoneP8ScientificTrainCal.cpp'
HEADERS=['Tests/Integration/Support/AxoneP8ScientificModel.h','Tests/Integration/Support/AxoneP8ScientificFiles.h']
IDS=['AxoneP8ScientificTrainCal.BuildsSymmetricM4ArborWithoutCalculations',
     'AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration',
     'AxoneP8ScientificTrainCal.ContinuesCalibrationFromIndependentlyReadTrainingWithoutTrain',
     'AxoneP8ScientificEvaluation.ImportsFrozenModelAndCapturesDeclaredPhases']
MIB,GIB=1024**2,1024**3


def need(condition,reason):
    if not condition:raise ValueError('P8_codegen501_'+reason)


def record(path):
    path=Path(path);before=path.stat()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path,*path.parents)),'regular_file')
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'changed_file')
    return dict(bytes=before.st_size,sha256=sha)


def read(path,maximum=MIB):
    need(0<Path(path).stat().st_size<=maximum,'bounded_metadata');return json.loads(Path(path).read_bytes())


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=8*MIB and Path(path).parent==OUT,'own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)


def blob(commit,name,repo=CACHE):
    done=subprocess.run([str(GIT),'-C',str(repo),'show',commit+':'+name],capture_output=True,timeout=60,creationflags=0x08000000)
    need(done.returncode==0 and 0<len(done.stdout)<=MIB,'published_git_blob');return done.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def natural(job):
    return job['execution']=='completed' and job['validity']=='valid' and type(job['returncode']) is int and job['returncode']==0 and job['all_processes_closed'] is True and job['descendants_terminated'] is False


def initialize():
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    own,policy=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_codegen501_source' and len(own['files'])==6,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        if path.suffix=='.py':ast.parse(path.read_bytes(),filename=str(path))
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and policy==dict(
        kind='axone_P8_Cal_continuation501_codegen',schema_version=1,new_codegen_units=1,carried442_objects=94,
        reused_Evaluation489_objects=1,materialized_source_files=647,test_ids=IDS,
        compiler_allowed=True,link_allowed=True,test_bodies_allowed=False,models_allowed=False,
        Train_reexecution_allowed=False,full_P8_accepted=False,P7_results_required=False,
        maximum_output_bytes=4*GIB,limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=7200)),'published_scope')
    need(natural(read(ACCEPTED/'owner.json')) and read(ACCEPTED/'verification.json')['complete'] is True and
        record(ACCEPTED/'verification.json')==dict(bytes=4198,sha256='097073618f126aa0fbd2f3382eff159017aab014c589af14a136cacc9792211a'),
        'accepted490_not_relinked')
    path=C/'p8-retained490-source-01/link-retained-p8-science490.py'
    need(path.read_bytes()==blob(own['root_commit'],'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-retained490/link-retained-p8-science490.py'),
        'qualified490_read_only_lifecycle')
    old=load('P8_codegen501_accepted490',path);_,_,retained,prior,p,base=old.initialize()
    need(blob(own['root_commit'],TEST)==blob('065dda8555e606b571f3139bab83518811eb9650',TEST),'published500_CPP_unchanged')
    return own,policy,old,retained,prior,p,base


def build(own,policy,old,retained,prior,p,base,state):
    sys.path[:0]=[str(prior.OLD),str(SDK)]
    from native_test_extension import deploy_runtime_assets,run_command,resource_admission,saved_compiler_environment
    from owned_compiler_auxiliaries import compiler_auxiliary_scope
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    helper=load('P8_codegen501_qualified394',prior.OLD/'qualified_compile394.py');helper.OUT=OUT
    before=source_closure(SDK);need(before['root']['head']==p['compiled_base_root'] and
        all(before[k]['head']==value for k,value in p['compiled_submodule_heads'].items()),'same_base_sdk')
    admission=resource_admission(OUT);old_index=read(ACCEPTED/'materialized-source.json',8*MIB)
    need(len(old_index)==647,'all647_retained_sources');scope=OUT/'source';scope.mkdir();materialized={};originals={}
    for name,ref in old_index.items():
        relative=Path(name);need(not relative.is_absolute() and '..' not in relative.parts,'source_path')
        original=PREVIOUS/'source'/relative;need(record(original)==ref,'immutable489_source_bytes');originals[str(original)]=ref
        target=scope/relative;target.parent.mkdir(parents=True,exist_ok=True)
        if name==TEST:
            raw=blob(own['root_commit'],name);need(raw!=original.read_bytes(),'genuinely_changed_TU')
            with target.open('xb') as stream:stream.write(raw)
        else:shutil.copyfile(original,target);need(record(target)==ref,'unchanged_source_copy')
        materialized[name]=record(target)
    need(all((scope/name).read_bytes()==blob(own['root_commit'],name) for name in HEADERS),'exact_unchanged_scientific_headers')
    save(OUT/'materialized-source.json',materialized);save(OUT/'retained-source-inputs.json',originals)
    plan=read(PREVIOUS/'build-plan.json',8*MIB);objects=list(plan['object_inputs']);need(len(objects)==len(set(objects))==96,'original96_objects')
    new_obj=OUT/'traincal.obj';need(objects[-2:]==[str(PREVIOUS/'traincal.obj'),str(PREVIOUS/'evaluation.obj')],'replace_only_previous_TrainCal')
    objects[-2]=str(new_obj);carried={path:record(path) for path in objects if path!=str(new_obj)}
    need(len(carried)==95 and all(carried[name]==ref for name,ref in plan['carried_object_records'].items()),'all95_carried_objects')
    evaluation=read(PREVIOUS/'evaluation-object.json');need(record(PREVIOUS/'evaluation-object.json')==old.OBJECT_RECORDS['evaluation'] and
        evaluation['compile_result']['returncode']==0 and carried[evaluation['object']['path']]=={k:evaluation['object'][k] for k in ('bytes','sha256')},
        'unchanged_Evaluation_successful_OBJ')
    for row in base['compiled_objects'].values():need(carried[row['object']['path']]=={k:row['object'][k] for k in ('bytes','sha256')},'accepted442_new_objects')
    dependencies=prior.bound(p['carried394_inputs'])['dependencies'];old_headers=read(ACCEPTED/'consumed-header-inputs.json',8*MIB)
    need(all(record(path)==ref for path,ref in {**dependencies,**old_headers}.items()),'retained_dependencies')
    build_dir=Path(p['build']);build_inputs={str(f):record(f) for f in (build_dir/'CMakeCache.txt',build_dir/'build.ninja')}
    compiler=Path(p['compiler']);need(record(compiler)==p['compiler_record'],'same_toolchain')
    selected,wanted=helper.templates(build_dir,compiler);templates=prior.bound(p['carried394_templates'])
    need(selected==templates['commands'] and record(build_dir/'CMakeCache.txt')==templates['cache_record'],'same_compiler_templates')
    command=helper.compile_arguments(selected['native'],wanted['native'],scope/TEST,scope,new_obj,'native',p)
    runtime=OUT/'runtime';runtime.mkdir();(OUT/'link').mkdir();link=list(plan['link_arguments']);changes=set()
    for i,value in enumerate(link):
        if value=='--intdir='+str(PREVIOUS/'link'):link[i]='--intdir='+str(OUT/'link');changes.add('intdir')
        elif value=='@'+str(PREVIOUS/'link-inputs.rsp'):link[i]='@'+str(OUT/'link-inputs.rsp');changes.add('response')
        else:
            for prefix,destination in (('/out:',runtime/'Test_PulseLib_StorageComponents.exe'),('/pdb:',OUT/'extension.pdb'),('/implib:',OUT/'extension.lib')):
                if value.lower().startswith(prefix):link[i]=prefix+str(destination);changes.add(prefix)
    need(changes=={'intdir','response','/out:','/pdb:','/implib:'},'owned_link_outputs')
    save(OUT/'build-plan.json',dict(compile_arguments={'traincal':command},link_arguments=link,object_inputs=objects,
        library_arguments=plan['library_arguments'],carried_object_records=carried,reused_Evaluation=evaluation,
        new_codegen_units=1,old_objects_recompiled=False,frozen_cache_reconfigured=False,models_allowed=False))
    consumed={}
    with compiler_auxiliary_scope(OUT,timeout_seconds=p['compiler_auxiliary_wait_seconds']) as auxiliary:
        environment=saved_compiler_environment(p['compiler_environment_record'],compiler,OUT)
        state['compiler_executed']=True;compiled=run_command(command,OUT,'compile-traincal',environment,OUT)
        save(OUT/'traincal-compile-result.json',compiled);need(compiled['returncode']==0 and new_obj.is_file(),'changed_TU_compile_failed')
        object_record=dict(source=dict(path=str(scope/TEST),**record(scope/TEST)),object=dict(path=str(new_obj),**record(new_obj)),
            compile_result=compiled,compiler=record(compiler))
        save(OUT/'traincal-object.json',object_record);state['successful_new_OBJ_saved']=True
        external=[Path(value).resolve(strict=True) for value in p['external_header_roots']]
        with ExitStack() as stack:helper.actual_headers('native',scope/TEST,scope,materialized,before,external,stack,{},consumed)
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
        need(observed==IDS,'exact_four_test_ids');save(OUT/'linked-inventory.json',dict(test_ids=observed,test_bodies_executed=False))
    for collection in (originals,carried,dependencies,old_headers,consumed,deployed,build_inputs):
        need(all(record(path)==ref for path,ref in collection.items()),'retained_or_runtime_input_changed')
    need(all(record(scope/name)==ref for name,ref in materialized.items()) and source_closure(SDK)==before,'source_changed')
    need(sum(path.stat().st_size for path in OUT.rglob('*') if path.is_file())<=policy['maximum_output_bytes'],'whole_output_budget')
    return dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],compiled_source_root=own['root_commit'],
        compiled_basis_root=base['producer_root'],compiled_basis_pulse=base['pulse_commit'],compiled_units=1,carried442_objects=94,
        reused_Evaluation489_objects=1,source_files=647,compiled_source_scope=str(scope),old_objects_recompiled=False,new_executable_linked=True,
        executable=dict(path=str(exe),**record(exe)),compiled_objects=dict(traincal=object_record,evaluation=evaluation),
        base_sdk_unchanged=True,carried_inputs_unchanged=True,consumed_headers_rechecked=True,initial_resource_admission=admission,
        test_bodies_executed=False,models_executed=False,full_P8_accepted=False,linked_required_tests=4,auxiliary=auxiliary)


def worker():
    OUT.mkdir(exist_ok=False);state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,
        new_executable_linked=False,successful_new_OBJ_saved=False,full_P8_accepted=False)
    try:state.update(build(*initialize(),state))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_single_changed_TU');sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_codegen501_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=7200) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
