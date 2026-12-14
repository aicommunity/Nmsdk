"""Independently admit501's closed mixed-object runtime, never invoke EXE.

One changed TrainCal object and95 retained objects keep distinct provenance.
No compiler, neuron construction, model calculation, claim or reservation.
"""
import ast
from contextlib import ExitStack
import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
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
OWN=C/'p8-artifact502-source-01'
OUT=D/'Reviews/p8-cal-runtime502-artifact-01'
JOB=C/'p8-artifact502-job-01'
BUILD=D/'Reviews/p8-cal-continuation501-build-01'
BUILD_SOURCE=C/'p8-codegen501-source-01'
BUILD_JOB=C/'p8-codegen501-job-01'
COMPILED=D/'Reviews/p8-scientific489-build-01'
ACCEPTED=D/'Reviews/p8-retained490-link-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
SOURCE501='1ebf5cdfd92a62201c40d556b34b4064e543078a'
BIN501='5b3ccbb7d0b719b0018859864be8ae89ceeda525'
MIB,GIB=1024**2,1024**3


def need(condition,reason):
    if not condition:raise ValueError('P8_artifact502_'+reason)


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


def declaration():
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    own,policy=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_artifact502_source' and len(own['files'])==2,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        ast.parse(path.read_bytes(),filename=str(path))
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],CACHE/'Bin') and policy==dict(
        kind='axone_P8_Cal_runtime502_artifact_admission',schema_version=1,
        compiler_allowed=False,executable_invocation_allowed=False,models_allowed=False,first_claim_allowed=False,
        capacity_reservation_allowed=False,full_P8_accepted=False,P7_results_required=False,
        materialized_source_files=647,link_objects=96,new501_codegen_units=1,reused_Evaluation489_objects=1,carried442_objects=94,
        maximum_closed501_wait_seconds=3600,build_actor=dict(pid=12036,creation_filetime='134413804920730234',
            job_name='Local\\AxoneWorker-2a719d34-cf89-48ed-a538-452bed2c1282'),
        limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=7200)),'published_scope')
    return own,policy


def wait_closed(policy):
    expected=policy['build_actor'];deadline=time.monotonic()+policy['maximum_closed501_wait_seconds'];handle=None
    sys.path.insert(0,str(SDK));from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    windows=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True);opening=kernel.OpenProcess
    opening.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];opening.restype=ctypes.c_void_p
    if not (BUILD/'owner.json').is_file():
        identity=read(BUILD_JOB/'owned-process.json');need(all(identity[k]==v for k,v in expected.items()),'expected_build_actor')
        handle=opening(0x1000|0x100000,False,expected['pid'])
        if handle:
            actual=windows.identity(handle);need(actual['creation_filetime']==expected['creation_filetime'],'build_PID_reused')
            save(OUT/'waiting501.json',dict(expected_actor=expected,actual_actor=actual,handle_signaled=windows.wait(handle,0)==0,
                process_terminated=False,read_only=True))
        else:
            closed=read(BUILD_JOB/'result.json');need(closed['all_processes_closed'] is True and
                closed['process_times']['creation_filetime']==expected['creation_filetime'],'missing_build_handle_without_terminal')
            save(OUT/'waiting501.json',dict(expected_actor=expected,actual_terminal=closed,process_terminated=False,read_only=True))
    try:
        while not (BUILD/'owner.json').is_file():
            need(time.monotonic()<deadline,'closed501_wait_expired');time.sleep(.5)
    finally:
        if handle:windows.close(handle)
    owner,result,identity,request=[read(path) for path in (BUILD/'owner.json',BUILD_JOB/'result.json',BUILD_JOB/'owned-process.json',BUILD_JOB/'request.json')]
    need(natural(owner) and owner==result and identity['pid']==expected['pid'] and
        identity['creation_filetime']==result['process_times']['creation_filetime']==expected['creation_filetime'] and
        int(result['process_times']['exit_filetime'])>int(expected['creation_filetime']) and
        identity['job_name']==request['job_name']==result['job_name']==expected['job_name'],'exact_closed501_build')
    return result


