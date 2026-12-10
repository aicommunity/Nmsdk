"""Finish header admission/link from the two closed489 OBJ files. Never compile.

Both dependency audits share one ExitStack and one Git reader per repository.
Previous negative output is immutable; only this attempt owns new diagnostics.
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
OWN=C/'p8-retained490-source-01'
OUT=D/'Reviews/p8-retained490-link-01'
JOB=C/'p8-retained490-job-01'
PREVIOUS=D/'Reviews/p8-scientific489-build-01'
PREVIOUS_SOURCE=C/'p8-scientific489-source-01'
PREVIOUS_JOB=C/'p8-scientific489-build-job-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MIB=1024**2
IDS=['AxoneP8ScientificTrainCal.BuildsSymmetricM4ArborWithoutCalculations',
     'AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration',
     'AxoneP8ScientificEvaluation.ImportsFrozenModelAndCapturesDeclaredPhases']
OBJECT_RECORDS={
    'traincal':dict(bytes=808,sha256='a16e97869b1ee875e800f9e365370347dd53cfbd0f68acc46fa6fe0504720ae3'),
    'evaluation':dict(bytes=811,sha256='415ed49e06beff85d79eec3ed50b96f14f55cb29c7532667162e510872ee19c3')}


def need(condition,reason):
    if not condition:raise ValueError('P8_retained490_'+reason)


def record(path):
    path=Path(path);before=path.stat()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path,*path.parents)),'regular_file')
    with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'changed_file')
    return dict(bytes=before.st_size,sha256=digest)


def read(path,maximum=MIB):
    need(0<Path(path).stat().st_size<=maximum,'bounded_metadata');return json.loads(Path(path).read_bytes())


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


def initialize():
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    own,policy=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_retained490_link_source' and len(own['files'])==2,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        ast.parse(path.read_bytes(),filename=str(path))
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    link=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(link.returncode==0 and link.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and
        policy==dict(kind='axone_P8_retained490_link',schema_version=1,new_codegen_units=0,reused489_objects=2,
            carried442_objects=94,materialized_source_files=647,test_ids=IDS,compiler_allowed=False,link_allowed=True,
            test_bodies_allowed=False,models_allowed=False,full_P8_accepted=False,P7_results_required=False,
            maximum_output_bytes=4*1024**3,limits=dict(memory_bytes=6*1024**3,maximum_processes=16,maximum_wall_seconds=7200)), 'published_policy')
    result,identity,request=[read(PREVIOUS_JOB/name) for name in ('result.json','owned-process.json','request.json')]
    need(result['all_processes_closed'] is True and result['descendants_terminated'] is False and result['validity']=='valid' and
        result['execution']=='process_error' and result['returncode']==1 and identity['pid']==4832 and
        result['process_times']['creation_filetime']==identity['creation_filetime']=='134413696924842209' and
        result['process_times']['exit_filetime']=='134413706334274486' and
        identity['job_name']==request['job_name']==result['job_name']=='Local\\AxoneWorker-d010c1ed-79cc-4a48-9811-dd3b2c72cc0f','actual_closed489_job')
    proof=read(PREVIOUS/'verification.json')
    need(record(PREVIOUS/'verification.json')==dict(bytes=2099,sha256='ad10688556c95253da0303af51c8424251a696d7fd42327cbe2a33e11370e3d7') and
        proof['finished'] is True and proof['complete'] is False and proof['compiler_executed'] is True and
        proof['new_executable_linked'] is False and proof['models_executed'] is False and
        'FileExistsError' in proof['error'] and 'git-headers-Rdk.stderr.log' in proof['error'],'exact_metadata_negative')
    need(not (PREVIOUS/'linked-executable.json').exists(),'no_successful_link_to_repeat')
    previous=read(PREVIOUS_SOURCE/'source.json')
    need(previous['root_commit']=='182ed352f7e3bf4a6764ad2e2c42d67e11a8364e' and
        previous['bin_commit']=='29ca9beb27b641f6f082021fe075a08cf4035f94' and len(previous['files'])==7,'489_source_epoch')
    for row in previous['files']:
        path=PREVIOUS_SOURCE/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(previous['root_commit'],row['workspace_path']),'immutable489_source')
    retained=load('P8_retained490_immutable489',PREVIOUS_SOURCE/'compile-p8-science489.py')
    prior_path=retained.OLD/'compile-historical-requests481.py'
    need(prior_path.read_bytes()==blob(retained.PRIOR_ROOT,retained.PRIOR_SCRIPT),'immutable481_lifecycle_body')
    prior=load('P8_retained490_qualified481',prior_path);original,original_policy=prior.declaration()
    base=prior.accepted(original,original_policy)
    return own,policy,retained,prior,original_policy,base


def finish(own,policy,retained,prior,p,base,state):
    sys.path[:0]=[str(prior.OLD),str(SDK)]
    from native_test_extension import deploy_runtime_assets,run_command,resource_admission,saved_compiler_environment
    from owned_compiler_auxiliaries import compiler_auxiliary_scope
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    helper=load('P8_retained490_qualified394',prior.OLD/'qualified_compile394.py');helper.OUT=OUT
    before=source_closure(SDK);need(before['root']['head']==p['compiled_base_root'] and
        all(before[k]['head']==value for k,value in p['compiled_submodule_heads'].items()),'same_base_sdk')
    admission=resource_admission(OUT)
    materialized=read(PREVIOUS/'materialized-source.json',8*MIB);scope=PREVIOUS/'source'
    need(len(materialized)==647 and all(record(scope/name)==ref for name,ref in materialized.items()),'all647_retained_sources')
    plan=read(PREVIOUS/'build-plan.json',8*MIB);objects=plan['object_inputs'];carried=plan['carried_object_records']
    old_plan=prior.bound(p['accepted442_build_plan'])
    need(len(objects)==len(set(objects))==96 and len(carried)==94 and objects[:94]==old_plan['object_inputs'] and
        plan['library_arguments']==old_plan['library_arguments'] and all(record(path)==ref for path,ref in carried.items()),'all94_accepted_link_inputs')
    need(all(carried[name]==ref for name,ref in old_plan['carried_object_records'].items()),'accepted92_base_objects')
    for row in base['compiled_objects'].values():need(carried[row['object']['path']]=={k:row['object'][k] for k in ('bytes','sha256')},'accepted442_objects')
    input_records={};compiled={}
    for stem,name in retained.TUS.items():
        row=read(PREVIOUS/(stem+'-object.json'));compiled[stem]=row
        need(record(PREVIOUS/(stem+'-object.json'))==OBJECT_RECORDS[stem] and row['compile_result']['returncode']==0 and
            row['compile_result']==read(PREVIOUS/(stem+'-compile-result.json')) and
            Path(row['source']['path'])==scope/name and record(scope/name)=={k:row['source'][k] for k in ('bytes','sha256')} and
            row['object']['path'] in objects[94:] and Path(row['object']['path'])==PREVIOUS/(stem+'.obj') and
            record(row['object']['path'])=={k:row['object'][k] for k in ('bytes','sha256')} and row['compiler']==p['compiler_record'],'exact_retained_successful_OBJ')
        for path in (PREVIOUS/(stem+'-object.json'),PREVIOUS/(stem+'-compile-result.json'),PREVIOUS/(stem+'-dependencies.json'),Path(row['object']['path'])):
            input_records[str(path)]=record(path)
        shutil.copyfile(PREVIOUS/(stem+'-dependencies.json'),OUT/(stem+'-dependencies.json'))
        need(record(OUT/(stem+'-dependencies.json'))==input_records[str(PREVIOUS/(stem+'-dependencies.json'))],'original_dependency_bytes')
    compiler=Path(p['compiler']);need(record(compiler)==p['compiler_record'],'same_toolchain')
    dependencies=prior.bound(p['carried394_inputs'])['dependencies'];old_headers=prior.bound(p['accepted442_consumed_headers'])
    need(all(record(path)==ref for path,ref in {**dependencies,**old_headers}.items()),'old_dependency_inputs')
    build_dir=Path(p['build']);build_inputs={str(f):record(f) for f in (build_dir/'CMakeCache.txt',build_dir/'build.ninja')}
    selected,_=helper.templates(build_dir,compiler);templates=prior.bound(p['carried394_templates'])
    need(selected==templates['commands'] and record(build_dir/'CMakeCache.txt')==templates['cache_record'],'same_templates')
    consumed={};readers={};external=[Path(value).resolve(strict=True) for value in p['external_header_roots']]
    # Keep one read-only Git reader for each repository across BOTH TU audits.
    # The helper creates its diagnostic log exclusively, once per reader.
    with ExitStack() as stack:
        for stem,name in retained.TUS.items():
            helper.actual_headers(stem,scope/name,scope,materialized,before,external,stack,readers,consumed)
    save(OUT/'consumed-header-inputs.json',consumed)
    runtime=OUT/'runtime';runtime.mkdir();(OUT/'link').mkdir();link=list(plan['link_arguments']);changes=set()
    for i,value in enumerate(link):
        if value=='--intdir='+str(PREVIOUS/'link'):link[i]='--intdir='+str(OUT/'link');changes.add('intdir')
        elif value=='@'+str(PREVIOUS/'link-inputs.rsp'):link[i]='@'+str(OUT/'link-inputs.rsp');changes.add('response')
        else:
            for prefix,destination in (('/out:',runtime/'Test_PulseLib_StorageComponents.exe'),('/pdb:',OUT/'extension.pdb'),('/implib:',OUT/'extension.lib')):
                if value.lower().startswith(prefix):link[i]=prefix+str(destination);changes.add(prefix)
    need(changes=={'intdir','response','/out:','/pdb:','/implib:'},'owned_link_outputs')
    need('cmake' in Path(link[0]).name.lower() and link[1:3]==['-E','vs_link_exe'] and all(not value.lower().endswith('cl.exe') for value in link),'link_only_command')
    save(OUT/'build-plan.json',dict(link_arguments=link,object_inputs=objects,library_arguments=plan['library_arguments'],
        carried_object_records=carried,retained489_objects=compiled,new_codegen_units=0,compiler_allowed=False,models_allowed=False))
    save(OUT/'materialized-source.json',materialized)
    save(OUT/'retained489-inputs.json',input_records)
    (OUT/'link-inputs.rsp').write_text(subprocess.list2cmdline(objects+plan['library_arguments'])+'\n',encoding='utf-8')
    with compiler_auxiliary_scope(OUT,timeout_seconds=p['compiler_auxiliary_wait_seconds']) as auxiliary:
        environment=saved_compiler_environment(p['compiler_environment_record'],compiler,OUT)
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
        need(observed==IDS,'exact_three_test_ids');save(OUT/'linked-inventory.json',dict(test_ids=observed,test_bodies_executed=False))
    for collection in (input_records,carried,dependencies,old_headers,consumed,deployed,build_inputs):
        need(all(record(path)==ref for path,ref in collection.items()),'retained_or_runtime_input_changed')
    need(all(record(scope/name)==ref for name,ref in materialized.items()) and source_closure(SDK)==before,'source_changed')
    need(sum(path.stat().st_size for path in OUT.rglob('*') if path.is_file())<=policy['maximum_output_bytes'],'whole_output_budget')
    return dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],compiled_source_root='182ed352f7e3bf4a6764ad2e2c42d67e11a8364e',
        compiled_basis_root=base['producer_root'],compiled_basis_pulse=base['pulse_commit'],compiled_units=0,reused489_objects=2,carried442_objects=94,
        source_files=647,old_objects_recompiled=False,new_executable_linked=True,compiled_objects=compiled,compiled_source_scope=str(scope),
        executable=dict(path=str(exe),**record(exe)),base_sdk_unchanged=True,carried_inputs_unchanged=True,consumed_headers_rechecked=True,
        test_bodies_executed=False,models_executed=False,full_P8_accepted=False,linked_required_tests=3,auxiliary=auxiliary,initial_resource_admission=admission)


def worker():
    OUT.mkdir(exist_ok=False);state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,new_executable_linked=False,full_P8_accepted=False)
    try:
        own,policy,retained,prior,p,base=initialize();state.update(finish(own,policy,retained,prior,p,base,state))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_retained_link');sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_retained490_bounded_job_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,memory_bytes=6*1024**3,maximum_processes=16,maximum_wall_seconds=7200) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,component=record(OWN/'bounded_windows_job_membership.py'),observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
