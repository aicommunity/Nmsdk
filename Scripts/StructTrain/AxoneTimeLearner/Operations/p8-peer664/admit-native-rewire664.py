"""Independent661 artifact admission, including exact owned compiler completion.

No EXE bodies, codegen, models, claims or scientific runtime admission.
"""
from contextlib import ExitStack
from pathlib import Path
import json
import importlib.util
import subprocess
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer664-source-01'
spec=importlib.util.spec_from_file_location('artifact664_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_dependency664_runtime_reading' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['compiler_allowed'] is P['models_allowed'] is P['scientific_runtime_admitted'] is False and
    P['limits']==dict(memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=1800),'finite664_audit_only')
ctx=support.PeerControl(664,Path(__file__),P,source_files=7)
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1';CACHE=C.parent/'nmsdk-axone-timelearner'
OBJECT_BUILD=D/'Reviews/p8-attachment661-build-01'
BUILD=D/'Reviews/p8-native-rewire663-link-01';BUILD_SOURCE=C/'p8-peer661-source-01'
BUILD_JOB=C/'p8-peer663-aqua3060-01/owned-job'
OUT=D/'Reviews/p8-dependency664-runtime-admission-01'
COMPILED=D/'Reviews/p8-scientific489-build-01';ACCEPTED=D/'Reviews/p8-retained490-link-01'
SOURCE661='92569735dd2b294dddeb16a07c61b19a9890610a'
BIN661='f7c2eecf4b930e831f4d081b4844931df0c9af5a'
GIT=support.GIT;MIB=1024**2
need,record,read,load=support.need,support.record,support.read,support.load


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    need(len(raw)<=8*MIB and Path(path).parent==OUT,'own664_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)


def wait_closed(policy):
    own=support.read(OWN/'source.json');directory=C/'p8-peer663-aqua3060-01'
    raw='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-closed663/'
    for name in ('verification.json','owner.json'):
        need((directory/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],raw+name),
             'actual_closed663_Git_receipt')
    owner=read(directory/'owner.json');identity=read(BUILD_JOB/'owned-process.json');request=read(BUILD_JOB/'request.json')
    need(support.natural(owner) and owner==read(BUILD_JOB/'result.json') and
         identity['pid']==1928 and identity['creation_filetime']==owner['process_times']['creation_filetime']=='134414987891776692' and
         identity['job_name']==request['job_name']==owner['job_name']==r'Local\AxoneWorker-0d19b8b8-4f13-4c26-a159-277c097d1770' and
         request['memory_bytes']==6*1024**3 and request['maximum_processes']==16,'original663_full_closure')
    proof=read(directory/'verification.json')
    need(proof==read(BUILD/'verification.json'),'same_final663_link_proof')
    link_source=C/'p8-peer663-source-01/continue-native-rewire663.py'
    need(link_source.read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-peer663/continue-native-rewire663.py'),'unchanged663_link_controller')
    for stage in (661,662):
        old=C/('p8-peer'+str(stage)+'-aqua3060-01')
        for name in ('verification.json','owner.json'):
            need((old/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-closed661662/'+str(stage)+'-'+name),'retained661662_history')
    failed=read(C/'p8-peer661-aqua3060-01/verification.json')
    retired=read(C/'p8-peer662-aqua3060-01/verification.json')
    need(failed['complete'] is False and 'FileExistsError' in failed['error'] and
         retired['complete'] is retired['controlled_auxiliary_termination'] is True and
         retired['retirement']['identity']['creation_filetime']=='134414981779059526' and
         retired['retirement']['same_process_handle_used'] is True and retired['retirement']['controlled_exit_code']==9002,
         'negative661_and_controlled662_not_hidden')
    auxiliary=proof['auxiliary']
    need(auxiliary==read(BUILD/'compiler-auxiliary-lifecycle.json') and auxiliary['operation_completed'] is True,
         'actual663_link_completion_receipt')
    if auxiliary['controlled_auxiliary_termination']:
        receipt=auxiliary['retirement']
        need(receipt['controlled_exit_code']==9002 and receipt['same_process_handle_used'] is True and
             receipt['no_worker_children_verified'] is True and Path(receipt['identity']['executable']).name=='vctip.exe' and
             int(receipt['identity']['creation_filetime'])>=int(identity['creation_filetime']) and
             receipt['documents']['original_Job']==identity['job_name'] and
             receipt['documents']['no_active_codegen_or_scientific_child'] is True and
             auxiliary['observation']['all_nonconsole_auxiliaries_closed_naturally'] is False and
             auxiliary['observation']['controlled_idle_vctip_exit_accounted'] is True,
             'explicit_controlled663_link_auxiliary_exit')
    else:need(auxiliary['observation']['all_nonconsole_auxiliaries_closed_naturally'] is True,'natural663_link_auxiliary_closure')


def audit(own,policy):
    wait_closed(policy)
    source=read(BUILD_SOURCE/'source.json')
    need(source['root_commit']==SOURCE661 and source['bin_commit']==BIN661,'producer653')
    path=BUILD_SOURCE/'compile-native-rewire661.py'
    need(path.read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-peer661/compile-native-rewire661.py'),'immutable661_build_body')
    build=load('artifact656_compiled661',path)
    previous=C/'p8-codegen507-source-01/compile-cal-continuation507.py'
    need(previous.read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-codegen507/compile-cal-continuation507.py'),'unchanged507_basis')
    accepted=load('artifact656_qualified507',previous)
    _,_,old,retained,prior,p,base=accepted.initialize()
    sys.path[:0]=[str(prior.OLD),str(SDK),str(C/'decoder-native444-source-01')]
    from runtime_backend_binding import check_windows_backend
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.runtime import build_flags,digest_json,file_record,runtime_content_identity,source_closure
    helper=load('P8_artifact508_qualified394',prior.OLD/'qualified_compile394.py');helper.OUT=OUT
    before=source_closure(SDK);need(before['root']['head']==p['compiled_base_root'] and
        all(before[k]['head']==value for k,value in p['compiled_submodule_heads'].items()),'same_base_sdk')
    proof=read(BUILD/'verification.json');need(proof['complete'] is proof['finished'] is True and
        proof['producer_root']=='215f98266c79e49ee769e72cafe0c6ecc057bcdb' and proof['compiled_source_root']==SOURCE661 and
        proof['new_codegen_units']==0 and proof['reused_successful661_objects']==2 and proof['carried_objects']==94 and
        all(proof[k] is False for k in ('models_executed','test_bodies_executed','compiler_executed','full_P8_accepted')) and
        proof['base_sdk_unchanged'] is proof['original661_inputs_unchanged'] is True,'closed663_no_repeated_codegen')
    protected={str(path):record(path) for path in (BUILD/'verification.json',BUILD_JOB/'result.json',BUILD_JOB/'result.json')}
    plan=read(BUILD/'build-plan.json');objects=plan['object_inputs'];old_plan=read(COMPILED/'build-plan.json')
    need(len(objects)==len(set(objects))==96 and len(plan['carried_object_records'])==94 and
        objects[:94]==old_plan['object_inputs'][:94] and objects[-2:]==[str(OBJECT_BUILD/'traincal.obj'),str(OBJECT_BUILD/'evaluation.obj')] and
        str(COMPILED/'evaluation.obj') not in objects and plan['new_codegen_units']==0 and
        plan['declared_compiled_TU_count']==2 and plan['old_objects_recompiled'] is False,'both_header_consumers_recompiled_once')
    for path,ref in plan['carried_object_records'].items():need(record(path)==ref,'all94_retained_objects');protected[path]=ref
    fresh=read(BUILD/'traincal-object.json');evaluation=read(BUILD/'evaluation-object.json')
    for ordinal,(stem,row) in enumerate([('traincal',fresh),('evaluation',evaluation)]):
        need(row==proof['compiled_objects'][stem] and row['compile_result']==read(BUILD/(stem+'-compile-result.json')) and
            row['compile_result']['returncode']==0 and row['object']['path']==objects[-2+ordinal] and
            record(row['object']['path'])=={k:row['object'][k] for k in ('bytes','sha256')} and row['compiler']==p['compiler_record'],
            'actual_new_'+stem+'_codegen')
    for root,stem,row,arguments in [(BUILD,'traincal',fresh,plan['compile_arguments']['traincal']),
                                    (BUILD,'evaluation',evaluation,plan['compile_arguments']['evaluation'])]:
        rsp=OBJECT_BUILD/('compile-'+stem+'.rsp');need(record(rsp)==row['compile_result']['response'] and
            rsp.read_text(encoding='utf-8').replace('\r\n','\n')==subprocess.list2cmdline(arguments[1:])+'\n','actual_compiler_response')
        protected[str(rsp)]=record(rsp);protected[row['object']['path']]=record(row['object']['path'])
    sources=read(OBJECT_BUILD/'materialized-source.json');need(len(sources)==647,'all647_sources');scope=OBJECT_BUILD/'source'
    need(proof['compiled_source_scope']==str(scope),'current_source_location')
    roots={'root':(CACHE,'297733cd6c6096d13de587126f00c08f66d99398'),
        'pulse':(CACHE/'Libraries/Nmsdk-PulseLib','e9d93b800014f5de3201ed1738d5c33a896848c8'),
        'bin':(CACHE/'Bin','ca7760f01e8b71975e89c7cfc5a6f8edfe826ca2'),
        'old_scientific':(CACHE,'182ed352f7e3bf4a6764ad2e2c42d67e11a8364e'),'changed':(BUILD_SOURCE/'git-receiver',SOURCE661)}
    old_scientific=set(retained.TUS.values())|set(retained.HEADERS)
    with ExitStack() as stack:
        readers={key:stack.enter_context(helper.Blobs(repo,key)) for key,(repo,commit) in roots.items()}
        for name,ref in sources.items():
            need(not Path(name).is_absolute() and '..' not in Path(name).parts,'source_relative_path');path=scope/name
            need(record(path)==ref,'materialized_source_bytes')
            if name in set(build.TUS.values())|set(build.HEADERS):key,relative='changed',name
            elif name in old_scientific:key,relative='old_scientific',name
            elif name.startswith('Libraries/Nmsdk-PulseLib/'):key,relative='pulse',name[len('Libraries/Nmsdk-PulseLib/'):]
            elif name.startswith('Bin/'):key,relative='bin',name[4:]
            else:key,relative='root',name
            need(path.read_bytes()==readers[key].get(roots[key][1],relative),'actual_source_git_blob');protected[str(path)]=ref
    headers=read(BUILD/'consumed-header-inputs.json');need(0<len(headers)<=8192,'new_header_bounds')
    union=set()
    for stem,name in build.TUS.items():
        root=BUILD;source_file=scope/name;index=read(BUILD/(stem+'-consumed-header-inputs.json'))
        dependency=root/(stem+'-dependencies.json');summary=read(root/(stem+'-consumed-headers.json'))
        need(record(dependency)==summary['dependencies_record'],'actual_compiler_dependency_record')
        data=read(dependency,16*MIB);need(data['Version'] in ('1.0','1.1','1.2'),'dependency_schema');data=data['Data']
        current={str(Path(path).resolve(strict=True)) for path in data['Includes']}
        need(Path(data['Source']).resolve()==source_file.resolve() and not data.get('ImportedModules') and not data.get('ImportedHeaderUnits') and
            0<len(current)<=4096 and len(current)==summary['header_count']==sum(summary['by_kind'].values()) and current<=set(index),'actual_header_roster')
        need(current==set(index),'complete_current_'+stem+'_header_roster')
        for header in build.HEADERS:
            path=str((scope/header).resolve(strict=True))
            need(path in index and index[path]==sources[header],'both_TUs_consumed_current_shared_header')
        for path in current:need(record(path)==index[path],'consumed_header_bytes');protected[path]=index[path]
        union.update(current);protected[str(dependency)]=record(dependency)
    need(union==set(headers) and all(headers[path]==protected[path] for path in union),'exact_two_TU_header_union')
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
    flags.update(role='axon_P8_engineering_attachment_diagnostic_only',compiled_test_root=SOURCE661,compiled_test_bin=BIN661,
        link_controller_root=proof['producer_root'],compiled_library_basis_root=base['producer_root'],compiled_library_basis_pulse=base['pulse_commit'],
        full_current_sdk_rebuilt='false',carried442_object_count='94',new_codegen_units='0',compiled661_units='2',reused_Evaluation489_object_count='0',repeated_codegen_units='0',
        Cal_continuation_without_Train='true',closed_build_owner_sha256=record(BUILD_JOB/'result.json')['sha256'],
        closed_build_proof_sha256=record(BUILD/'verification.json')['sha256'],materialized_source_index_sha256=record(OBJECT_BUILD/'materialized-source.json')['sha256'],
        consumed_header_index_sha256=record(BUILD/'consumed-header-inputs.json')['sha256'],windows_backend_sha256=backend['sha256'],
        qt_conf_sha256=assets['qt.conf']['sha256'],admission_controller_sha256=record(__file__)['sha256'],
        compiler_auxiliary_natural_exit='false',controlled_661_vctip_exit='9002',
        controlled_661_vctip_receipt_sha256=record(C/'p8-peer662-aqua3060-01/verification.json')['sha256'],
        link_auxiliary_natural_exit=str(not proof['auxiliary']['controlled_auxiliary_termination']).lower(),
        link_auxiliary_receipt_sha256=record(BUILD/'compiler-auxiliary-lifecycle.json')['sha256'])
    manifest=dict(schema_version=2,source_closure=before,windows_source_root=str(SDK),executable=file_record(exe),app_ini=file_record(runtime/'NeuroModelerConsole.ini'),
        compiler=file_record(compiler),build_flags=flags,resolved_libraries=[file_record(runtime/n) for n in sorted(assets) if n.lower().endswith('.dll')],loaded_process_files=None,
        windows_backend=backend,runtime_auxiliary_files={'qt.conf':file_record(runtime/'qt.conf')},
        loader_environment=dict(PATH=str(runtime)+';'+str(GIT.parent)+r';C:\Windows\System32',QT_PLUGIN_PATH=None,QT_QPA_PLATFORM='offscreen'))
    manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
    verify_runtime(manifest);check_windows_backend(manifest,backend)
    need(source_closure(SDK)==before and all(record(path)==ref for path,ref in protected.items()),'unchanged_artifact_inputs')
    save(OUT/'runtime.json',manifest);save(OUT/'protected-inputs.json',protected)
    return dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],materialized_git_blobs=647,consumed_headers=len(union),
        linked_objects=96,compiled661_units=2,new_codegen_units=0,reused_Evaluation489_objects=0,repeated_codegen_units=0,runtime_fingerprint=manifest['runtime_fingerprint'],
        scientific_runtime_admitted=False,controlled_compiler_auxiliary_exit=proof['auxiliary']['controlled_auxiliary_termination'],required_linked_ids=build.IDS,runtime_manifest=dict(path=str(OUT/'runtime.json'),**record(OUT/'runtime.json')),
        protected_inputs=dict(path=str(OUT/'protected-inputs.json'),**record(OUT/'protected-inputs.json')),
        build_owner=dict(path=str(BUILD_JOB/'result.json'),**record(BUILD_JOB/'result.json')),build_proof=dict(path=str(BUILD/'verification.json'),**record(BUILD/'verification.json')),
        base_sdk_unchanged=True,backend_contract_checked=True,native_execution_allowed=False,first_native_claim_created=False)


def worker():
    value=dict(complete=False,finished=False,Native_executed=False,compiler_executed=False,
               models_executed=False,scientific_runtime_admitted=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        value.update(audit(own,P))
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir() and not (OUT/'verification.json').exists():save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())