def audit(own,policy):
    wait_closed(policy);source=read(BUILD_SOURCE/'source.json');need(source['root_commit']==SOURCE501 and source['bin_commit']==BIN501,'producer501')
    path=BUILD_SOURCE/'compile-cal-continuation501.py';need(path.read_bytes()==blob(SOURCE501,
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-codegen501/compile-cal-continuation501.py'),'immutable501_body')
    build=load('P8_artifact502_qualified501',path);_,_,old,retained,prior,p,base=build.initialize()
    sys.path[:0]=[str(prior.OLD),str(SDK),str(C/'decoder-native444-source-01')]
    from runtime_backend_binding import check_windows_backend
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.runtime import build_flags,digest_json,file_record,runtime_content_identity,source_closure
    helper=load('P8_artifact502_qualified394',prior.OLD/'qualified_compile394.py');helper.OUT=OUT
    before=source_closure(SDK);need(before['root']['head']==p['compiled_base_root'] and
        all(before[k]['head']==value for k,value in p['compiled_submodule_heads'].items()),'same_base_sdk')
    proof=read(BUILD/'verification.json');need(proof['complete'] is proof['finished'] is True and
        proof['producer_root']==proof['compiled_source_root']==SOURCE501 and proof['producer_bin']==BIN501 and
        proof['compiled_units']==1 and proof['carried442_objects']==94 and proof['reused_Evaluation489_objects']==1 and
        proof['source_files']==647 and proof['linked_required_tests']==4 and proof['compiler_executed'] is True and
        all(proof[k] is False for k in ('models_executed','test_bodies_executed','old_objects_recompiled','full_P8_accepted')) and
        all(proof[k] is True for k in ('successful_new_OBJ_saved','new_executable_linked','base_sdk_unchanged','carried_inputs_unchanged','consumed_headers_rechecked')),
        'closed501_compile_and_link_proof')
    protected={str(path):record(path) for path in (BUILD/'verification.json',BUILD/'owner.json',BUILD_JOB/'result.json')}
    plan=read(BUILD/'build-plan.json');objects=plan['object_inputs'];old_plan=read(COMPILED/'build-plan.json')
    need(len(objects)==len(set(objects))==96 and len(plan['carried_object_records'])==95 and
        objects[:94]==old_plan['object_inputs'][:94] and objects[-1]==old_plan['object_inputs'][-1] and
        objects[-2]==str(BUILD/'traincal.obj') and plan['new_codegen_units']==1 and plan['old_objects_recompiled'] is False,'mixed96_objects')
    for path,ref in plan['carried_object_records'].items():need(record(path)==ref,'all95_retained_objects');protected[path]=ref
    fresh=read(BUILD/'traincal-object.json');evaluation=read(COMPILED/'evaluation-object.json')
    need(fresh==proof['compiled_objects']['traincal'] and fresh['compile_result']==read(BUILD/'traincal-compile-result.json') and
        fresh['compile_result']['returncode']==0 and fresh['object']['path']==objects[-2] and
        record(fresh['object']['path'])=={k:fresh['object'][k] for k in ('bytes','sha256')} and fresh['compiler']==p['compiler_record'],'actual_new_codegen')
    need(evaluation==proof['compiled_objects']['evaluation']==plan['reused_Evaluation'] and
        record(COMPILED/'evaluation-object.json')==old.OBJECT_RECORDS['evaluation'] and evaluation['object']['path']==objects[-1] and
        evaluation['compile_result']['returncode']==0,'retained_Evaluation_codegen')
    for root,stem,row,arguments in [(BUILD,'traincal',fresh,plan['compile_arguments']['traincal']),
                                    (COMPILED,'evaluation',evaluation,old_plan['compile_arguments']['evaluation'])]:
        rsp=root/('compile-'+stem+'.rsp');need(record(rsp)==row['compile_result']['response'] and
            rsp.read_text(encoding='utf-8').replace('\r\n','\n')==subprocess.list2cmdline(arguments[1:])+'\n','actual_compiler_response')
        protected[str(rsp)]=record(rsp);protected[row['object']['path']]=record(row['object']['path'])
    sources=read(BUILD/'materialized-source.json');need(len(sources)==647,'all647_sources');scope=BUILD/'source'
    need(proof['compiled_source_scope']==str(scope),'current_source_location')
    roots={'root':(CACHE,'297733cd6c6096d13de587126f00c08f66d99398'),
        'pulse':(CACHE/'Libraries/Nmsdk-PulseLib','e9d93b800014f5de3201ed1738d5c33a896848c8'),
        'bin':(CACHE/'Bin','ca7760f01e8b71975e89c7cfc5a6f8edfe826ca2'),
        'old_scientific':(CACHE,'182ed352f7e3bf4a6764ad2e2c42d67e11a8364e'),'changed':(CACHE,SOURCE501)}
    old_scientific=set(retained.TUS.values())|set(retained.HEADERS)
    with ExitStack() as stack:
        readers={key:stack.enter_context(helper.Blobs(repo,key)) for key,(repo,commit) in roots.items()}
        for name,ref in sources.items():
            need(not Path(name).is_absolute() and '..' not in Path(name).parts,'source_relative_path');path=scope/name
            need(record(path)==ref,'materialized_source_bytes')
            if name==build.TEST:key,relative='changed',name
            elif name in old_scientific:key,relative='old_scientific',name
            elif name.startswith('Libraries/Nmsdk-PulseLib/'):key,relative='pulse',name[len('Libraries/Nmsdk-PulseLib/'):]
            elif name.startswith('Bin/'):key,relative='bin',name[4:]
            else:key,relative='root',name
            need(path.read_bytes()==readers[key].get(roots[key][1],relative),'actual_source_git_blob');protected[str(path)]=ref
    headers=read(BUILD/'consumed-header-inputs.json');need(0<len(headers)<=8192,'new_header_bounds')
    old_headers=read(ACCEPTED/'consumed-header-inputs.json');union=set()
    for root,stem,source_file,index in [(BUILD,'native',scope/build.TEST,headers),
        (ACCEPTED,'evaluation',COMPILED/'source'/retained.TUS['evaluation'],old_headers)]:
        dependency=root/(stem+'-dependencies.json');summary=read(root/(stem+'-consumed-headers.json'))
        need(record(dependency)==summary['dependencies_record'],'actual_compiler_dependency_record')
        data=read(dependency,16*MIB);need(data['Version'] in ('1.0','1.1','1.2'),'dependency_schema');data=data['Data']
        current={str(Path(path).resolve(strict=True)) for path in data['Includes']}
        need(Path(data['Source']).resolve()==source_file.resolve() and not data.get('ImportedModules') and not data.get('ImportedHeaderUnits') and
            0<len(current)<=4096 and len(current)==summary['header_count']==sum(summary['by_kind'].values()) and current<=set(index),'actual_header_roster')
        if root==BUILD:need(current==set(headers),'complete_new_header_union')
        for path in current:need(record(path)==index[path],'consumed_header_bytes');protected[path]=index[path]
        union.update(current);protected[str(dependency)]=record(dependency)
    for path,ref in prior.bound(p['carried394_inputs'])['dependencies'].items():need(record(path)==ref,'base_link_dependencies');protected[path]=ref
    runtime=BUILD/'runtime';exe=runtime/'Test_PulseLib_StorageComponents.exe'
    need(proof['executable']==read(BUILD/'linked-executable.json')['executable']==dict(path=str(exe),**record(exe)) and
        read(BUILD/'link-result.json')['returncode']==read(BUILD/'linked-tests-result.json')['returncode']==0 and
        read(BUILD/'linked-inventory.json')==dict(test_ids=build.IDS,test_bodies_executed=False),'actual_link_and_four_entry_ids')
    parent=ACCEPTED/'runtime';assets={path.relative_to(parent).as_posix():record(path) for path in parent.rglob('*') if path.is_file() and path.suffix.lower()=='.dll'}
    need(0<len(assets)<=128 and any(Path(n).name.lower()=='qt5core.dll' for n in assets),'DLL_roster')
    assets.update({n:record(parent/n) for n in ('NeuroModelerConsole.ini','qt.conf')})
    need({q.relative_to(runtime).as_posix() for q in runtime.rglob('*') if q.is_file()}==set(assets)|{exe.name},'runtime_namespace')
    for name,ref in assets.items():need(record(runtime/name)==ref,'same_runtime_asset');protected[str(runtime/name)]=ref
    protected[str(exe)]=record(exe);compiler=Path(p['compiler']);need(record(compiler)==p['compiler_record'],'same_compiler')
    templates=prior.bound(p['carried394_templates']);selected,_=helper.templates(Path(p['build']),compiler)
    need(selected==templates['commands'] and record(Path(p['build'])/'CMakeCache.txt')==templates['cache_record'],'same_compiler_templates')
    protected[str(compiler)]=record(compiler);protected[str(Path(p['build'])/'CMakeCache.txt')]=templates['cache_record']
    backend=file_record(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py');flags=build_flags(Path(p['build'])/'CMakeCache.txt')
    flags.update(role='axon_P8_scientific_traincal_and_evaluation_scoped_extension',compiled_test_root=SOURCE501,compiled_test_bin=BIN501,
        link_controller_root=SOURCE501,compiled_library_basis_root=proof['compiled_basis_root'],compiled_library_basis_pulse=proof['compiled_basis_pulse'],
        full_current_sdk_rebuilt='false',carried442_object_count='94',new_codegen_units='1',reused_Evaluation489_object_count='1',repeated_codegen_units='0',
        Cal_continuation_without_Train='true',closed_build_owner_sha256=record(BUILD/'owner.json')['sha256'],
        closed_build_proof_sha256=record(BUILD/'verification.json')['sha256'],materialized_source_index_sha256=record(BUILD/'materialized-source.json')['sha256'],
        consumed_header_index_sha256=record(BUILD/'consumed-header-inputs.json')['sha256'],windows_backend_sha256=backend['sha256'],
        qt_conf_sha256=assets['qt.conf']['sha256'],admission_controller_sha256=record(__file__)['sha256'])
    manifest=dict(schema_version=2,source_closure=before,windows_source_root=str(SDK),executable=file_record(exe),app_ini=file_record(runtime/'NeuroModelerConsole.ini'),
        compiler=file_record(compiler),build_flags=flags,resolved_libraries=[file_record(runtime/n) for n in sorted(assets) if n.lower().endswith('.dll')],loaded_process_files=None,
        windows_backend=backend,runtime_auxiliary_files={'qt.conf':file_record(runtime/'qt.conf')},
        loader_environment=dict(PATH=str(runtime)+';'+str(GIT.parent)+r';C:\Windows\System32',QT_PLUGIN_PATH=None,QT_QPA_PLATFORM='offscreen'))
    manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
    verify_runtime(manifest);check_windows_backend(manifest,backend)
    need(source_closure(SDK)==before and all(record(path)==ref for path,ref in protected.items()),'unchanged_artifact_inputs')
    save(OUT/'runtime.json',manifest);save(OUT/'protected-inputs.json',protected)
    return dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],materialized_git_blobs=647,consumed_headers=len(union),
        linked_objects=96,new501_codegen_units=1,reused_Evaluation489_objects=1,repeated_codegen_units=0,runtime_fingerprint=manifest['runtime_fingerprint'],
        required_linked_ids=build.IDS,runtime_manifest=dict(path=str(OUT/'runtime.json'),**record(OUT/'runtime.json')),
        protected_inputs=dict(path=str(OUT/'protected-inputs.json'),**record(OUT/'protected-inputs.json')),
        build_owner=dict(path=str(BUILD/'owner.json'),**record(BUILD/'owner.json')),build_proof=dict(path=str(BUILD/'verification.json'),**record(BUILD/'verification.json')),
        base_sdk_unchanged=True,backend_contract_checked=True,native_execution_allowed=False,first_native_claim_created=False)


def worker():
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,executable_invoked=False,full_P8_accepted=False)
    try:
        own,policy=declaration();state.update(audit(own,policy))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_runtime_admission');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_artifact502_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=7200) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
